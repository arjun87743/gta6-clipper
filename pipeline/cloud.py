"""Hands-off entry point for GitHub Actions (and usable on the Mac too).

One channel (channel.yaml, ClipMob GG) posts clips from many streamers (sources/*.yaml). A streamer
with an active paid campaign (campaigns/*.yaml) gets that campaign's captions and Ad label.

  python pipeline/cloud.py watch                             # new VODs across all streamers, as JSON
  python pipeline/cloud.py process --source asianjeff --vod-id ID
        download -> (find layout if new streamer) -> detect -> transcribe -> rank (Claude, headless)
        -> render edited clips -> queue
  python pipeline/cloud.py seed    --source asianjeff --vod-id ID
        same, but uses seed/<source>/<id>/rankings.json instead of ranking (already-approved clips)
  python pipeline/cloud.py post                              # post whatever the schedule says is due
  python pipeline/cloud.py status                            # one-screen summary

(--campaign still works as another name for --source.)

Clips are posted with no human approval (Arjun's choice, 2026-11-24). Arjun is only told about
things that need him: submitting a new post on Content Rewards, a YouTube video stuck private,
or a failure. Those arrive as GitHub issues (GitHub app push notification and email).
"""
import argparse
import json
import re
import os
import shutil
import subprocess
import sys
import traceback
from datetime import timedelta, timezone, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import captions, config, state  # noqa: E402
from pipeline.tools import ROOT  # noqa: E402

IST = timezone(timedelta(hours=5, minutes=30))
CLIPS_DIR = ROOT / "output" / "clips"   # uploaded as the run's artifact
PLATFORM_NAMES = captions.PLATFORM_NAMES


def cfg_for(source):
    return config.load(source)


def item_source(q):
    """Queue items from before 2026-11-29 have no `source`; their `campaign` was the streamer id."""
    return q.get("source") or q.get("campaign")


def campaign_active(campaign_id):
    if not campaign_id:
        return True  # general clip
    p = config.CAMPAIGNS / f"{campaign_id}.yaml"
    return p.exists() and bool(config._yaml(p).get("active"))


def py(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


# ---------- notifications ----------

def notify(title, body, labels=("clipper",)):
    """A GitHub issue: the GitHub mobile app pushes it, and GitHub emails it. Falls back to the log."""
    print(f"\n=== NOTIFY: {title}\n{body}\n", flush=True)
    state.log("notify", title=title)
    if not os.environ.get("GH_TOKEN") or not shutil.which("gh"):
        return
    subprocess.run(["gh", "label", "create", labels[0], "--force", "--color", "FFD400"],
                   cwd=ROOT, capture_output=True)
    body += "\n\n@" + os.environ.get("NOTIFY_USER", "arjun87743")
    subprocess.run(["gh", "issue", "create", "--title", title, "--body", body,
                    *sum((["--label", lab] for lab in labels), [])], cwd=ROOT, capture_output=True)


# ---------- watch ----------

def cmd_watch(a):
    """New VODs across all enabled streamers: [{"source", "vod"}]. Streamers take turns: the one
    processed longest ago goes first, and within a streamer the NEWEST new VOD goes first (trend study
    7 Dec 2026: Shorts that won were posted within a day of the moment; a backlog VOD is stale news)."""
    from pipeline import twitch
    done = state.load("processed.json", {})
    finished = {k for k, v in done.items() if v.get("status") in ("done", "failed", "skipped")}
    last_run = {}
    for v in done.values():
        if v.get("source"):
            last_run[v["source"]] = max(last_run.get(v["source"], ""), v.get("at", ""))
    sources = [a.source] if a.source else config.sources()
    found = []
    for sid in sources:
        lay = state.load(f"layouts/{sid}.json", {})
        if lay and not lay.get("ok") and lay.get("give_up") and not config.channel().get("allow_irl"):
            print(f"skip {sid}: no usable layout ({lay.get('reason', '')})", file=sys.stderr)
            continue
        try:
            vods = twitch.new_vods(cfg_for(sid), finished)
        except Exception as e:  # one streamer's channel failing must not stop the others
            print(f"watch {sid} failed: {e}", file=sys.stderr)
            state.log("watch_failed", source=sid, error=str(e)[-300:])
            continue
        if vods:
            newest = sorted(vods, key=lambda v: v["date"] or "")[-1]
            found.append((last_run.get(sid, ""), newest["date"] or "", sid, newest["id"]))
    found.sort()
    print(json.dumps([{"source": sid, "vod": vid} for _, _, sid, vid in found[: a.limit]]))


# ---------- process ----------

def seed_inputs(d, campaign, vod_id):
    """Rankings from seed/ plus a minimal candidates.json covering just those clips."""
    r = json.load(open(ROOT / "seed" / campaign / vod_id / "rankings.json"))
    cands = []
    for c in r["clips"]:
        cands.append({"rank": c["candidate_rank"], "peak": int(c["start"]), "start": c["start"] - 5,
                      "end": c["end"], "start_hms": "", "end_hms": "", "peak_hms": "", "score": c["score"],
                      "chat_z": 0, "audio_z": 0, "cutscene_frac": 0, "chat": []})
    dur = max(c["end"] for c in r["clips"]) + 120
    (d / "candidates.json").write_text(json.dumps({"vod_id": vod_id, "campaign": campaign, "duration_s": dur,
                                                   "candidates": cands, "rejected": []}, indent=1))
    (d / "rankings.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))


def cmd_process(a, seed=False):
    cfg = cfg_for(a.source)
    d = ROOT / "data" / a.source / a.vod_id
    done = state.load("processed.json", {})
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    try:
        from pipeline import twitch
        print(f"== download {a.source} {a.vod_id}", flush=True)
        twitch.download(a.vod_id, d)
        title = twitch.vod_title(a.vod_id)
        print(f"   title: {title}", flush=True)
        chan = config.channel()
        chapters = twitch.vod_chapters(a.vod_id)
        (d / "chapters.json").write_text(json.dumps(chapters, indent=1))
        kinds = {twitch.kind(c["category"], title, chan) for c in chapters} or {twitch.kind(None, title, chan)}
        print(f"   chapters: {', '.join(c['category'] or '?' for c in chapters) or 'none'} -> {sorted(kinds)}",
              flush=True)
        if kinds == {"skip"}:
            done[a.vod_id] = {"status": "skipped", "source": a.source, "at": state.iso(),
                              "reason": f"category not clipped: {chapters[0]['category'] if chapters else title}"}
            state.save("processed.json", done)
            print("skipped: category not clipped")
            return
        irl = "game" not in kinds  # IRL only: full-frame clips, no facecam layout needed
        if not irl and not cfg.get("layout"):
            from pipeline import layout_auto
            print("== find layout (new streamer)", flush=True)
            game = [[c["start"], c["end"]] for c in chapters
                    if twitch.kind(c["category"], title, chan) == "game"]
            res = layout_auto.ensure(a.source, a.vod_id, d, game)
            if not res.get("ok") and "irl" in kinds:
                print(f"   no facecam layout ({res.get('reason')}): clipping only the IRL parts", flush=True)
            elif not res.get("ok"):
                done[a.vod_id] = {"status": "skipped", "source": a.source, "at": state.iso(),
                                  "reason": f"no layout: {res.get('reason')}"}
                state.save("processed.json", done)
                if res.get("give_up") and not res.get("cached"):  # notify once, on the try that gave up
                    notify(f"Clipper: can't set up {cfg['source'].get('name', a.source)}",
                           f"Could not find a usable facecam layout for `{a.source}` after "
                           f"{res.get('tries')} tries, so this streamer is skipped.\n\nLast reason: "
                           f"{res.get('reason')}\n\nFix: add a `layout:` block to sources/{a.source}.yaml "
                           f"or set `enabled: false`.")
                print(f"skipped: {res.get('reason')}")
                return
            else:
                cfg = cfg_for(a.source)
        cfg["vod_title"] = title  # picks the game hashtags
        if seed:
            seed_inputs(d, a.source, a.vod_id)
        else:
            print("== detect", flush=True)
            # Tell detect which parts can be clipped, so its top candidates all come from those parts.
            # (7 Dec: on a 24/7 Lacy VOD every top candidate fell in GTA parts that have no facecam
            # layout, so the run ended with 0 candidates although the IRL parts had moments.)
            ranges = [[c["start"], c["end"]] for c in chapters
                      if clip_cfg(cfg, a.source, chapters, title or cfg.get("vod_title", ""), c["start"])]
            rp = d / "clip_ranges.json"
            if chapters and len(ranges) < len(chapters):
                rp.write_text(json.dumps(ranges))
                print(f"   clipping {len(ranges)} of {len(chapters)} parts", flush=True)
            elif rp.exists():
                rp.unlink()
            py("pipeline/detect.py", "--campaign", a.source, "--vod-id", a.vod_id)
            cands = json.loads((d / "candidates.json").read_text()) if (d / "candidates.json").exists() else {}
            if cands.get("candidates") and chapters:  # drop moments in parts we never clip, before ranking
                keep = [c for c in cands["candidates"]
                        if clip_cfg(cfg, a.source, chapters, title or cfg.get("vod_title", ""), c["start"])]
                if len(keep) < len(cands["candidates"]):
                    print(f"   {len(cands['candidates']) - len(keep)} candidates in unclipped parts dropped")
                    cands["candidates"] = keep
                    (d / "candidates.json").write_text(json.dumps(cands, indent=1, ensure_ascii=False))
            if not cands.get("candidates"):  # nothing to clip (e.g. a short or quiet stream): done, not an error
                done[a.vod_id] = {"status": "done", "source": a.source, "title": title, "at": state.iso(),
                                  "run_id": run_id, "clips": [], "note": "no candidates"}
                state.save("processed.json", done)
                print("\n0 candidates: nothing to clip in this VOD")
                return
        print("== transcribe", flush=True)
        py("pipeline/transcribe.py", "--campaign", a.source, "--vod-id", a.vod_id)
        if not seed:
            print("== rank (Claude, headless)", flush=True)
            py("pipeline/autorank.py", "--campaign", a.source, "--vod-id", a.vod_id,
               "--streamer", cfg["source"].get("name", a.source), *(["--irl"] if irl else []))
        print("== render", flush=True)
        if getattr(a, "rerender", False):  # replace this VOD's not-yet-posted clips
            queue = state.load("queue.json", [])
            keep = [q for q in queue if not (q["vod_id"] == a.vod_id and not q.get("posts"))]
            print(f"   rerender: dropped {len(queue) - len(keep)} unposted clips of this VOD", flush=True)
            state.save("queue.json", keep)
        queued = render_and_queue(cfg, d, a.source, a.vod_id, run_id, chapters=chapters, title=title)
        done[a.vod_id] = {"status": "done", "source": a.source, "title": title, "at": state.iso(), "run_id": run_id,
                          "clips": queued, "seed": seed}
        state.save("processed.json", done)
        state.log("processed", source=a.source, vod_id=a.vod_id, clips=len(queued), run_id=run_id)
        print(f"\n{len(queued)} clips queued from VOD {a.vod_id}")
    except Exception as e:
        tries = done.get(a.vod_id, {}).get("tries", 0) + 1
        if isinstance(e, subprocess.CalledProcessError) and e.returncode == 75:
            tries -= 1  # Claude plan limit (autorank USAGE_LIMIT_EXIT): retry later, it is not this VOD's fault
        done[a.vod_id] = {"status": "failed" if tries >= 3 else "retry", "source": a.source, "tries": tries,
                          "at": state.iso(), "error": str(e)[-500:]}
        state.save("processed.json", done)
        state.log("process_failed", vod_id=a.vod_id, error=str(e)[-300:])
        if tries >= 3:
            notify(f"Clipper: VOD {a.vod_id} failed 3 times",
                   f"Processing stopped for this stream after 3 attempts.\n\n```\n{traceback.format_exc()[-2500:]}\n```")
        raise


def clip_cfg(cfg, source, chapters, title, t):
    """Settings for one clip: IRL parts of a stream are rendered full-frame and are always general
    clips (a campaign is for its game). None for a part that is never clipped."""
    from pipeline import twitch
    chan = config.channel()
    cat = twitch.category_at(chapters, t) if chapters else None
    k = twitch.kind(cat, title, chan)
    if k == "skip":
        return None
    if k == "game":
        # layout_games: the facecam layout was learned on these games only; other games put the
        # facecam elsewhere and the crops land on menus or black (SkiiMaskTimmy on Witchfire, 7 Dec)
        lg = cfg.get("layout_games")
        if lg and not re.search(lg, cat or title or "", re.I):
            return None
        return cfg if cfg.get("layout") else None  # no facecam layout: gameplay parts can't be framed
    out = config.load(source, with_campaign=False)
    out["vod_title"], out["irl"] = cfg.get("vod_title"), True
    return out


def render_and_queue(cfg, d, source, vod_id, run_id, chapters=None, title=""):
    from pipeline import edit_layer, rankings
    r = json.load(open(d / "rankings.json"))
    trans = json.load(open(d / "transcripts.json"))
    trans_by_rank = {v["rank"]: v for v in trans.values()}
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    queue = state.load("queue.json", [])
    known = {q["clip_id"] for q in queue} | {p["clip_id"] for p in state.load("posts.json", [])}  # never repost
    kept = sorted([c for c in r["clips"] if c.get("keep")], key=lambda c: -c["score"])
    out = []
    for idx, c in enumerate(kept):
        clip_id = f"{source}_{vod_id}_c{c['candidate_rank']:02d}"
        if clip_id in known:
            continue
        ccfg = clip_cfg(cfg, source, chapters or [], title or cfg.get("vod_title", ""), c["start"])
        if ccfg is None:
            print(f"  {clip_id}: part of the stream that is not clipped (category or no layout), skipped",
                  flush=True)
            continue
        try:
            video = edit_layer.render_edited(d, ccfg, r, c, idx, trans_by_rank, CLIPS_DIR)
        except Exception as e:  # one bad clip must not sink the batch
            print(f"  render failed for {clip_id}: {e}", flush=True)
            state.log("render_failed", clip_id=clip_id, error=str(e)[-300:])
            continue
        meta = json.load(open(video.with_suffix(".json")))
        hook = meta["hook_used"] or rankings.edit_fields(c)[0]["hook_text"]
        meta["post_title"] = c.get("title")
        auto = config.channel().get("autopost", {}).get("platforms", [])
        targets = [p for p in captions.platforms(ccfg, meta) if p in auto]
        texts = {p: captions.for_platform(ccfg, meta, hook, p) for p in targets}
        queue.append({"clip_id": clip_id, "vod_id": vod_id, "source": source, "run_id": run_id,
                      "campaign": ccfg.get("campaign_id"), "campaign_url": ccfg.get("campaign_url"),
                      "irl": bool(ccfg.get("irl")),
                      "file": video.name, "score": c["score"], "angle": (c.get("angle") or "").lower(),
                      "summary": c.get("summary", ""), "hook": hook, "duration_s": meta["duration_s"],
                      "added_at": state.iso(), "pending": targets, "texts": texts, "posts": {}})
        out.append(clip_id)
        state.save("queue.json", queue)
    return out


# ---------- post ----------

def due_platforms(cfg, posts_log, now_ist):
    """Platforms that may post right now: inside a posting hour, under the daily cap, gap respected."""
    ap = cfg.get("autopost", {})
    if now_ist.hour not in ap.get("post_hours_ist", []) and not os.environ.get("CLIPPER_POST_NOW"):
        return []
    out = []
    for p in ap.get("platforms", []):
        mine = [x for x in posts_log if x["platform"] == p and x.get("ok")]
        last = max((state.parse(x["at"]) for x in mine), default=None)
        today = [x for x in mine if state.parse(x["at"]).astimezone(IST).date() == now_ist.date()]
        if len(today) >= ap.get("per_day", 2):
            continue
        if last and state.now() - last < timedelta(hours=ap.get("min_gap_hours", 6)) - timedelta(minutes=20):
            continue
        out.append(p)
    return out


def blocked_clips():
    """Clip ids pulled by hand (one per line in blocked_clips.txt, # for notes). Never posted."""
    f = ROOT / "blocked_clips.txt"
    if not f.exists():
        return set()
    return {l.split("#")[0].strip() for l in f.read_text().splitlines() if l.split("#")[0].strip()}


def postable(q, platform, max_age_days):
    """Waiting for this platform, not too old, not blocked, and (for a campaign clip) the campaign is
    still live. Clips of an ended campaign stay parked: they carry its Ad label and #ad caption."""
    if platform not in q["pending"] or not campaign_active(q.get("campaign")):
        return False
    if q["clip_id"] in blocked_clips():
        return False
    age = state.now() - state.parse(q["added_at"])
    return age <= timedelta(days=max_age_days)


def pick(queue, platform, recent, ap):
    """Best clip for this platform.
    recent: this platform's ok posts, newest last (each has clip_id, angle, source, campaign).
    Paid campaign clips go first while they are under max_campaign_share of the last campaign_window
    posts. Then prefer a different streamer and a different angle than the last post; best score wins."""
    options = [q for q in queue if postable(q, platform, ap.get("max_age_days", 10))]
    if ap.get("only_enabled_sources"):  # single-streamer channel: queued clips of paused streamers wait
        enabled = set(config.sources())
        options = [q for q in options if item_source(q) in enabled]
    if not options:
        return None
    window = recent[-ap.get("campaign_window", 6):]
    share = sum(bool(x.get("campaign")) for x in window) / max(len(window), 1)
    paid = [q for q in options if q.get("campaign")]
    free = [q for q in options if not q.get("campaign")]
    if paid and (not window or share < ap.get("max_campaign_share", 0.34)) and \
            not (window and window[-1].get("campaign")):
        options = paid
    elif free:
        options = free
    elif paid and ap.get("campaign_fills_empty_slots", True):
        options = paid  # no general clip left: a paid clip beats an empty slot
    else:
        return None
    last = recent[-1] if recent else None
    if last and ap.get("avoid_same_source_back_to_back", True):
        options = [q for q in options if item_source(q) != last.get("source")] or options
    if last and ap.get("avoid_same_angle_back_to_back", True) and last.get("angle"):
        options = [q for q in options if q["angle"] != last["angle"]] or options
    # Best score first; on ties the freshest clip wins (trend study 7 Dec 2026: views come from
    # people searching today's moment, so a clip loses value every day it waits).
    return sorted(options, key=lambda q: (-q["score"], -state.parse(q["added_at"]).timestamp()))[0]


def fetch_video(item):
    path = CLIPS_DIR / item["file"]
    if path.exists():
        return path
    if item["run_id"] == "local":
        raise FileNotFoundError(path)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["gh", "run", "download", item["run_id"], "-n", f"clips-{item['vod_id']}", "-D", str(CLIPS_DIR)],
                   cwd=ROOT, check=True)
    return path


def cmd_post(a):
    from pipeline import platforms
    cfg = config.channel()
    ap = cfg.get("autopost", {})
    queue = state.load("queue.json", [])
    posts_log = state.load("posts.json", [])
    now_ist = state.now().astimezone(IST)
    plats = due_platforms(cfg, posts_log, now_ist)
    if not plats or not any(q["pending"] for q in queue):
        print(f"nothing due at {now_ist:%H:%M} IST (platforms due: {plats or 'none'}, "
              f"queued: {sum(bool(q['pending']) for q in queue)})")
        return
    new_posts = []
    for p in plats:
        recent = [x for x in posts_log if x["platform"] == p and x.get("ok")]
        item = pick(queue, p, recent, ap)
        if not item:
            print(f"{p}: nothing postable (queue empty, too old, or campaign ended)")
            continue
        t = dict(item["texts"][p])
        if not item.get("campaign"):  # clips queued before 5 Dec still carry Twitch branding
            import re
            for k in ("title", "text"):
                t[k] = re.sub(r"\s*#twitch\b", "", re.sub(r" on Twitch\b", "", t.get(k) or "", flags=re.I),
                              flags=re.I)
        try:
            video = fetch_video(item)
            res = platforms.post(p, video, t["title"], t["text"])
            entry = {"at": state.iso(), "platform": p, "clip_id": item["clip_id"], "angle": item["angle"],
                     "source": item_source(item), "campaign": item.get("campaign"),
                     "campaign_url": item.get("campaign_url"), "ok": True, **res}
            item["posts"][p] = res["url"]
            new_posts.append(entry)
            print(f"posted {item['clip_id']} to {p}: {res['url']}", flush=True)
        except Exception as e:
            entry = {"at": state.iso(), "platform": p, "clip_id": item["clip_id"], "ok": False, "error": str(e)[-500:]}
            item.setdefault("failures", {}).setdefault(p, 0)
            item["failures"][p] += 1
            print(f"FAILED {item['clip_id']} on {p}: {e}", flush=True)
            if item["failures"][p] >= 3:
                notify(f"Clipper: posting to {PLATFORM_NAMES.get(p, p)} keeps failing",
                       f"Clip `{item['clip_id']}` failed 3 times on {p}; it is skipped there now.\n\n"
                       f"Last error:\n```\n{str(e)[-1500:]}\n```")
        if entry["ok"] or item.get("failures", {}).get(p, 0) >= 3:
            item["pending"] = [x for x in item["pending"] if x != p]
        posts_log.append(entry)
        state.save("queue.json", queue)
        state.save("posts.json", posts_log)
        state.log("post", platform=p, clip_id=item["clip_id"], ok=entry["ok"])

    # Only paid campaign posts need submitting; general clips just grow the channel.
    paid = [x for x in new_posts if x.get("ok") and x.get("campaign")]
    if paid:
        ccfg = cfg_for(paid[0]["source"])
        mins = ccfg.get("rules", {}).get("submit_within_minutes", 30)
        lines = [f"- **{PLATFORM_NAMES.get(x['platform'], x['platform'])}**: {x['url']}"
                 + (f"\n  - ⚠️ {x['note']}" if x.get("note") else "") for x in paid]
        notify(f"Submit now: {paid[0]['clip_id']} ({len(paid)} post{'s' if len(paid) > 1 else ''})",
               f"New campaign posts are live. Submit each link on Content Rewards within {mins} minutes:\n"
               f"{paid[0].get('campaign_url')}\n\n" + "\n".join(lines)
               + "\n\nClose this issue once submitted.")


# ---------- status ----------

def cmd_status(a):
    queue = state.load("queue.json", [])
    posts = state.load("posts.json", [])
    done = state.load("processed.json", {})
    ok = [p for p in posts if p.get("ok")]
    print(f"VODs processed: {sum(v.get('status') == 'done' for v in done.values())}   "
          f"failed: {sum(v.get('status') == 'failed' for v in done.values())}")
    waiting = [q for q in queue if q["pending"]]
    parked = [q for q in waiting if not campaign_active(q.get("campaign"))]
    print(f"Clips queued (still to post somewhere): {len(waiting) - len(parked)}"
          f"   parked (campaign ended): {len(parked)}")
    by_src = {}
    for q in waiting:
        if q not in parked:
            by_src[item_source(q)] = by_src.get(item_source(q), 0) + 1
    if by_src:
        print("  by streamer: " + ", ".join(f"{k} {v}" for k, v in sorted(by_src.items())))
    print(f"Posts: {len(ok)} ok, {len(posts) - len(ok)} failed")
    for p in ok[-10:]:
        print(f"  {p['at'][:16]}  {p['platform']:<15} {p['clip_id']}  {p['url']}")
    nxt = sorted([q for q in waiting if q not in parked], key=lambda q: (-q["score"], q["added_at"]))[:3]
    for q in nxt:
        print(f"  next: {q['clip_id']} ({q['score']}) -> {', '.join(q['pending'])}  {q['hook']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["watch", "process", "seed", "post", "status"])
    ap.add_argument("--source", "--campaign", dest="source", help="streamer id (sources/<id>.yaml)")
    ap.add_argument("--vod-id")
    ap.add_argument("--limit", type=int, default=1)
    ap.add_argument("--rerender", action="store_true", help="replace this VOD's unposted clips")
    a = ap.parse_args()
    if a.cmd in ("process", "seed") and not (a.vod_id and a.source):
        ap.error("--source and --vod-id are required")
    {"watch": cmd_watch, "process": cmd_process, "seed": lambda x: cmd_process(x, seed=True),
     "post": cmd_post, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
