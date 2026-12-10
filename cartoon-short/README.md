# The Great Stink — a coded cartoon story Short

A ~70 s vertical (1080x1920, 30 fps) narrated cartoon Short about London's
"Great Stink" of 1858, made entirely in code. It uses the same format as the
tutorial videos: flat 2D ink-outlined characters in a painted 3D world, depth
of field, a gliding camera, word-by-word captions, music and sound effects, and
a hook, then escalation, then "You see…", then a twist.

## Pipeline

| Step | What | File |
|---|---|---|
| 1 | Script (hook, escalation, "You see", twist) | `script.md`, `tools/vo_lines.py` |
| 2 | Voice-over: Kokoro TTS (`am_michael`, speed 1.3), then word timestamps from sherpa-onnx zipformer ASR aligned to the script | `tools/make_vo.py` → `assets/vo.wav`, `assets/timing.json` |
| 3 | 3D world: three.js scenes (river, Parliament, Commons chamber, streets, sewer tunnel, cross-section) built from procedural canvas textures | `src/envs.js`, `src/props.js`, `src/textures.js` |
| 4 | Characters: painted every frame on a 2D canvas (expressions, IK arms, props, walk cycles) and shown as camera-facing cards that cast shadows | `src/chars.js`, `src/cast.js` |
| 5 | Shots: 20 shots, each a deterministic function of time, timed to the narration | `src/shots.js` |
| 6 | Post: ink outlines (depth/normal edges), bokeh DOF, colour grade | `src/post.js` |
| 7 | Captions: 1–2 words at a time with pop-in and highlight words | `src/captions.js` |
| 8 | Render: headless Chromium (SwiftShader WebGL) → JPEG frames → ffmpeg x264 | `tools/render.mjs` |
| 9 | Music and SFX: Karplus-Strong pizzicato score and procedural SFX, ducked under the voice | `tools/audio.py` |

## Run

Requirements: Node 22, Playwright with Chromium, ffmpeg, and Python 3 with
`numpy scipy soundfile kokoro-onnx sherpa-onnx`.

```bash
npm install

# 1) voice-over + timings (models: kokoro-v1.0.onnx, voices-v1.0.bin and
#    sherpa-onnx-zipformer-en-2023-06-26/ in <models>, from the kokoro-onnx and sherpa-onnx GitHub releases)
python3 -I tools/make_vo.py <models> assets am_michael tools 1.3

# 2) check stills of individual shots (shot:localTime)
node tools/still.mjs out/stills --w 540 --h 960 --shot hook:2.5 --shot plans:2.5

# 3) render the video (about 25–35 min at full size on CPU)
node tools/render.mjs output/video.mp4 --w 1080 --h 1920 --crf 16

# 4) music + SFX + voice mix
python3 -I tools/audio.py assets/timing.json assets/vo.wav output/mix.wav

# 5) mux
ffmpeg -i output/video.mp4 -i output/mix.wav -c:v copy -c:a aac -b:a 192k -shortest output/the_great_stink.mp4
```

## More films: `stories/<name>/`

Later films live in their own folder and are picked with `--story <name>`
(`?story=<name>` in the page). Each story has its own `shots.js`, worlds
(`envs.js`, `props.js`, `tex.js`), cast and cards, voice lines, timings and an
`audio.py`. The engine (`src/`) is shared, and `src/kit.js` holds the camera,
easing and shot helpers.

### The Rat Tail Bounty (`stories/rat-bounty`)

Hanoi, 1902: the French pay one cent per rat tail, and people start farming
rats (the "Cobra Effect"). It has 29 shots in seven worlds. The score is
written as MIDI and played by FluidSynth with the FluidR3 General MIDI
soundfont (koto, pizzicato strings, clarinet, tuba, shanai...). The sound
effects are synthesized and placed on the frames where things happen.

Extra requirements: `fluidsynth`, `fluid-soundfont-gm` and Python `mido`.

```bash
python3 -I tools/make_vo.py <models> stories/rat-bounty/assets af_heart stories/rat-bounty 1.12
node tools/still.mjs out/stills --story rat-bounty --w 540 --h 960 --shot babies:2.0
node tools/render.mjs output/rb_video.mp4 --story rat-bounty --w 1080 --h 1920 --crf 16
python3 stories/rat-bounty/audio.py stories/rat-bounty/assets/timing.json stories/rat-bounty/assets/vo.wav output/rb_mix.wav
# then loudness-normalize the mix to -14 LUFS and mux; the last frame is held 1.4 s for the closing sting
```
