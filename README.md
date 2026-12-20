# push-promo

Show promo kit for Junior and The Push, Push Lite and Junior Guthrie. The weekly promo run uses this repo, so nothing has to come from Junior's Mac.

## What's here

- `kit/`: poster kit. **Current style (approved Nov 20 2026): `bold.py`** — bold Hatch Show letterpress: huge wood-type headline, big torn-print photo, "★ LIVE AT ★" in block letters, venue logo as hero, date/time on a ribbon banner. Band/Junior: cream paper, red headline w/ navy offset shadow, navy ribbon. Push Lite: its own colors — slate-navy base (not black), silver Push/gold LITE logo, gold headline + gold ribbon; dark-ink venue logos auto-switch to their `-white.png` version or get inverted.
  - Render: `cd kit && python3 bold.py specs.json out/` (older styles: `heritage.py`, `render.py`)
  - Optional `at_label` replaces "LIVE AT" (e.g. "LAST WEEKEND AT" on a THANK YOU post).
  - Song reels with a cover card: `cd kit && python3 reel_card.py reels.json out/` (spec: act, song, artist, clip, hook with | line breaks, sub, optional photo/tagline, out). Makes `<out>.mp4` (0.5 s cover card, then a slow push-in, audio delayed 0.5 s), `<out>-cover.jpg` (use as the custom thumbnail) and `<out>-frame.jpg`. Keeps every key element in x 90–950, y 430–1310 even at full push-in and prints ok or what's outside.
  - Multi-show ("THIS WEEKEND") posts: same bold.py, spec with `headline`, `follow` and `shows:[{date,time,end,venue,venue_logo,town}]`.
  - Stories (format story) keep everything inside the safe zone (top 250px / bottom 300px clear).
  - Needs: `pip install --break-system-packages playwright rembg onnxruntime opencv-python-headless scipy pillow numpy`, Chrome at `/usr/bin/google-chrome`
  - Venue logos live in `kit/assets/` as `t-venue-<name>.png`
- `songs/`: short hook clips of Junior's own recordings for reels, plus `reel-songs.json` (rotation list and exclusions).
- `renders/<date>/`: finished posters, stories and reels for each week, with the `specs.json` that made them.

## House video look (every act, every video job)

- `kit/look.py`: the approved film looks as ffmpeg filter chains. **Default is 70s Kodachrome** (chosen Dec 3 2026). Western Dust for show promo, Polaroid / Bleach Bypass for one-offs. `from look import vf` then add `vf()` to the video chain (or `PUSHLOOK=western`).
- `kit/filmify.py in.mp4 out.mp4`: run LAST on every finished band video for the subtle cracks, dust and pops (builds its cached overlay into `kit/assets/film/` on first use, about 25 s).
- Weekly label runs, reel_card.py / reel_kit.py builds, video-use edits and one-off reels all go through these two. A reel without them isn't done.

## Dig, edit, check (every job with raw footage)

1. `python3 kit/dig.py FOLDER --out digs/<date>`: finds jokes, stories, one-liners, quips, talk, motion, crowd, singing, guitar and drums. Makes numbered sheets plus script.txt (what was said). Add `--deep` to read every word. Leaves out swearing it hears, and Junction Tavern.
   Then read script.txt like a story editor, write choices.json, and run it again with `--choose choices.json`. This read finds lines the scores miss, so never skip it.
2. Talk and comedy: `python3 kit/studio.py plan.json out.mp4` for captions (6 styles), camera moves, transitions, sound effects, look and film. Song cuts: `python3 kit/cut.py`, which cuts on the beat and never slows a clip to fill time.
Show footage with a board recording: run this first, before dig.py. `python3 kit/sync.py board.wav clips/*.mp4 --out synced/ --render` lines every phone and Fan Drop clip up with the X32 board recording by sound and gives each one the board mix with a little phone crowd under it (`--crowd 0.25`), at -14 LUFS, picture untouched. sync.json marks each clip ok or LOOK (weak match, or a repeated part that fits two spots); never use a LOOK clip's board audio without checking it. Handles a full 3-hour board file in under a minute. Needs ffmpeg, numpy, scipy. Show-night steps (X32 USB recording, Blackmagic Camera settings): Claude Doc "Show-night video card".
Animated logo, title and end cards: `kit/hyperframes/` (free HyperFrames CLI, HTML rendered to MP4). Run its `check` before every render; it catches TikTok/Reels/Shorts button zones, a blank first frame and stuttery motion. See kit/hyperframes/README.md.
3. `python3 kit/smooth_check.py out.mp4` (`--song` for song cuts), then check_reel.py.

Type captions from the real words, never straight from speech recognition. All six caption styles are approved options (Junior, Dec 16 2026): rig (Anton, the default), poster70, hatch, marker, roadcase, marquee.
Fonts: SIL OFL or Apache (kit/fonts/licenses). Sounds: CC0, from SFX Kit by Wyzowl. Needs pip: ai-edge-litert faster-whisper librosa opencv-python-headless pillow numpy.

## Check every Reel before it goes to Junior

`python3 kit/check_reel.py final.mp4 --cover cover.jpg --caption caption.txt --best rig`

Measures size, frame rate, loudness, sound to the end, still cover, text position and caption wording, then makes a crop sheet and a side-by-side with the best post of its kind (`learnings/winners.json`). FAIL = fix it. LOOK = check by eye. Needs ffmpeg, tesseract, Pillow and numpy.

## Photo Saver: add every approved video and photo (Junior, Dec 17 2026)

`fans.juniorandthepush.com/save` is where Junior saves finished videos and photos straight to his iPhone Photos. **The moment he approves or you schedule a piece, add it. Never wait for him to ask.**

```
python3 kit/saver.py add --title "Tequila Cowboy poster" --at "2026-12-21 11:00" --file renders/<date>/poster.jpg
python3 kit/saver.py add --title "The Mic Run" --at "2026-12-17 18:00" --file renders/<date>/reel.mp4 --cover renders/<date>/reel-cover.jpg
python3 kit/saver.py check
```

- Commit the media and `renders/saver/`, then push to main. The page shows it within about 5 minutes; no site deploy.
- Times are Eastern. No date yet? Leave `--at` off. Post moved? Run add again with the new time; the title and cover stay. Cancelled? `remove --file ...`.
- Finished, approved pieces only: no drafts, nothing he turned down, no Junction Tavern footage, and nothing from personal accounts. All three acts count.

## Posting from the cloud

Files committed here are public at:

`https://raw.githubusercontent.com/juniorgu3/push-promo/main/renders/<date>/<file>`

vidIQ takes these links directly:
- images: `vidiq_upload_image` with `image` set to the raw URL
- reels: `vidiq_video_upload` with `url` set to the raw URL

So the weekly run can render, commit, upload and schedule without anyone at the Mac.

## Stories

vidIQ can't post stories. Those go through Meta Business Suite in Chrome on Junior's Mac (the Mac must be on with Chrome open). Each story uses the matching `*-story.jpg` from `renders/<date>/`, with a swipe-up link to the act's site.
