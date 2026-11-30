# ClipMob GG playbook

What goes viral right now in gaming stream clips, and how our clips compare. Updated by the weekly
trend study (Claude). Rules that come out of it live in `pipeline/rank_rules.md` and the edit settings
(`channel.yaml`, `pipeline/edit_layer.py`, `pipeline/render.py`). Raw measurements: `trends` branch.

Last study: 30 Nov 2026 (Shorts uploaded 23 to 30 Nov). View counts from YouTube via Firecrawl's
youtube-com provider (exact views, length, likes, publish time).

## What is working now

**Length: 13 to 20 s for one moment.** This week's winners for our streamers:
"Lacy Trolled Jason While He Was Crying! 😭🌮", 14 s, [66.5K](https://www.youtube.com/shorts/fvTHYAaSBr8);
"JasonTheWeen Keeps Making the Same Mistake 😭💀", 13 s, [29K](https://www.youtube.com/shorts/8NJyzK10ezU);
"Clix Turned a 17 Year Old Into a Fortnite Pro With a $2,000 PC", 20 s, [26.7K](https://www.youtube.com/shorts/XBBtnekf3xQ);
"AsianJeff About to Say it💀", 27 s, [25.5K](https://www.youtube.com/shorts/WHC5oRohODE);
"Boeshi pleads self-defense in GTA 6 😭", 16 s, [1.2K](https://www.youtube.com/shorts/AvA2-cNCv1E).
Longer clips win only with a story or a duo back-and-forth: Jason ghillie suit prank 50 s
[37K](https://www.youtube.com/shorts/Vxtxbx2Ozuw), GTA 6 bug compilation 34 s [28.7K](https://www.youtube.com/shorts/kpO_-GAb-1w).

**Titles: streamer first, a strong verb, a concrete detail, one or two emoji.** Verbs that win:
trolled, exposes, sneaks into, got cooked, keeps making the same mistake, jinxes. Details that win:
"$2,000 PC", "$1,700 rental supercar", "10 seconds". 😭 and 💀 (often both) dominate.
Flat titles lose even on the same streamer ("Boeshi Loses It During GTA 6 Stream!" 418 vs
"Boeshi pleads self-defense" 1.2K).

**Moment types that win:**
1. Friends pranking, exposing or roasting each other while laughing (Lacy and Jason: 27K to 66K).
2. The streamer revealing something about himself, money or career (Clix $2,000 PC 26.7K; Jason
   subathon earnings 291K).
3. Overconfidence then instant failure (AsianJeff supercar jinx 17K, "I should be fine" 920).
4. Compilations of many streamers in GTA 6 (bugs 28.7K, "Streamers who showed up in GTA 6" 17K,
   "GTA 6 is already breaking streamers" 9.4K). We do not make these yet.

**The biggest numbers are IRL, not gaming.** One Jason fan channel (@JasonTheWeenHub) got 291K to
345K on four IRL / just chatting clips this week (Thanksgiving pho, "King of Arlington", monitor
prank). Since 30 Nov we clip IRL parts of streams too (Arjun: maximise views and followers).

**Boeshi stays crowded.** About 25 Boeshi Shorts this week from other clippers; the best reach
1.0K to 1.2K, most under 300. The campaign pays from 3K views per clip, which nobody hits.

**Editing (guides, Nov 2026):** retention and replays drive Shorts; tight cuts, no wind-down, end so
the clip loops into its start; captions readable on mute. Pacing, caption position and loudness of
top Shorts still cannot be measured: YouTube blocks yt-dlp from GitHub runners and from Claude's
workspace (trend runs 29 and 30 Nov).

## Our results (30 Nov, 05:00 UTC)

All 8 YouTube Shorts: **0 to 7 views**, and every Short posted since 29 Nov shows **0 views**, even
10 h after posting (e.g. [Clix "You told me yes, and then no"](https://www.youtube.com/shorts/i9G42eQGPhE),
39 s, 0 views after 10.5 h). Instagram: 9 Reels, 0 likes on 8, 1 like on 1; views unreadable
(token lacks `instagram_manage_insights`).

A new Short that gets literally zero views across 8 posts points at a channel-level problem, not
the clips: check YouTube Studio for a reused-content or spam limit and the channel's status.
Note: none of the streamer-first titles (PR #24) has reached YouTube yet; the 8 live Shorts all
have old quote titles.

## How our clips differ

- Still too long: clips queued since the 29 Nov change average 27 s (23 to 34 s); winners 13 to 20 s.
- Too many average clips: most of the queue scores 6 ("usable with a strong hook").
- Titles: the new streamer-first titles use flat verbs ("Boeshi escapes the cops in GTA 6 😳",
  "Clix reacts to Pollo's Victory Royale") instead of a twist with a concrete detail.
- Every edit gets a 2 s reaction outro, so clips end on a wind-down instead of looping.

## Changelog

- 2026-11-30 (later): IRL and just chatting streams are clipped too, full-frame (camera picture
  centre-cropped to 3:4 over a blurred fill), found per chapter by Twitch category; IRL clips are
  never campaign clips. Lacy and Jason, skipped so far for having no facecam, now get clips.
- 2026-11-30: second study. Rank rules: aim 15 to 20 s (validator warns over 30 s), keep a 6 only
  when fewer than 3 moments score 7+, new winning moment types (friend pranks and roasts, concrete
  numbers), strong-verb titles, loop endings and outro `none` for half of each batch.
  Found: every YouTube Short gets 0 views (possible channel limit, Arjun to check Studio).
- 2026-11-29: first study. Ranker writes a streamer-first `title` and aims for 15 to 25 s (PR #24).
  Added trend.yml (PRs #23, #25) to measure top Shorts and pull our stats; YouTube blocks downloads
  from runners, so it stops early and still saves Instagram stats.
