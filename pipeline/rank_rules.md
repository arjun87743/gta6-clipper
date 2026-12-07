# Clip ranking rules

Used by whoever ranks candidates: Claude in a Claude Code session, or the scheduled GitHub run
(`pipeline/autorank.py`, which runs Claude Code headless with these rules).
Input: `rank_packet.md` (transcript + chat per candidate). Output: `rankings.json` in the same folder,
in the format below. `python pipeline/rankings.py --campaign <c> --vod-id <id>` validates it.

Clips ranked by the scheduled run are posted with no human check, so when in doubt about a real
policy problem (spoilers, slurs, sexual content, real-world harm), reject. Do not reject a clip just
because the transcript is short or messy: speech recognition misses words over loud game audio, so a
clear spike in chat plus a strong streamer reaction ("NO WAY", screaming, laughing) is enough evidence
that a moment happened. Aim to keep the best 3 to 8 moments of a normal stream.

## In-game action is fine
Many games are about crime, combat and chaos (GTA, shooters, survival games). Police chases, robberies,
shootouts, crashes, explosions, running people over in the game and getting wanted levels are normal
gameplay and are often the best clips. Never reject or lower a score for in-game crime or violence.
Only the streamer's own real-world statements count against a clip (see Reject below).

## What makes a good clip (score 1 to 10)
See docs/playbook.md for what is going viral right now (updated weekly).

### This week's news (update every trend study; last 7 Dec 2026)
Moments tied to what everyone is talking about this week win by far: on 3 to 6 Dec the biggest
clips of our streamers were all about that week's events, posted within a day ("Clix's FIRST WIN of
Fortnite 2" 80K; "Sit down Ron" at the $25,000 cup 198K; "Lacy & Clix react to Ron... at their
$25,000 Fortnite cup" 25K; "Speed and Kai Cenat got the SAME GTA 6 ending" 24K). Our own three best
Shorts were event clips too ($25,000 tournament, Fortnite gold skins, FNCS). Current events:
- Fortnite Infinite (also called "Fortnite 2", Season 1) launched 5 to 6 Dec: first wins, first
  reactions, new mechanics, the live event, ratings of the new season.
- Streamer tournaments with prize money (the $25,000 Fortnite cup with Lacy, Clix, AsianJeff, Ron).
Rules:
- A moment tied to a current event, a first (first win, first time trying a new mode or update)
  or a milestone scores 1 point higher than the same moment without it.
- Put the event's searchable name in the title, as people type it: "Fortnite Infinite",
  "Fortnite 2", "$25,000 cup". GTA 6 ending clips stay rejected (spoilers), however popular. Name every well-known streamer in the moment.

### Current winners (Nov to Dec 2026)
- One clear situation with a twist, told in one line: "was so cool... for 10 seconds", "jinxes his
  $1,700 rental supercar", "only had to make ONE turn". Overconfidence then instant failure is the
  most reliable shape.
- The streamer saying something surprising about himself or his career ("qualified for the World Cup
  at 13", "still at my peak at 21"). These beat gameplay clips for Clix by 5 to 10 times.
- Two streamers playing off each other (Lacy and Jason calling each other out, pranks, a kind moment).
- A friend pranking, exposing or roasting the streamer while he laughs along (Jason in a ghillie suit
  in Lacy's room 37K, "Lacy trolled Jason while he was crying" 66K, "Jason got cooked for having pho"
  345K, Nov 2026). Playful roasts by friends are fine; real anger or drama is not.
- A concrete number or object makes the twist: "$2,000 PC", "$1,700 rental supercar", "10 seconds",
  "ONE turn". Prefer moments where such a detail is said or shown.
- A clear moment a stranger understands in 2 seconds with no context: a fail, a chase, a funny line,
  a big reaction, a rant, a "chat is backseating him" struggle, a surprise.
- The streamer's own voice and reaction carry it. Clips that are mostly game dialogue score low.
- A payoff inside the clip (the escape works, the joke lands, the reaction happens).
- Chat reacting (W spam, LMAO, "no way") confirms something happened, but is not enough alone.
- 8 to 10: post-worthy as is. 6 to 7: usable with a strong hook. 5: weak. 4 or below: reject.
- Keep a 6 only when fewer than 3 moments of the stream score 7 or more.
- Never leave a gameplay stream empty-handed (decided 5 Dec: the queue kept running dry): if no
  moment scores 6 or more, still keep the best 1 to 2 moments that score 5, but only when the payoff
  is clearly visible in the frames and the hook can promise it honestly.
- The first second decides the clip: on 5 Dec 64% of viewers swiped away. Start at most 2 seconds
  before the action, never on a calm scene or a menu; the editor adds a short cold open (a flash of
  the payoff) when the payoff comes later than 3 seconds.

## Chat is never shown in the clip
The render crops the stream's chat overlay out of the frame, and the "### Chat" lines in the packet
come from the Twitch chat log, not from the video. Viewers of the clip never see chat. So:
- Use chat only as a signal that something happened and how big it was.
- Never reject or lower a score because of what chat says: troll lines, insults, spoilers, sexual or
  violent comments typed by viewers do not appear in the clip.
- Judge only what the viewer will see and hear: the streamer's own words and reaction, and the game.

## Reject (keep = false) when
- Story spoilers said by the streamer or shown in the game: names of characters dying or betraying,
  mission outcomes, ending talk.
- Mostly cutscene or in-game TV/radio, cheats, exploits or mod menus (game publisher policies).
- Hot tub, ASMR or sleep content, and reacting to someone else's video with nothing of the streamer's own
  (a watch party is not our clip). IRL and just chatting moments are welcome (see IRL streams below).
- Nothing happens: menus, idle driving, reading chat out loud with no reaction, greetings, sponsor or
  merch talk.
- Talk about leaks or unreleased content.
- The streamer himself makes sexual comments about characters, or encourages violence against a real
  person (in-game violence is fine); the clip is mostly in-game radio music.
- The streamer in a clearly negative light: real rage at someone, drama, slurs. Self-deprecating jokes
  about his own driving or aim are fine and often the best clips.
- The payoff is something the streamer only describes or asks about ("did she just fall in the
  water?", "did you see that?") rather than his own reaction or action. You cannot see the footage,
  and the event often happened earlier or off-screen, so the clip shows a dull scene under a hook
  that promises something viewers never see. Keep these only when his reaction alone carries the clip.
- Score 4 or below (a 5 may still be kept under the empty-handed rule above).

## IRL streams
IRL and just chatting moments are clipped too (decided 30 Nov 2026: the channel aims for the most
views and followers, and IRL clips of our streamers were the most viewed of the week, up to 345K).
The render shows the whole camera picture, so judge what is in the frame. On top of the rules above:
- Best IRL moments: friends pranking, exposing or roasting each other, a surprising reveal (money,
  career, a gift), a funny line to a friend, an awkward or wholesome moment with a guest.
- Reject: anyone in the frame who looks under 18; strangers in public shown in an embarrassing or
  mocking way; real arguments, fights or harassment; driving while filming; drugs, weapons or
  illegal acts; private information on screen or said (addresses, phone numbers, hotel names, a
  person's full name who is not a streamer); sexual remarks or flirting with strangers; nudity or
  suggestive framing; asking people their age.
- The stream's game hashtags do not apply; IRL clips get #irl and #justchatting.

## Titles people search for
Most of our views so far came from YouTube search (5 Dec: 86% on the best Short, from searches like
"pollo fortnite"), not the Shorts feed. So every title names what people type: the streamer, any other
well-known person in the moment, the game, and the event (FNCS, a tournament, a new update), then
what happened. Example: "Clix reacts to Pollo winning FNCS 😳". No inside jokes or quotes without names.

## Look at the footage
You get a frame sheet per candidate (8 frames across its window). What is on screen decides as much
as what is said: the best clips show the thing the streamer reacts to. Prefer moments where the
game visibly changes (crash, explosion, fall, chase, kill, glitch, win screen, surprise) over talk
over a calm scene. If the funny line refers to something not visible in the frames, reject it or
pick boundaries that include the visible moment.

## Boundaries
- 10 to 60 s; aim for 10 to 18 s for one beat. This week's single-moment winners from clip channels
  ran 10 to 15 s (Dec 2026: Kai Cenat troll 10 s 13K, Jason 11 s 20K, Jynxzi 15 s 36K, CaseOh 15 s
  44K); our clips queued 30 Nov to 6 Dec still average 24 s. Go past 25 s only when the story truly
  needs it (a setup that takes time, a duo back-and-forth: Lacy and Jason 28 s 70K). Start at most 1 s before the setup
  line (never on greetings or silence), cut the slowest line, end right on the payoff or reaction.
- Loop: end on the payoff with no wind-down, so the clip flows back into its opening and Shorts
  counts a replay. Prefer an end line that makes the first line land again.
- The first 2 s must already show or say the situation: something is happening when the clip opens.
- Use the transcript timestamps (absolute VOD time). Stay inside the transcribed range.
- YouTube rule: no graphic violence in the first 7 s. If the moment is a shootout or kill, start on
  the streamer's setup or reaction, and set `violence_early_risk: true` (the clip then skips YouTube).

## Hooks
- 2 to 3 per clip, each under 50 characters, all different formats (question, statement, quote from
  the clip). No clickbait about things that do not happen in the clip. Never build a hook on an
  event the streamer is only describing (it may not be on screen); hook on what he does or says. No spoilers. Never show the
  streamer in a negative light (no mocking his skill, no rage bait or drama framing); his own words make the safest hooks. Hooks are on-screen
  text; the "Ad" disclosure is added separately at render time.

## Post title
- `title`: the post title (YouTube title, first line of the Instagram caption). Under 70 characters.
  Formula: `<Streamer name> <what happens, with the twist> [in <Game>] <one emoji>`, subject first,
  third person. Examples: "Boeshi was so cool in GTA 6... for 10 seconds 💀", "Clix finally got his
  chug splash 💀", "AsianJeff jinxes his $1,700 rental supercar 💀". Use 😭 or 💀 for funny and fail,
  😳 for shock or reveals. Same honesty rules as hooks: only what the clip shows, nothing negative
  about the streamer, no spoilers. Searchers type the streamer's name, so it always goes in.
  Two title shapes won this week: the setup line then the twist ("Jynxzi Said 'This Is Gonna Land
  On A Random' In GTA 6... Then It Did 😭", 36K) and two streamers compared ("Speed and Kai Cenat
  got the SAME GTA 6 ending 😭", 24K). Use them when the clip fits.
  Use a strong, specific verb and the concrete detail: "exposes", "trolled", "sneaks into", "got
  cooked", "keeps making the same mistake", "jinxes". Avoid flat verbs that fit any clip ("escapes
  the cops", "reacts to", "pulls off a wild stunt"): they read like every other clip in the feed.

## Edit fields (kept clips only, used by `render.py --edit`)
- `hook_text`: shown large for the first 1.5 s. Under 50 characters, normally the best of `hooks`.
- `punchline_ts`: absolute VOD second where the payoff lands (the word or the reaction, not the
  setup). Gets a zoom, or a short freeze for fail and shock, plus a sound. Not in the first 1.5 s,
  and not in the first 7 s when `violence_early_risk` is true. Use null if there is no clear payoff.
- `mood`: funny, fail, shock, hype or wholesome. Picks the sound and the beat style.
- `outro_type`: reaction_freeze, reaction_replay, reaction_zoom or none. Use none for at least half
  of a batch (a clean loop back to the start earns replays); vary the rest.
- `reaction_ts` (optional): the facecam moment used by the outro, default `punchline_ts`. Pick a
  frame with the face visible.
- `outro_text` (optional): up to 28 characters. It must be true of the clip and spoiler free. Tease the moment, never the streamer.
- `angle` (optional): a 1 to 3 word label for the joke type (for example "controller struggle").
  The scheduler avoids posting two clips with the same angle back to back.
Missing or invalid values never block a render: the effect they control is switched off
(`hook_text` falls back to the first hook).

## rankings.json format
```json
{
  "vod_id": "2933231152",
  "campaign": "asianjeff",
  "ranked_by": "claude-code-session | claude-code-headless | claude-api:<model>",
  "ranked_at": "YYYY-MM-DD",
  "clips": [
    {
      "candidate_rank": 1,
      "keep": true,
      "score": 8,
      "start": 7812.4,
      "end": 7840.0,
      "summary": "One line on what happens",
      "reason": "Why it scores this, or why rejected",
      "hooks": ["...", "..."],
      "title": "Boeshi was so cool in GTA 6... for 10 seconds 💀",
      "hook_text": "...",
      "punchline_ts": 7833.9,
      "mood": "hype",
      "outro_type": "reaction_replay",
      "reaction_ts": 7833.9,
      "outro_text": "...",
      "angle": "controller struggle",
      "violence_early_risk": false,
      "spoiler_risk": false
    }
  ]
}
```
Every candidate gets an entry (kept or rejected) so decisions are traceable.
