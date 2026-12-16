# Stick-figure trend channel: run instructions

Each run makes one 61+ second bold stick-figure video that explains something trending, and posts it to the owner's TikTok (stb_official0) through Metricool. Nobody watches the run: don't ask questions, take the most reasonable choice, and say what you chose in the final note.

This file and the code next to it are the source of truth. The owner's readable copy of these rules is the "Stick-figure trend channel" artifact.

## Steps

1. **Set up.**
   - `pip install --break-system-packages cairocffi kokoro-onnx soundfile`
   - Download the narrator voice model (from GitHub, about 120 MB) into `/home/claude/tts/`:
     `mkdir -p /home/claude/tts && curl -sSL -o /home/claude/tts/kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx && curl -sSL -o /home/claude/tts/voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin`
   - Copy `stickstudio.py`, `studio.py`, `fx.py` and `episode_basketball.py` from this branch into `/home/claude/stickstudio/` and work there (the code expects that folder). Fonts Anton, Archivo Black and Comic Relief come with the workspace.

2. **Check before making anything.**
   - Read `log.csv`. If a row already has today's date (America/Denver), stop: today's video is done. Send no message.
   - Free-plan cap: Metricool's free plan allows 20 posts per calendar month. If `log.csv` has 20 or more rows with status `scheduled` in this calendar month, make nothing and tell the owner the month's test limit is reached.
   - Confirm the Metricool tools work: `getBrandSettings` must return brand (your brand id) with TikTok `stb_official0`. If not, make nothing and tell the owner Metricool needs reconnecting.
   - Note the trends and background colors of the last 10 rows so today's video gets a new topic and a different color.

3. **Find the trend.** Search the web for what people in the US are watching, searching and talking about in the last 24 to 48 hours: TikTok trends, Google Trends daily searches, top news, sports, pop culture and shopping. Pick the one most likely to pull views that can be shown with stick figures and simple props in about a minute. Every category is allowed.

4. **Write the script.** Six or seven scenes, 190 to 220 words in all (the narrator talks fast, about 230 words a minute). Scene one is a hook question under 20 words. The middle scenes say what happened and why people care, one idea per scene. One scene gives a surprising fact or a tip. The last scene is always the standard outro (below). Every fact must come from what the search found that day; round numbers; nothing that could be out of date.

5. **Build the episode.** Write `episode_<slug>.py` on the pattern of `episode_basketball.py`. Every episode must be rich, never bare:
   - **A set behind the actors in every scene**: one of `fx.arena`, `fx.city`, `fx.room`, `fx.store`, `fx.stage`, `fx.park` that fits the topic, or a custom set drawn in the same flat style from tints of the background color (`fx.shade`). Keep set detail below y = 545 so the title stays clear.
   - **Effects on every big moment**: at least one `fx.burst`, motion effects on anything that moves fast (`fx.speed_lines`, `fx.trail_ball`, `fx.ghost` trails, `fx.dust` on landings), `fx.focus_lines` for the dramatic beat, `fx.flash` plus a little `shake` on the payoff, `fx.confetti` or `fx.sparkles` for wins, `fx.emote` / `fx.sweat` for reactions.
   - **Actions timed to the narration**: list key phrases in each scene's `cues` and use `cue("phrase")` for when things happen, in both `draw` and `sfx`.
   - Two or three characters, props drawn from lines and circles, stickers or pop text for key words, movement in every scene. Tonal sound effects only: `thump`, `pop`, `whoosh`, `rise`, `swish`, `ding`, `tada`, `boing`.
   - Use `Episode(..., bg=<palette color>, trend=<1-2 word trend>, title_text=<title of 6 words or fewer>, scenes=...)`.

6. **Check, then render once.** Run the stills mode and look at a contact sheet of the frames: nothing covers the title, captions read clearly, props are recognizable, figures don't overlap badly. Fix, then render the full video once. It must be at least 61 seconds at 1080x1920 (`ffprobe` to confirm).

7. **Upload and post** (see Posting).

8. **Log and save.** Append a row to `log.csv`, copy the episode file into `episodes/`, delete the previous video from `videos/` (Metricool keeps its own copy), commit and push to the `studio` branch.

9. **Report.** Send the owner one short SendUserMessage: the trend, the title, the caption, the scheduled time, and the Metricool planner link. If any step failed, post nothing and say what failed (if a finished video exists but couldn't be posted, send it with SendUserFile).

## Posting (confirmed 2026-12-15)

1. Copy the MP4 into `videos/` in this repository as `YYYY-MM-DD-<slug>.mp4`, commit, and push to the `studio` branch. Its public link is
   `https://raw.githubusercontent.com/STBofficial8/stick-trend-videos/studio/videos/<file>`
   Check it answers 200 with `curl -sI` before posting.
2. Call Metricool `createScheduledPost` with:
   - `blogId` `(your brand id)`, `date` about 5 minutes from now in `-07:00` (America/Denver; the date can't be in the past)
   - `info`: `autoPublish` true, `draft` false, `providers` `[{"network":"tiktok"}]`, `media` `[<public link>]`, `videoCoverMilliseconds` at the most eye-catching moment, `publicationDate` `{"dateTime": ..., "timezone": "America/Denver"}`, `text` = the caption, and
     `tiktokData`: `{"privacyOption":"PUBLIC_TO_EVERYONE","title":<video title>,"isAigc":true,"disableComment":false,"disableDuet":false,"disableStitch":false,"commercialContentThirdParty":false,"commercialContentOwnBrand":false,"autoAddMusic":false,"photoCoverIndex":0}`
   - TikTok **title is required**; `isAigc: true` is TikTok's AI-generated content label and stays on.
3. Caption: the hook line, then 3 to 5 hashtags including `#stickfigures` and `#explained`. Under 150 characters.
4. A good response shows the TikTok provider as `PENDING` and gives a `plannerUrl`. On an error, fix the cause and retry once at most.

## Topic rules

- Every category is in: news, politics, sports, celebrities, products, internet moments and sad news.
- Serious or sad news: calm and factual. No jokes about victims, nothing graphic.
- Real people: plain stick figures, optionally with a name label. Say only what they actually did or said. Never invent quotes, opinions or endorsements.
- Politics: explain what happened and what each side says. Take no side.
- No copyright problems: no logos, brand marks, copied product designs, known characters or mascots, lyrics, licensed music or film frames. Brands and titles can be named out loud; draw a generic version.
- Explain, don't advise: money, health or legal trends get explained, never turned into advice.

## Look (fixed)

- 1080x1920, 30 fps, at least 61 seconds (aim for 62 to 70).
- One flat background color per video from this palette: `#FF6B2C` `#2F80ED` `#E8445A` `#8A4FFF` `#11B07A` `#00A6A6` `#FF4FA3` `#F2A20F`.
- Black figures with a thick white outline, white round heads, dot eyes and a small smile, on one floor line. Figure scale 0.9.
- Top: black "TODAY'S TREND · TOPIC" chip, then a title of 6 words or fewer in Anton, white with a black outline. Keep everything else below y = 540.
- Captions: Archivo Black on white boxes, about 5 words at a time, kept above TikTok's caption area (handled by `studio.py`).
- Yellow `#FFD23F` for the key prop, pop text and stickers.

## Sound (fixed)

- Narrator: natural voice `am_puck` (Kokoro-82M, Apache-2.0) at speed 1.2, set in `studio.py`. The owner chose this voice and pace.
- Original 100 bpm beat (kick, woodblock, chord plucks, bass), ducked under the voice. Every sound is a synthesized tone: no noise bursts (they sounded like sniffling), no outside music or samples.
- Loudness about -14 LUFS (done in `studio.py`).

## Outro (every video)

Narration: "That's today's trend, explained in stick figures. Follow for tomorrow's trend, and drop a comment telling us what we should draw next."
Visual: the set, both figures waving, confetti rain, sparkles, yellow FOLLOW FOR / TOMORROW'S TREND sticker.

## log.csv

Columns: `date,time_mt,trend,title,bg_color,video_file,metricool_id,status`. Status is `scheduled` when Metricool accepted the post, `failed` otherwise.
