"""Measure short-form clips for the weekly trend study (read only: never likes, comments or posts).

Usage: python scripts/trend_study.py <ids.txt> <out_dir>
  ids.txt: one YouTube video id per line (optional label after a space).
Writes <out_dir>/measure.json (per video: duration, cuts per 10 s, loudness, first loud moment,
loop similarity) and <out_dir>/frames/<id>.jpg (6 frames: 0.3 s, 1 s, 2 s, 4 s, middle, end)
so caption style, position and zooms can be checked by eye.
Also writes <out_dir>/own.json: views and likes of our own posts (state/posts.json).
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import requests


GATED = {"fails": 0}  # YouTube bot-gates GitHub runners: stop calling yt-dlp after 2 straight failures


def gated():
    return GATED["fails"] >= 2


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def ytdlp_json(vid):
    if gated():
        return {"error": "skipped: YouTube blocks yt-dlp from this runner (bot check)"}
    for client in ("default", "mweb"):
        args = ["yt-dlp", "-j", "--skip-download", f"https://www.youtube.com/shorts/{vid}"]
        if client != "default":
            args[1:1] = ["--extractor-args", f"youtube:player_client={client}"]
        try:
            r = sh(args, timeout=60)
        except subprocess.TimeoutExpired:
            continue
        if r.returncode == 0:
            GATED["fails"] = 0
            return json.loads(r.stdout)
    GATED["fails"] += 1
    return {"error": "yt-dlp failed (bot check or 403)"}


def download(vid, d):
    out = d / f"{vid}.mp4"
    if gated():
        return None, "skipped: YouTube blocks yt-dlp from this runner"
    for client in ("default", "mweb"):
        args = ["yt-dlp", "-q", "-f", "best[height<=640][ext=mp4]/best[height<=640]/best",
                "-o", str(out), f"https://www.youtube.com/shorts/{vid}"]
        if client != "default":
            args[1:1] = ["--extractor-args", f"youtube:player_client={client}"]
        try:
            r = sh(args, timeout=180)
        except subprocess.TimeoutExpired:
            continue
        if r.returncode == 0 and out.exists():
            return out, None
    return None, "download failed"


def measure(f, frames_dir, vid):
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]).stdout)
    # Scene changes (hard cuts): scene score > 0.3
    r = sh(["ffmpeg", "-hide_banner", "-i", str(f), "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"])
    cuts = [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    # Loudness: integrated + momentary (every 0.1 s)
    r = sh(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
    mom = [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET.*?M:\s*(-?[\d.]+)", r.stderr)]
    integ = re.findall(r"I:\s*(-?[\d.]+) LUFS", r.stderr)
    lra = re.findall(r"LRA:\s*([\d.]+) LU", r.stderr)
    first_loud = None
    if mom:
        vals = sorted(m for _, m in mom)
        med = vals[len(vals) // 2]
        first_loud = next((t for t, m in mom if t > 0.5 and m > med + 6), None)
    # Loop: similarity between first and last frame
    r = sh(["ffmpeg", "-hide_banner", "-ss", "0.1", "-i", str(f), "-sseof", "-0.2", "-i", str(f),
            "-frames:v", "1", "-lavfi", "[0:v]scale=180:320[a];[1:v]scale=180:320[b];[a][b]ssim", "-f", "null", "-"])
    ssim = re.findall(r"All:([\d.]+)", r.stderr)
    # Frame sheet
    ts = [0.3, 1, 2, 4, dur / 2, max(dur - 0.5, 0)]
    inputs = []
    for t in ts:
        inputs += ["-ss", f"{min(t, dur - 0.1):.2f}", "-i", str(f)]
    n = len(ts)
    fc = "".join(f"[{i}:v]scale=216:384,setsar=1[v{i}];" for i in range(n)) + \
        "".join(f"[v{i}]" for i in range(n)) + f"hstack=inputs={n}"
    sh(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-frames:v", "1", "-q:v", "5",
        str(frames_dir / f"{vid}.jpg")])
    has_audio = bool(mom)
    return {"duration_s": round(dur, 1), "cuts": len(cuts), "cuts_per_10s": round(len(cuts) / dur * 10, 2) if dur else None,
            "first_cut_s": round(cuts[0], 2) if cuts else None,
            "first_loud_moment_s": first_loud, "integrated_lufs": float(integ[-1]) if integ else None,
            "loudness_range_lu": float(lra[-1]) if lra else None, "has_audio": has_audio,
            "loop_ssim_first_last": float(ssim[0]) if ssim else None}


def own_stats():
    posts = json.load(open("state/posts.json")) if Path("state/posts.json").exists() else []
    out = []
    # Likes come from the posting token. Views and reach: try IG_INSIGHTS_TOKEN (a separate token
    # meant to carry instagram_manage_insights) and then the posting token.
    tok, host = os.environ.get("IG_TOKEN"), os.environ.get("IG_GRAPH_HOST") or "https://graph.facebook.com"
    stat_toks = [t for t in (os.environ.get("IG_INSIGHTS_TOKEN"), tok) if t]
    for p in posts:
        if not p.get("ok"):
            continue
        row = {k: p.get(k) for k in ("at", "platform", "clip_id", "angle", "source", "campaign", "url", "id")}
        if p["platform"] == "youtube_shorts":
            j = ytdlp_json(p["id"])
            row.update({"views": j.get("view_count"), "likes": j.get("like_count"),
                        "comments": j.get("comment_count"), "duration_s": j.get("duration"),
                        "title": j.get("title"), "error": j.get("error")})
        elif p["platform"] == "instagram" and tok:
            try:
                b = requests.get(f"{host}/v21.0/{p['id']}", params={"fields": "like_count,comments_count,caption",
                                 "access_token": tok}, timeout=30).json()
                row.update({"likes": b.get("like_count"), "comments": b.get("comments_count")})
                done = False
                for st in stat_toks:
                    for metrics in ("views,reach,saved,shares,total_interactions", "plays,reach,saved,shares",
                                    "reach,saved,shares"):
                        i = requests.get(f"{host}/v21.0/{p['id']}/insights", params={"metric": metrics,
                                         "access_token": st}, timeout=30).json()
                        if "data" in i:
                            row.update({m["name"]: m["values"][0]["value"] for m in i["data"]})
                            row.pop("insights_error", None)
                            done = True
                            break
                        row["insights_error"] = (i.get("error") or {}).get("message")
                    if done:
                        break
            except Exception as e:
                row["error"] = str(e)[:200]
        out.append(row)
    return out


def main():
    ids_file, out = Path(sys.argv[1]), Path(sys.argv[2])
    frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    dl = Path("dl")
    dl.mkdir(exist_ok=True)
    res = {}
    for line in ids_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        vid, _, label = line.partition(" ")
        row = {"label": label.strip()}
        j = ytdlp_json(vid)
        row.update({"title": j.get("title"), "channel": j.get("channel"), "views": j.get("view_count"),
                    "likes": j.get("like_count"), "upload_date": j.get("upload_date"), "meta_error": j.get("error")})
        f, err = download(vid, dl)
        if f:
            try:
                row.update(measure(f, frames, vid))
            except Exception as e:
                row["measure_error"] = str(e)[:300]
            f.unlink(missing_ok=True)
        else:
            row["download_error"] = err
        res[vid] = row
        print(vid, json.dumps(row)[:300], flush=True)
        (out / "measure.json").write_text(json.dumps(res, indent=1))
    (out / "own.json").write_text(json.dumps(own_stats(), indent=1))


if __name__ == "__main__":
    main()
