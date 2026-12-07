# REVIEW: "Seconds Ka Safar" (YouTube Short, 1080x1920, 30 fps, 31.2 s)

## What I decided, and the storylines I didn't build

- **The brief was open.** The request was "an extremely good example Short" with no topic, so I picked a fact that is visual, true and easy to repeat. A million seconds is about 11.5 days. A billion is about 31.7 years. A trillion is about 31,700 years. The idea the viewer takes away: **"3 zero ka farak = 31 saal"**.
- **Language.** The copy is Hinglish in Latin script, written for an Indian Shorts audience. Every line is a composition variable, so an English or Hindi version only needs new text.
- **One object per scale.** Each scale has its own object and its own colour:
  - A tear-off calendar for days (yellow).
  - A rolling counter with tally marks for years (tomato).
  - A ruler dive past the Taj Mahal, the Pyramids and the start of farming, ending in the Ice Age with a cave-painting mammoth (glacier ice turning to deep glacier).
  - A split-flap board for the recap.
- **Cuts move with the action.** None is a fade. The zoom goes through the hole of a "0". The iris opens out of the "11". The whip moves up into the ice. The plate grows into the board.
- **Registry blocks, adapted.** `number-wheel` (the counter does one 0-9 lap before landing) and `split-flap-board` (driven by time, seeded, cells start blank). The S4 dive is my own analytic driver: one function of time sets the position, the year counter and the speed look.
- **Not built:**
  - **B "Ek Second, Ek Rupaya":** the same numbers as money, ₹1 a second, ending on "a trillion rupees is how many years of salary". It is more relatable, but rupee figures date fast and invite arguments.
  - **C "Ginti Shuru":** one continuous counting camera with no scene breaks. It is more hypnotic, but the three scales don't feel different, and that difference is the whole point.

## What I measured, and what I only looked at

- **Measured:**
  - `check --json` passes with 0 errors.
  - The draft render is 31.2 s, 1080x1920, h264 + aac.
  - `audio --json`: -17.9 LUFS integrated, -1.0 dBTP true peak, 0 clipped samples.
  - Every SFX onset lands on its picture event: 0.38, 4.71+, 10.73+, 12.23, 18.16, 26.08+ and 28.64 s.
- **Looked at:** `snapshot --review` sheets: the beats, all four seams, and a phone-width readability sheet. The S4→S5 seam matches: the plate becomes the board. I also checked spot frames at every QA time in SPEC.md.
- **Checked by nobody:**
  - **The sound has been measured but not heard.** Nobody has listened to the mix on a phone speaker.
  - The motion has only been seen as stills and contact sheets, not watched at speed by a person.
  - The Hinglish copy has not been read by a native speaker.

## The weakest shot

**The S4 transits (about 20.9-21.6 s and 22.3-23.2 s).** At speed, the ruler's year labels fade out on purpose, so the plate's counter is the only thing showing how far back you are. The last rush, from 12,000 to 31,700, has no landmark at all. With more time I would put stops in that stretch, for example the cave paintings at ~20,000 years, so something keeps arriving all the way down.

Second-weakest: **the long gaps in the sound** (0.5-3.5, 6.8-9.7, 12.8-15.7 and 28.8-31.2 s). These gaps are what the missing music bed would fill (see below).

## Warnings I kept on purpose

- **`line_unread` on the rolling digits (S3) and the flapping cells (S5).** The motion is the medium. Each one settles into readable text that holds for more than 1.5 s.
- **S4 stop labels outside the title-safe box while the world scrolls.** They are moving at speed. Every label is inside the safe box whenever it stops.
- **Contrast 1.05:1 on "KHETI SHURU".** This is measured while the label sits hidden under the plate, so it is a false positive. When it shows, it is ink on ice.
- **`timeline_track_too_dense` x2.** These are the 10 page-tear ticks and the S4 world layers. They are already split across lanes, and splitting further would only clutter the Studio.

## Music: missing

- **There is no music bed.** I didn't synthesize one, because the skill bans synthesized music. This session also had no way to fetch a licensed or generated track: there was no HeyGen sign-in, and the network blocks Hugging Face and Openverse.
- **Ways to add one:**
  1. Run `npx hyperframes auth login` (HeyGen) and ask for a music bed. `/media-use` will pick one and duck it under the SFX.
  2. Drop your own licensed track into `assets/music/` and add an `<audio id="music">` clip on track 20, at volume 0.25-0.35, fading out over 0.5 s at 30.7 s.
  3. Allow `huggingface.co` in the environment so MusicGen can run locally.
- **Loudness.** With music the mix should reach the -16 to -14 LUFS target for social platforms. It sits at -17.9 LUFS now.

## Changes since the draft render

- S4 opening: the Taj Mahal stop now fades in with the ruler and AAJ at 0.22 s. Before, it popped on at the cut.
- SPEC.md timings now match the final cut: S4 is 10 s and the video is 31.2 s.
