# ClipMob GG playbook

What goes viral right now in gaming stream clips, and how our clips compare. Updated by the weekly
trend study (Claude). Rules that come out of it live in `pipeline/rank_rules.md` and the edit settings
(`channel.yaml`, `pipeline/edit_layer.py`, `pipeline/render.py`). Raw measurements: `trends` branch.

Last study: 7 Dec 2026 (Shorts uploaded 30 Nov to 7 Dec). Views, lengths and channels from YouTube via
Firecrawl's youtube-com provider (search with type shorts and upload_date week, then video_details).

## What is working now

**1. This week's event, posted within a day.** The biggest clips of our streamers were all about that
week's news and went up within 24 h of the moment:
"Sit down Ron😭" ($25,000 Fortnite cup, AsianJeff's own channel), 29 s, [198K](https://www.youtube.com/shorts/F28gYQ3eOBQ);
"Clix's FIRST WIN of Fortnite 2 🏆👀" (Clix's own channel, 21 h before ours), 27 s, [80K](https://www.youtube.com/shorts/bH2h_5XmoQ4);
"Lacy & Clix react to Ron and his duo getting 1v2'd at their $25,000 Fortnite cup 😳🥀" (Gaming TV), 31 s, [25K](https://www.youtube.com/shorts/g-ze_d3sHmE);
"Speed and Kai Cenat got the SAME GTA 6 ending 😭" (Free Roam Wire), 23 s, [24K](https://www.youtube.com/shorts/9yU3VTsdfxo);
Clix reacting to the Fortnite Infinite live event, 13K to 14K from two fan channels.
Fortnite Infinite ("Fortnite 2") launched 5 to 6 Dec and is the hottest search this week
(Clix's channel: 912K, 286K, 251K on Fortnite 2 Shorts in 1 to 2 days).

**2. One beat, 10 to 15 s.** Third-party clip channel winners this week: Kai Cenat trolls Rakai 10 s
[13K](https://www.youtube.com/shorts/BbQUAyWBRzs); "Jason Found The Coolest Employee" 11 s
[20K](https://www.youtube.com/shorts/n7DpApmNNpo); Jynxzi egg throw 15 s [36K](https://www.youtube.com/shorts/RFlM7kFQN1M);
"CaseOh Is NEVER Getting That Car Back" 15 s [44K](https://www.youtube.com/shorts/45DBdGVLKJA).
Longer only for a duo back-and-forth: "Lacy Shows Jason Why He Never Grows His Hair Out😭" 28 s
[70K](https://www.youtube.com/shorts/rBZTAsT9x08).

**3. Titles: setup then twist, or two streamers compared.** "Jynxzi Said 'This Is Gonna Land On A
Random' In GTA 6... Then It Did 😭🥚"; "Speed and Kai Cenat got the SAME GTA 6 ending". Winning
descriptions retell the moment in one sentence, credit the stream link and add keywords
(Free Roam Wire, Vault Streams). 😭 and 💀 still dominate.

**4. Friends and IRL still beat gameplay.** Lacy and Jason (70K), Kai Cenat with friends (11K to 17K),
Jynxzi with Sketch (63K). Unchanged from last week.

**5. Crowded streamers stay small.** Boeshi: best 1.3K this week ("Boeshi swears this is his REAL
voice", [1.3K](https://www.youtube.com/shorts/Ymv_xNZEob4)), most under 700. SkiiMaskTimmy and
DiegoLoveless clips from other channels mostly under 1K. IShowSpeed is clipped by hundreds of channels.

**Editing:** pacing, caption position and loudness of top Shorts still cannot be measured (YouTube
blocks yt-dlp from GitHub runners and from Claude's workspace; trend run 7 Dec stopped early again).

## Our results (7 Dec, 05:10 UTC)

29 YouTube Shorts, **167 views in total, median 3**. All public, no longer stuck at 0.
Best: AsianJeff "$25,000 tournament" YouTube intro [24](https://www.youtube.com/shorts/lrjLI3dlw-A),
SypherPK gold skins in Fortnite [23](https://www.youtube.com/shorts/myx4eolfzvA), Clix at FNCS
[22](https://www.youtube.com/shorts/tLT3TGyTpPg), AsianJeff "25 million people" [18](https://www.youtube.com/shorts/NZKNCrRB7kI).
All four name a searchable event or number. Worst: IShowSpeed 0 and 1, Boeshi 1 to 9 (8 posts, avg 3),
Clix's Fortnite Infinite first win 1 (posted 21 h after Clix's own Short of the same moment).
Instagram: 36 Reels, 9 likes in total; views still unreadable (token lacks `instagram_manage_insights`).
Studio on 5 Dec: 64% swiped away; most views come from search, not the Shorts feed.

## How our clips differ

- Late: clips reached the feed 2 to 60 h after being queued, from VODs up to about 10 days old, because the
  pipeline processed each streamer's OLDEST new VOD first. Winners are posted the same day.
- Long: clips queued 30 Nov to 6 Dec average 24 s (15 to 38 s); single-beat winners are 10 to 15 s.
- Weak picks: almost every clip scores 5 or 6; the last four queued are all 5s.
- Titles name the streamer but rarely the event people are searching ("Fortnite Infinite", "$25,000 cup").

## Changelog

- 2026-12-07: third study. Newest VOD first per streamer; VODs older than 4 days skipped (was 7);
  queued clips expire after 5 days (was 10); fresher clip wins ties when posting. Clips may be 10 s
  (was 15), validator warns over 25 s. Rank rules: "This week's news" section (event, first or
  milestone = +1 score, event name in the title), aim 10 to 18 s, setup-then-twist and
  two-streamer title shapes.
- 2026-11-30 (later): IRL and just chatting streams are clipped too, full-frame.
- 2026-11-30: second study. Aim 15 to 20 s, keep a 6 only when fewer than 3 moments score 7+,
  strong-verb titles, loop endings and outro `none` for half of each batch.
- 2026-11-29: first study. Ranker writes a streamer-first `title`; trend.yml added (PRs #23, #25).
