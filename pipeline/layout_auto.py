"""Find a new streamer's facecam and chat overlay automatically, so adding a streamer is one small
YAML file with no pixel measuring.

  python pipeline/layout_auto.py --source foltyn --vod-id 1234567890

1. Grab 6 frames spread over the VOD at 720p (short yt-dlp sections, no full download).
2. Claude Code headless looks at the frames and writes the facecam box and chat overlay box.
3. The answer is checked: box inside the frame, sensible size, room left for gameplay, and the
   box border really is a sharp, steady edge in the frames (a facecam border stays put while the
   game moves; a made-up box has no such edge).
4. A good layout is saved to state/layouts/<source>.json (config.load picks it up). A bad one counts
   as a failed try; after MAX_TRIES (or if the streamer has no facecam) the streamer is skipped.

A `layout:` block written by hand in sources/<id>.yaml always wins over this.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import state  # noqa: E402
from pipeline.tools import FFMPEG, FFPROBE, ROOT, YTDLP  # noqa: E402

N_FRAMES = 6
MAX_TRIES = 2
EDGE_RATIO_MIN = 2.5     # real border vs the same edge shifted 14 px (both facing edges moved 20 px)

PROMPT = """Look at the {n} screenshots of one Twitch stream: {frames}
They are {w}x{h} pixels. Find, in pixels of these images:
1. The streamer's webcam (facecam) box: the rectangle that shows the streamer's camera. Give the
   tightest box around the whole webcam picture including its frame/border if it has one. It is
   usually in the same place in every frame. If there is no webcam in most frames, use null.
2. A chat overlay box (stream chat drawn on top of the game), only if it sits along the TOP of the
   screen; otherwise null.
Write {out} as JSON exactly like:
{{"facecam": {{"x": 0, "y": 0, "w": 0, "h": 0}} or null,
  "chat_overlay": {{"x": 0, "y": 0, "w": 0, "h": 0}} or null,
  "facecam_in_frames": [true, ...one per screenshot...],
  "notes": "one short sentence"}}
Write only that file. Do not run commands."""


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


def duration(path):
    return float(run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


def frame_times(vod_dur, ranges=None):
    """N_FRAMES times spread between 10% and 90% of the stream, or of its gameplay parts when
    `ranges` ([[start, end], ...]) is given, so IRL stretches never hide the facecam box."""
    ranges = [r for r in (ranges or []) if r[1] - r[0] > 10] or [[0, vod_dur]]
    total = sum(e - s for s, e in ranges)
    times = []
    for i in range(N_FRAMES):
        off = total * (0.1 + 0.8 * i / (N_FRAMES - 1))
        for s, e in ranges:
            if off <= e - s:
                times.append(min(s + off, e - 4))
                break
            off -= e - s
    return times


def grab_frames(vod_id, d, vod_dur, ranges=None):
    """6 PNG frames at 720p from 3 s sections spread over the stream (or its gameplay parts)."""
    fd = d / "layout_frames"
    fd.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, t in enumerate(frame_times(vod_dur, ranges)):
        png = fd / f"frame{i}.png"
        if not png.exists():
            seg = fd / f"seg{i}.mp4"
            seg.unlink(missing_ok=True)
            run([YTDLP, "-q", "-f", "720p60/720p/best[height<=720]/best", "--download-sections",
                 f"*{t:.0f}-{t + 3:.0f}", "-o", str(seg), f"https://www.twitch.tv/videos/{vod_id}"])
            run([FFMPEG, "-v", "error", "-y", "-ss", "1", "-i", str(seg), "-frames:v", "1",
                 "-vf", "scale=-2:720", str(png)])
            seg.unlink(missing_ok=True)
        frames.append(png)
    return frames


def gray(png):
    w, h = (int(x) for x in run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height", "-of", "csv=p=0", str(png)]).strip().split(","))
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(png), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(h, w).astype(np.float32)


def _line(profile):
    """How much one step in an averaged profile stands out: a straight border running along the
    whole edge survives the averaging, game texture averages away."""
    step = np.abs(np.diff(profile))
    return float(step.max() - np.median(step)) if len(step) else 0.0


def edge_strength(frames, b, sw, sh, inner_side):
    """Straight-line contrast at the box's inner vertical edge (the side facing the gameplay) and
    its horizontal edge facing the middle of the screen, median over frames."""
    x = b["x"] + b["w"] if inner_side == "right" else b["x"]
    y = b["y"] + b["h"] if b["y"] + b["h"] / 2 < sh / 2 else b["y"]
    ys = slice(max(b["y"] + 8, 0), min(b["y"] + b["h"] - 8, sh))
    xs = slice(max(b["x"] + 8, 0), min(b["x"] + b["w"] - 8, sw))
    vals = []
    for f in frames:
        v = _line(f[ys, max(x - 6, 0):min(x + 7, sw)].mean(0)) if 6 <= x <= sw - 7 else 0.0
        hz = _line(f[max(y - 6, 0):min(y + 7, sh), xs].mean(1)) if 6 <= y <= sh - 7 else 0.0
        vals.append(v + hz)
    return float(np.median(vals))


def snap(frames, cam, sw, sh, inner, reach=30):
    """Move the two edges that face the gameplay onto the strongest straight line within `reach`
    px, so a box Claude placed a little off lands on the real border."""
    cam = dict(cam)
    ys = slice(max(cam["y"] + 8, 0), min(cam["y"] + cam["h"] - 8, sh))
    xs = slice(max(cam["x"] + 8, 0), min(cam["x"] + cam["w"] - 8, sw))
    x = cam["x"] + cam["w"] if inner == "right" else cam["x"]
    lo, hi = max(x - reach, 1), min(x + reach, sw - 1)
    if hi - lo > 4:
        steps = np.median([np.abs(np.diff(f[ys, lo - 1:hi].mean(0))) for f in frames], axis=0)
        nx = lo + int(steps.argmax())
        if inner == "right":
            cam["w"] = nx - cam["x"]
        else:
            cam["w"] += cam["x"] - nx
            cam["x"] = nx
    bottom_edge = cam["y"] + cam["h"] / 2 < sh / 2
    y = cam["y"] + cam["h"] if bottom_edge else cam["y"]
    lo, hi = max(y - reach, 1), min(y + reach, sh - 1)
    if hi - lo > 4:
        steps = np.median([np.abs(np.diff(f[lo - 1:hi, xs].mean(1))) for f in frames], axis=0)
        ny = lo + int(steps.argmax())
        if bottom_edge:
            cam["h"] = ny - cam["y"]
        else:
            cam["h"] += cam["y"] - ny
            cam["y"] = ny
    return cam


def check(ans, frames, sw, sh):
    """(ok, reason). Rejects boxes that are off-screen, tiny, huge, leave no room for gameplay, or
    have no real edge."""
    cam = ans.get("facecam")
    if not cam:
        return False, "no facecam found (layouts need one)"
    for k in ("x", "y", "w", "h"):
        if not isinstance(cam.get(k), (int, float)):
            return False, f"facecam.{k} missing"
    cam = {k: int(round(cam[k])) for k in ("x", "y", "w", "h")}
    if cam["x"] < 0 or cam["y"] < 0 or cam["x"] + cam["w"] > sw + 2 or cam["y"] + cam["h"] > sh + 2:
        return False, f"facecam box outside the frame: {cam}"
    area = cam["w"] * cam["h"] / (sw * sh)
    if not 0.02 <= area <= 0.35:
        return False, f"facecam box is {area:.0%} of the screen (expected 2% to 35%)"
    inner = "right" if cam["x"] + cam["w"] / 2 <= sw / 2 else "left"
    room = sw - (cam["x"] + cam["w"]) if inner == "right" else cam["x"]
    if room < 0.55 * sw:
        return False, f"facecam leaves only {room}px of width for gameplay"
    cam = snap(frames, cam, sw, sh, inner)
    ans["facecam"] = cam  # the snapped box is what gets saved
    seen = ans.get("facecam_in_frames") or []
    if seen and sum(bool(x) for x in seen) < len(seen) * 0.6:
        return False, "facecam missing in too many frames"
    real = edge_strength(frames, cam, sw, sh, inner)
    fakes = [edge_strength(frames, {**cam, "x": cam["x"] + dx, "y": cam["y"] + dy}, sw, sh, inner)
             for dx, dy in ((20, 20), (-20, -20), (20, -20), (-20, 20))]
    ratio = real / max(np.median(fakes), 1.0)
    if ratio < EDGE_RATIO_MIN:
        return False, f"facecam border not sharp enough (edge ratio {ratio:.2f} < {EDGE_RATIO_MIN})"
    return True, f"ok (edge ratio {ratio:.2f})"


def ensure(source_id, vod_id, d, game_ranges=None):
    """Find and store a layout if there is none yet. Returns the state record
    {ok, layout?, tries, reason, give_up?}. game_ranges: [[start, end], ...] of the VOD's gameplay
    parts; frames are taken only from those."""
    key = f"layouts/{source_id}.json"
    rec = state.load(key, {"ok": False, "tries": 0})
    if rec.get("give_up") and game_ranges and not rec.get("game_frames"):
        # Gave up on frames that may have been IRL (Lacy, 29 Nov: "no facecam" on an IRL-only VOD).
        # Try once more on gameplay frames only.
        rec = {"ok": False, "tries": 0}
    if rec.get("ok") or rec.get("give_up"):
        return {**rec, "cached": True}
    from pipeline.autorank import call_claude  # same headless Claude call and token handling
    rec["tries"] = rec.get("tries", 0) + 1
    try:
        frames = grab_frames(vod_id, d, duration(d / "vod.mp4"), game_ranges)
        g = [gray(p) for p in frames]
        sh, sw = g[0].shape
        out = d / "layout_answer.json"
        out.unlink(missing_ok=True)
        rel = lambda p: str(Path(p).resolve().relative_to(ROOT))  # noqa: E731
        call_claude(PROMPT.format(n=len(frames), frames=", ".join(rel(p) for p in frames), w=sw, h=sh,
                                  out=rel(out)), ROOT)
        ans = json.load(open(out))
        ok, reason = check(ans, g, sw, sh)
    except Exception as e:  # download, Claude or JSON trouble: counts as a failed try
        ans, ok, reason = {}, False, f"error: {str(e)[-300:]}"
    rec.update({"reason": reason, "at": state.iso(), "vod_id": vod_id, "answer": ans,
                "game_frames": bool(game_ranges)})
    if ok:
        cam = {k: int(round(ans["facecam"][k])) for k in ("x", "y", "w", "h")}
        chat = ans.get("chat_overlay")
        chat = {k: int(round(chat[k])) for k in ("x", "y", "w", "h")} if chat else {"x": 0, "y": 0, "w": 0, "h": 0}
        rec.update({"ok": True, "layout": {"source_resolution": [sw, sh], "facecam": {"normal": cam},
                                           "exclude": {"chat_overlay": chat}, "auto": True}})
    elif "hit your" in reason and "limit" in reason:
        rec["tries"] -= 1  # Claude usage limit, not a layout problem: try again next time
    elif rec["tries"] >= MAX_TRIES or reason.startswith("no facecam"):
        rec["give_up"] = True
    state.save(key, rec)
    state.log("layout", source=source_id, vod_id=vod_id, ok=ok, reason=reason)
    print(f"layout for {source_id}: {reason}", flush=True)
    return rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--vod-id", required=True)
    ap.add_argument("--retry", action="store_true", help="forget an earlier failed attempt first")
    a = ap.parse_args()
    if a.retry:
        state.save(f"layouts/{a.source}.json", {"ok": False, "tries": 0})
    d = ROOT / "data" / a.source / a.vod_id
    if not (d / "vod.mp4").exists():
        from pipeline import twitch
        twitch.download(a.vod_id, d)
    print(json.dumps(ensure(a.source, a.vod_id, d), indent=1))
