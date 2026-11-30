"""Post captions for clips: per-platform text built from the campaign config.

`build()` makes the human-readable caption file (review page, manual posting).
`for_platform()` returns the exact text the auto-poster uses for one platform.
General clips use channel.yaml wording (credit the streamer, no ad disclosure). Clips of a streamer
with an active campaign use campaigns/<campaign>.yaml on top; any campaign field still set to TODO
makes the caption INCOMPLETE, and the auto-poster refuses to post it.
"""
from datetime import date

PLATFORM_NAMES = {"tiktok": "TikTok", "instagram": "Instagram Reels",
                  "youtube_shorts": "YouTube Shorts", "x": "X"}

# Rotated per clip so captions are not identical (hard rule 10).
TEMPLATES = ["{hook}", "{hook} 😭", "{hook} | {streamer}"]


def _todo(v):
    return v is None or (isinstance(v, str) and v.strip().upper() == "TODO") or \
        (isinstance(v, list) and any(_todo(x) for x in v))


def platforms(cfg, meta):
    """Where this clip may be posted: allowed for the clip when rendered AND still in the campaign config."""
    return [p for p in meta["platforms_ok"] if p in cfg.get("platforms", [])]


def missing_fields(cfg):
    if not cfg.get("campaign_id"):
        return []  # general clip: nothing campaign-specific to fill in
    cap = cfg.get("caption", {})
    missing = [k for k in ("required_text", "required_hashtags") if _todo(cap.get(k))]
    if _todo(cfg.get("campaign_url")):
        missing.append("campaign_url")
    return missing


def game_tags(cfg):
    """Hashtags for the game, matched on the stream title against channel.yaml `games`."""
    import re
    title = cfg.get("vod_title") or ""
    if cfg.get("irl"):  # an IRL part of a stream: the game in the title is not what the clip shows
        return list(cfg.get("irl_hashtags") or [])
    for pattern, tags in (cfg.get("games") or {}).items():
        if re.search(pattern, title, re.I):
            return list(tags)
    return []


def tag_list(cfg, platform):
    cap = cfg.get("caption", {})
    tags = [cap.get("disclosure_caption") or ""]
    req = cap.get("required_hashtags") or []
    tags += [t for t in req if not _todo(t)]
    tags += game_tags(cfg)                   # from the stream title (channel.yaml games)
    tags += cap.get("hashtags") or []        # the streamer's own tags (sources/<id>.yaml)
    tags += cap.get("extra_hashtags") or []  # channel tags, or the campaign's when one is active
    if platform == "youtube_shorts":
        tags.append("#shorts")
    out = []
    for t in tags:  # dedupe, keep order
        if t and t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return " ".join(out)


def post_title(meta, hook, streamer):
    """Post title: the ranker's `title` (streamer first, see rank_rules.md), else "<streamer>: <hook>".
    The streamer's name is always in it, since people search for it."""
    t = " ".join(str(meta.get("post_title") or "").split())[:90]
    if not t:
        return f"{streamer}: {hook}" if streamer else hook
    if streamer and streamer.lower() not in t.lower():
        t = f"{streamer}: {t}"
    return t


def for_platform(cfg, meta, hook, platform):
    """{'title', 'text'} ready to post. Raises if campaign fields are incomplete."""
    missing = missing_fields(cfg)
    if missing:
        raise ValueError(f"campaign caption fields incomplete: {', '.join(missing)}")
    cap = cfg.get("caption", {})
    src = cfg.get("source", {})
    streamer = src.get("name") or src.get("channel", "")
    title = post_title(meta, hook, streamer)
    line = title if meta.get("post_title") else \
        TEMPLATES[meta["candidate_rank"] % len(TEMPLATES)].format(hook=hook, streamer=streamer)
    req_text = "" if _todo(cap.get("required_text")) else cap["required_text"].strip()
    credit = (cap.get("credit") or "").format(streamer=streamer, channel=src.get("channel", ""))
    body = " ".join(x for x in [line, req_text, cap.get("mention", "")] if x)
    if credit and not cfg.get("campaign_id"):
        body = f"{body}\n{credit}"
    if platform == "youtube_shorts":
        ad = " #ad" if cap.get("disclosure_caption") else ""
        return {"title": f"{title[:100 - len(ad)]}{ad}", "text": f"{body}\n{tag_list(cfg, platform)}"}
    if platform == "x":
        return {"title": "", "text": f"{body} {tag_list(cfg, platform)}"[:280]}
    return {"title": "", "text": f"{body}\n\n{tag_list(cfg, platform)}"}


def build(cfg, meta, hook):
    """Return (text, complete). text is the whole caption file."""
    meta = {**meta, "platforms_ok": platforms(cfg, meta)}
    missing = missing_fields(cfg)

    parts = []
    if missing:
        parts.append("!!! INCOMPLETE: DO NOT POST YET !!!")
        parts.append(f"Fill these in campaigns/{cfg['id']}.yaml from the campaign page, then re-approve: "
                     + ", ".join(missing))
        parts.append("")
    parts += [
        f"Clip: {meta['clip_id']}   Campaign: {cfg.get('name', cfg['id'])}   Approved: {date.today().isoformat()}",
        f"Video: output/approved/{meta['clip_id']}.mp4   Length: {meta['duration_s']:.0f}s",
        f"Post on: {', '.join(PLATFORM_NAMES.get(p, p) for p in meta['platforms_ok'])}",
    ]
    skipped = [p for p in cfg.get("platforms", []) if p not in meta["platforms_ok"]]
    if skipped:
        parts.append(f"Do NOT post on: {', '.join(PLATFORM_NAMES.get(p, p) for p in skipped)} "
                     "(violence in the first 7 s)")
    parts.append("")

    if not missing:
        for p in meta["platforms_ok"]:
            parts.append(f"===== {PLATFORM_NAMES.get(p, p)} =====")
            t = for_platform(cfg, meta, hook, p)
            if t["title"]:
                parts.append(f"Title: {t['title']}")
                parts.append(f"Description: {t['text']}")
            else:
                parts.append(t["text"])
            parts.append("")

    parts += [
        "===== Checklist =====",
        "[ ] Watched the whole clip once more (captions, no spoilers, facecam visible)",
        "[ ] Posted from the account connected to Content Rewards",
        f"[ ] Submitted the post URL on the campaign page within {cfg.get('rules', {}).get('submit_within_minutes', 30)} minutes",
        "[ ] Logged post URL and time (tracking)",
        "[ ] This exact clip is used for THIS campaign only (re-cut for any other campaign)",
    ]
    return "\n".join(parts) + "\n", not missing
