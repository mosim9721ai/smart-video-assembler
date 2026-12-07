# Smart Video Assembler: YouTube Short cheat sheet

A 51 second vertical Short (1080x1920, 30 fps) on how this repository's server turns audio, subtitles
and pictures into an MP4. Every claim comes from this repository's code.

| On screen / said | Where it comes from |
|---|---|
| Three uploads: audio, SRT, ZIP of numbered images | `app.py` `/api/render`: `audio`, `srt`, `images` form files, all three required |
| Subtitle 1 gets image 1, subtitle 2 gets image 2 | `app.py`: `src = imgs[min(i, len(imgs) - 1)]` for cue `i` |
| Images ordered by number (1, 2, 3 …) | `natural_num()` sorts the ZIP by the leading number of each file name |
| Each image stays exactly as long as its subtitle | `dur = max(0.05, cue["end"] - cue["start"])`, written as `duration` in the concat list |
| Worked example: `00:00:01,200 --> 00:00:03,600` | 3.6 − 1.2 = 2.4 s on screen (example cue, not from a real file) |
| Too many images: the extras are skipped | `extract_images(zip_path, imgdir, len(cues))`: only the first `len(cues)` are extracted |
| Too few: the last one is held | `min(i, len(imgs) - 1)` reuses the last image for the remaining cues |
| FFmpeg on the server; the phone only uploads and downloads | README "Server Version": no FFmpeg/WebAssembly in the browser; `/api/download/<job_id>` serves the MP4 |
| Output formats (not narrated) | `OUTPUT_SIZE`: 9:16 = 540x960, 16:9 = 960x540, 1:1 = 720x720; FPS 24, 30 or 60 |

## Files

- `narration.py`: the script (voice `af_heart`, Kokoro), sections and the vertical size.
- `remotion/src/Video.tsx`: the scenes, timed to the narration; word-by-word captions are burned in.
- `SmartVideoAssembler_Short.mp4` and `.srt`: the render (not committed).

## How it was made

The explainer-video skill (Remotion, dark theme). Whisper's model could not be downloaded here
(Hugging Face is blocked by this environment's network policy), so the word timings were measured
another way: Kokoro spoke each sentence on its own, so sentence starts and ends are exact, and words
inside a sentence were placed by their spoken length and snapped to the pauses in the audio.
