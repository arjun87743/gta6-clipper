# gta6-clipper (ClipMob GG: YouTube and Instagram @clipmobgg)

Any game: the repo name is historical. Game hashtags come from the stream title (`games:` in channel.yaml).

Finds the best moments in streamers' VODs, edits them into vertical clips, and posts them to the
ClipMob GG YouTube Shorts and Instagram Reels accounts on a schedule. Most clips just grow the
channel; clips of a streamer with an active paid campaign carry that campaign's captions and Ad label
and are submitted for payment. Runs on GitHub Actions with no human in the loop.

```
every 2 h   process.yml   next streamer in turn with a new VOD -> download (160p + chat)
                          -> new streamer? find facecam + chat overlay (layout_auto.py, Claude headless)
                          -> detect peaks (chat + audio, cutscenes out) -> transcribe (faster-whisper)
                          -> rank (Claude Code headless, rank_rules.md) -> render 1080x1920 clips
                          -> queue (state branch) + artifact
hourly      post.yml      inside posting hours: best queued clip per platform (campaign clips capped,
                          streamers and angles alternate) -> YouTube / Instagram API
                          -> GitHub issue "Submit now" for campaign posts only
```

Settings, merged in this order for each clip:
- `channel.yaml`: the channel (posting cadence, default captions, edit flags)
- `sources/<streamer>.yaml`: one per streamer (copy `sources/_template.yaml`)
- `campaigns/<campaign>.yaml`: a paid campaign, used only while `active: true`, linked by `source:`

Setup: see [SETUP.md](SETUP.md).
Ranking rules (what gets kept or rejected): `pipeline/rank_rules.md`.

The repo is public, so it holds code only. Videos travel as workflow artifacts, run state lives
on the `state` branch, and every token is either a GitHub secret or encrypted (`pipeline/vault.py`).

Run locally (Mac uses mlx-whisper automatically, Linux uses faster-whisper):
```
python pipeline/cloud.py process --source asianjeff --vod-id <id>
python pipeline/cloud.py status
```
