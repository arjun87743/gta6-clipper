"""Find new VODs on the streamer's channel and download what the pipeline needs.

No Twitch API key: yt-dlp reads the public channel page. The cloud run downloads the smallest
rendition (160p) for detection and audio matching; render.py fetches only the clip sections at 1080p.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.tools import ROOT, TWITCH_DL, YTDLP  # noqa: E402

GTA6 = re.compile(r"\bGTA\s*(6|VI)\b", re.I)


def title_ok(title, src, chan):
    """Any game is fine. A source may still limit itself with `vod_filter` (a regex, or the old
    value "GTA 6"); the channel skips non-gaming streams by title (`exclude_titles`)."""
    f = src.get("vod_filter")
    if f and not (GTA6 if f == "GTA 6" else re.compile(f, re.I)).search(title or ""):
        return False
    ex = chan.get("exclude_titles")
    if not (ex and re.search(ex, title or "", re.I)):
        return True
    # "Hot tub then GTA" still names a game we know: keep it, the ranker drops what doesn't fit
    return any(re.search(g, title or "", re.I) for g in (chan.get("games") or {}))


# Twitch categories. IRL ones are clipped full-frame (the camera is the picture, no facecam box);
# SKIP ones are never clipped (sexual-content risk or nothing happens). Anything else is a game.
IRL_CATEGORIES = {"just chatting", "irl", "food & drink", "travel & outdoors", "talk shows & podcasts",
                  "sports", "music", "art", "special events", "science & technology", "makers & crafting",
                  "fitness & health", "beauty & body art", "co-working & studying", "animals, aquariums, and zoos"}
SKIP_CATEGORIES = {"pools, hot tubs, and beaches", "asmr", "i'm only sleeping"}


def kind(category, title, chan):
    """"skip", "irl" or "game" for one stretch of a stream. Without a category (Twitch lookup
    failed), fall back to the title: IRL when it matches `irl_titles` and names no known game."""
    if not chan.get("allow_irl"):
        return "game"
    c = (category or "").strip().lower()
    if c in SKIP_CATEGORIES:
        return "skip"
    if c:
        return "irl" if c in IRL_CATEGORIES else "game"
    if any(re.search(g, title or "", re.I) for g in (chan.get("games") or {})):
        return "game"
    pat = chan.get("irl_titles")
    return "irl" if pat and re.search(pat, title or "", re.I) else "game"


def is_irl(title, chan):
    return kind(None, title, chan) == "irl"


def vod_chapters(vod_id):
    """[{start, end, category}] in VOD seconds. yt-dlp reads Twitch's chapter markers (one per
    category change; their titles are the category names); without chapters the VOD's own category
    covers it all. [] when nothing can be read (the caller then falls back to the title)."""
    p = subprocess.run([YTDLP, "-J", "--skip-download", f"https://www.twitch.tv/videos/{vod_id}"],
                       capture_output=True, text=True)
    if p.returncode != 0:
        print(f"   chapters: yt-dlp failed ({p.stderr.strip()[-200:]})", flush=True)
        return []
    info = json.loads(p.stdout)
    length = float(info.get("duration") or 0)
    out = [{"start": float(c.get("start_time") or 0), "end": float(c.get("end_time") or length),
            "category": c.get("title") or ""} for c in (info.get("chapters") or [])]
    if not out:
        cat = info.get("game") or (info.get("categories") or [""])[0] or ""
        print(f"   chapters: none from yt-dlp (keys: {', '.join(k for k in info if k in ('categories', 'game', 'tags'))})",
              flush=True)
        out = [{"start": 0.0, "end": length, "category": cat}] if cat else []
    return sorted(out, key=lambda x: x["start"])


def category_at(chapters, t):
    """Category of the chapter covering VOD second t ("" if unknown)."""
    cur = ""
    for c in chapters:
        if c["start"] <= t:
            cur = c["category"]
    return cur


def vod_title(vod_id):
    p = subprocess.run([YTDLP, "-q", "--skip-download", "--print", "title",
                        f"https://www.twitch.tv/videos/{vod_id}"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def is_live(channel):
    """True while the channel is live. A VOD of a stream still in progress is not finished yet."""
    p = subprocess.run([YTDLP, "-q", "--skip-download", "--print", "is_live",
                        f"https://www.twitch.tv/{channel}"], capture_output=True, text=True)
    return p.returncode == 0 and p.stdout.strip() == "True"


def list_vods(channel, limit=15):
    """Newest past broadcasts: [{id, title, date (UTC iso), duration_s}]."""
    p = subprocess.run([YTDLP, "-J", "--flat-playlist", "--playlist-end", str(limit),
                        f"https://www.twitch.tv/{channel}/videos?filter=archives&sort=time"],
                       capture_output=True, text=True, check=True)
    out = []
    for e in json.loads(p.stdout).get("entries") or []:
        vid = str(e.get("id", "")).lstrip("v")
        if not vid.isdigit():
            continue
        ts = e.get("timestamp")
        out.append({"id": vid, "title": e.get("title") or "",
                    "date": datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None,
                    "duration_s": e.get("duration")})
    return out


def new_vods(cfg, done_ids):
    """VODs that match the campaign (title filter, date) and have not been processed."""
    src = cfg["source"]
    since = cfg.get("rules", {}).get("source_from")
    max_age = cfg.get("max_vod_age_days")
    if max_age:  # do not dig through a new streamer's whole backlog
        recent = (datetime.now(timezone.utc) - timedelta(days=max_age)).isoformat()[:10]
        since = max(since or "", recent)
    vods = list_vods(src["channel"])
    if vods and is_live(src["channel"]):
        vods = vods[1:]  # newest one is still being recorded
    keep = []
    for v in vods:
        if v["id"] in done_ids:
            continue
        if not title_ok(v["title"], src, cfg):
            continue
        if since and v["date"] and v["date"][:10] < since:
            continue
        keep.append(v)
    return keep


def download(vod_id, d):
    """160p video+audio as vod.mp4, and chat.json. Safe to rerun."""
    d.mkdir(parents=True, exist_ok=True)
    if not (d / "vod.mp4").exists():
        subprocess.run([YTDLP, "-q", "--no-progress", "-f", "160p30/160p/360p30/360p/worst",
                        "-o", str(d / "vod.%(ext)s"), "--remux-video", "mp4",
                        f"https://www.twitch.tv/videos/{vod_id}"], check=True)
    if not (d / "chat.json").exists():
        subprocess.run([TWITCH_DL, "chatdownload", "--id", vod_id, "-o", str(d / "chat.json"),
                        "--collision", "Overwrite"], check=True, capture_output=True)


if __name__ == "__main__":
    import yaml
    cfg = yaml.safe_load(open(ROOT / "campaigns" / f"{sys.argv[1] if len(sys.argv) > 1 else 'asianjeff'}.yaml"))
    for v in new_vods(cfg, set()):
        print(v)
