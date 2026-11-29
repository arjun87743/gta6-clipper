# ClipMob GG playbook

What goes viral right now in gaming stream clips, and how our clips compare. Updated by the weekly
trend study (Claude). Rules that come out of it live in `pipeline/rank_rules.md` and the edit settings
(`channel.yaml`, `pipeline/edit_layer.py`, `pipeline/render.py`). Raw measurements: `trends` branch.

Last study: 29 Nov 2026 (Shorts uploaded 22 to 29 Nov).

## What is working now

**Length: short.** The best single-moment clips of our streamers this week are 13 to 19 s:
Clix World Cup at 13, 16 s, [42K](https://www.youtube.com/shorts/ae_GPH3zl5Q);
Clix still at his peak, 16 s, [28K](https://www.youtube.com/shorts/GFJKJxO74-0);
Clix chug splash, 17 s, [26K](https://www.youtube.com/shorts/CIwVOk8VJIg);
Lacy and Jason, 19 s, [28.7K](https://www.youtube.com/shorts/2Z0r4gTvGTc);
AsianJeff supercar jinx, 14 s, [17K](https://www.youtube.com/shorts/GN-PCK3kr_0);
Jason calls out Lacy, 13 s, [9.6K](https://www.youtube.com/shorts/f-c7E3d_Jao).
Only compilations run longer (24 to 52 s, 10K to 19K).

**Titles: streamer name first, situation with a twist, one emoji.** "Boeshi was so cool in GTA 6...
for 10 seconds", "AsianJeff jinxes his $1,700 rental supercar 💀", "Clix Finally Got His Chug Splash 💀".
Nearly every top clip names the streamer at the start; 💀 and 😭 dominate. Instagram captions add a
question for comments ("Who's robbing the store first?") and a credit line.

**Moment types that win:**
1. Overconfidence then instant failure (jinx, "I should be fine", "so cool... for 10 seconds").
2. The streamer revealing something about himself or his career. For Clix these beat gameplay
   clips 5 to 10x (42K, 28K vs 1K to 6K for plays).
3. Two streamers playing off each other (Lacy and Jason: call-outs, pranks, kind moments; 1K to 29K).
4. Ranked compilations ("Ranking the funniest GTA 6 streamer moments", 10K to 19K). We do not make
   these yet.

**Competition: Boeshi is crowded.** About 25 Boeshi clips went up in 24 h from other campaign
clippers; the best got 875 to 1.3K views, most under 400. Clix, AsianJeff and Lacy/Jason clips reach
10K to 40K. Boeshi pays but needs 3K views per clip, which almost nobody hits right now.

**Editing (guides, Nov 2026):** start on the action with no greeting; the first frame must make sense
on a phone with no context; cut the slowest line and dead air in the first 3 s; captions for speech,
readable at phone size and on mute.
Measured pacing, captions and loudness: not available yet. YouTube blocks yt-dlp from GitHub
runners (403 / bot check on every video, trend run 29 Nov), so trend.yml cannot download Shorts.

## Our results (29 Nov)

| Post | Length | Title | YT views | IG likes |
|-|-|-|-|-|
| Boeshi plane flip | 48 s | "We did not do a flip, bruh." | 2 | 0 |
| Clix comeback win | 22 s | We pulled that win out of nowhere | 0 | 0 |
| AsianJeff c12 (24 Nov) | 39 s | He was celebrating 3 seconds ago #ad | 7 | 0 |
| AsianJeff c14 (24 Nov) | 32 s | Me and Jason are so alike #ad | 2 | 1 |

Instagram views and reach are not readable yet: the Meta token lacks the
`instagram_manage_insights` permission ("Application does not have permission"). Likes come through.
No clip has enough data to say which did best; all are near zero.

## How our clips differ

- Too long: our queue averages about 38 s (22 to 57 s); winners are 13 to 19 s.
- Titles are quotes with no streamer name and no game, so nobody searching "Boeshi" or "Clix" finds them.
- Near zero YouTube views even after 5 days means Shorts is barely testing our posts. Titles and
  length are the cheap fixes; if views stay near zero after them, suspect a channel-level limit
  (reused content) and check YouTube Studio.

## Changelog

- 2026-11-29: first study. Ranker now writes a streamer-first `title` (used as YouTube title and
  Instagram first line) and aims for 15 to 25 s (PR #24). Added trend.yml (PR #23) to measure top
  Shorts and pull our own stats; YouTube blocks downloads from runners, so it now stops early
  and still saves Instagram stats (PR #25). Our YouTube stats come from Firecrawl instead.
