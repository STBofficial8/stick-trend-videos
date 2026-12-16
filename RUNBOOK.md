# After the Robots Won: runbook for scheduled runs

This repository branch (`robots`) holds everything a fresh session needs to make, post and file the
TikTok series *After the Robots Won*. The story itself (characters, rules, episode guide, answers, scripts)
lives in the owner's private story bible, a Claude Doc whose link is in your task prompt.

**Never write personal details into this repository. It is public.** The doc link, Metricool brand id,
laptop folder path and the owner's name come from your task prompt and stay out of every file you commit.

There are three scheduled tasks. Each prompt says which job it is:

| Job | When | What |
| --- | --- | --- |
| Daily production run | every day, early morning MT | verify yesterday's posts, build the next pair, post on posting days |
| Laptop save run | every evening MT | copy posted videos to the owner's laptop, then remove them from GitHub |
| Weekly report | Mondays | pull last week's TikTok numbers from Metricool, add a row to the doc, send a note |

---

## 1. Setting up the workspace (every run that renders)

```bash
git clone -b robots https://github.com/STBofficial8/stick-trend-videos.git /home/claude/robots
pip install --break-system-packages cairocffi kokoro-onnx soundfile opencv-python-headless numpy
mkdir -p /home/claude/tts && cd /home/claude/tts
curl -sL -o kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -sL -o voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

If `git clone` or `git push` is refused, add the repository to the session with push access
(`add_repo`, owner `STBofficial8`, repo `stick-trend-videos`) and try again. The fonts Anton, Archivo Black
and Comic Relief come with the workspace (`fc-list | grep -i anton`). ffmpeg is installed.

Files:

| File | What it holds |
| --- | --- |
| `cast.py` | Milo, Static, drones, HALO billboards, the night street; palette `PAL`; `PX_PER_M` (Milo is 1.78 m) |
| `sets.py` | the Day 1 alley in perspective, van, dumpster (`lid=` propped open), title card, choice card (`vote_card`) |
| `locations.py` | `Persp` helper for any one-point-perspective set; grocery store, stockroom, Comfort Dome, junkyard, shelf robot |
| `series.py` | the episode engine: voices, pauses, captions, Static's chirps, ambience, camera, rendering, mix |
| `ep01.py` | Day 1, the pattern every episode file follows (cold open in `s0`, scenes list at the bottom) |
| `examples/` | style-frame scripts used to check each new location before animating it |
| `story_log.csv` | one row per video: day, A/B, path, dates, status, Metricool id, TikTok link, continuity |

## 2. The schedule

- Day 1 posted on 2026-12-15. A pair (A then B) posts **every third day** after the last posting date in
  `story_log.csv`: 2026-12-18, 12-21, 12-24, and so on.
- A goes out at **10:30 am America/Denver**, B at **10:35 am**. A always goes first, so the order never gives the
  answer away.
- Metricool's free plan allows **20 posts per calendar month**. Before scheduling, count the brand's posts in
  the month (`getScheduledPosts` for the month returns published ones too). If fewer than two are left, the pair
  moves to the 1st of next month at the same times, and the every-third-day count restarts from that date.
  Note the new date in `story_log.csv` and tell the owner.

## 3. Daily production run

Work through these in order, every day. Do as many as apply.

### 3a. Verify posts that were scheduled
For rows with status `scheduled` whose time has passed: find them with `getScheduledPosts`. If a post is
`PUBLISHED`, put its public TikTok URL in `tiktok_url`, set status `posted`, and in the story bible's
**Posted episodes** table turn that row's Posted cell into the date linked to the TikTok URL. If a post
failed, tell the owner what Metricool said and do not retry blindly.

### 3b. Post, if today is the posting day and the pair is built
1. Check the month's post budget (section 2).
2. For A then B, call `createScheduledPost` with brand id from the prompt and:
   - `providers` `[{"network": "tiktok"}]`, `media` the raw GitHub URL of the file on the `media` branch
     (`https://raw.githubusercontent.com/STBofficial8/stick-trend-videos/media/ready/dayNN-a.mp4`),
     `videoCoverMilliseconds` 500 (the cold open frame with the DAY N · A title is the cover)
   - `tiktokData`: `title` (required, e.g. `Day 2 · A: The dumpster`), `privacyOption` `PUBLIC_TO_EVERYONE`,
     `isAigc` **true** (TikTok's AI-generated label, always on)
   - `text`: the caption from the script. Right path: `Day N · B. <one line>. <next choice as (A) / (B)>?
     Comment your pick, then find your answer on our profile 👇` then the hashtags. Wrong path: just
     `Day N · A. <one line>.` then the hashtags, no question.
   - hashtags, always these 12: `#fyp #foryou #foryoupage #viral #animation #animatedseries #robots
     #aiapocalypse #scifi #apocalypse #chooseyourownadventure #youdecide`
   - `publicationDate` today 10:30 (A) / 10:35 (B), timezone `America/Denver`; `autoPublish` true
3. Upload both MP4s into the story bible (`upload_asset` on the doc's artifact, then a `blob` record) and add
   two rows at the top of the **Posted episodes** table (newest first): Posted = `Posting 10:30 am <date>`
   (or 10:35), Day = `Day N · A` / `Day N · B`, Watch = the video, sized 135 × 240, On your laptop =
   `Saving after posting`.
4. Set both rows' status to `scheduled` in `story_log.csv`, commit, push.
5. Send the owner a short note: both titles and that they post at 10:30 and 10:35.

If the posting day has come and the pair is **not** built, build it now (3c), then schedule both at least 10
minutes ahead, A first, 5 minutes apart.

### 3c. Build the next pair, as soon as it is not built yet
The pair for the next posting date is built the first day it can be (usually the day after the last post),
so a failed build has a day to be fixed.

1. **Read the story bible**, both tabs: the main tab (characters, world rules, look and sound, episode formula,
   choices and endings, Season 1 guide, answers and wrong endings, continuity and content rules) and the
   **Scripts** tab. The bible wins over anything in this runbook about story.
2. **Scripts.** If the Scripts tab already has both scripts for this day, use them as written. If not, write
   them first, in the same shot-by-shot table format, and save them to the Scripts tab before animating:
   - Right path: continues the story per the episode guide. It opens on the cold open, then the answer with a
     passing hint at the clue that gave it away, then goal, danger (Static's antenna crackles first), a Static
     moment, the sting, and the next choice. Plant the next choice's clue in the picture without pointing it out.
   - Wrong path: the wrong ending in the answers table. Haunting and final, over 60 seconds, same look and
     narrator, mentions the clue in passing, ends on black, silence, and a small THE END. No prompt to try again.
   - 70 to 90 seconds for the right path, about 150 to 190 words of narration, short sentences.
3. **Locations.** Reuse what exists. A location the episode needs that isn't in `locations.py` gets drawn
   there in the same style: a `Persp` space at real-world scale (Milo 1.78 m, Static 1.5 m, doors 2.1 m),
   night palette of navy, teal and cold cyan light, Milo's orange the only warm color. Draw a style frame with
   the characters in it (see `examples/`), look at it, and fix scale, overlaps and readability before going on.
4. **Episode files.** Write `epNNa.py` and `epNNb.py` following `ep01.py`:
   - scene 0 is the cold open: the episode's scariest frame with `DAY N · A` (or B) and AFTER THE ROBOTS WON
     laid over it, a hum and a sting, no fade-in
   - lines use only the voices in `series.VOICES`: `narr`, `milo`, `halo`. Static never speaks: use the sound
     kinds `chirp_hello`, `chirp_curious`, `chirp_error`, `chirp_scared`, and screen text
   - every sound is tonal: no noise bursts (the owner hears them as sniffling), no music samples
   - the right path ends with `vote_card(c, t, opt_a, opt_b, day_next)` and the narration
     "... Comment A or B. Then find your answer on our profile."
   - the wrong path ends on black with a small THE END after about 4 seconds of silence
5. **Check, then render once.** Run each file with `stills`, look at the frames at the busiest moments
   (scale, captions readable above TikTok's caption area, nothing covering faces, the clue visible but quiet),
   fix, then render. Check with ffprobe: 1080 × 1920, 30 fps, h264 and aac, right path 70 to 90 s, wrong path
   at least 61 s, mean loudness about -14 to -16 dB.
6. **Store.** Commit the new code (episode files, any location changes) to `robots`. Put the two MP4s on the
   `media` branch under `ready/dayNN-a.mp4` and `ready/dayNN-b.mp4`. Keep `media` small: rebuild it as a
   single orphan commit holding only the files still waiting there, and force-push it.
7. Set both rows to status `built` in `story_log.csv` (add the rows if they are missing, with the right answer
   and the clue planted for the next choice), commit, push.

### 3d. Next season
Season 1 is Days 1 to 10. By the run that builds Day 8, write a Season 2 episode guide and a Season 2 answers
table into the story bible, following every rule in it, so Day 10 can plant Season 2's first clue. Season 2
starts at Day 11 and keeps the day count, format and schedule.

### 3e. If something fails
Post nothing more that day, leave the log as it is, and send the owner a short note saying which step failed
and what the error was. Never post a video that failed its checks.

## 4. Laptop save run (evenings)

1. Clone `robots` (no rendering needed) and fetch the `media` branch.
2. For every row in `story_log.csv` with status `scheduled` or `posted` and `laptop` not `saved`: confirm in
   Metricool that it published, then copy its MP4 from `media/ready/` into the laptop folder named in the task
   prompt as `Day N A (POSTED).mp4` (or `B`): put it in `/mnt/user-data/outputs/` and use
   `device_commit_files`. List the folder to confirm it arrived.
3. Set `laptop` to `saved`, change that row's On your laptop cell in the story bible's Posted episodes table to
   `Story Bible folder: Day N A (POSTED).mp4`, and update its Posted cell to the TikTok link if it is still
   the "Posting" text.
4. Remove the saved files from the `media` branch (rebuild it as a single orphan commit holding only files
   still waiting, force-push). Commit the log on `robots`.
5. If the laptop can't be reached, change nothing; the next evening's run tries again.

## 5. Weekly report (Mondays)

1. From Metricool (`getAnalyticsAvailableMetrics`, then `getAnalyticsDataByMetrics` for TikTok), get for each
   video posted in the last 7 days: views, likes, comments, shares; and the account's new followers for the week.
2. For each posting day in the week, compare A's views with B's: whichever has more is the answer most viewers
   went looking for.
3. Add one row at the top of the **Weekly reports** table at the end of the story bible's main tab (create the
   table under that heading if it isn't there): Week, Videos, Views, Likes, Comments, Shares, New followers,
   Best video, A vs B. Keep it to numbers and one short line of what worked.
4. Send the owner a three-line note with the headline numbers and one suggestion for the story or hooks. The
   suggestion is a suggestion only; never change the approved story without the owner.

## 6. Content rules (always)

- No gore, no deaths on screen. The danger is being seen, caught or taken to a dome.
- No real people, companies, products or logos. HALO, QUIKDROP and every store are fictional.
- Milo is never reckless or cruel, Static never talks out loud, HALO is never angry or rude.
- TikTok's AI-generated content label is on for every video.
