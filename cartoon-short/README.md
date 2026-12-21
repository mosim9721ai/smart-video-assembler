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

Requirements: Node 22, Playwright with Chromium, ffmpeg, FluidSynth with the FluidR3 GM
soundfont, and Python 3 with `numpy scipy soundfile mido kokoro-onnx sherpa-onnx`.
`bash tools/setup.sh` installs all of it on Ubuntu, Debian or WSL (or as a Codex cloud
environment's setup script) and downloads the models, about 870 MB, to `models/`.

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

### Eyes on Their Butts (`stories/cow-eyes`)

Botswana: scientists paint eyes on cows' butts, and lions stop attacking them
(Radford, Jordan et al., *Communications Biology*, 2020). It has 31 shots: the
Okavango Delta by day, at dawn, at dusk, at golden hour and at night, a cattle
kraal, a research camp and a lion ridge. The lions, cows and impala are drawn cards
(`cards.js`); the people are the shared Actor rig. One line is spoken by a second
voice (`am_onyx`, set in `vo_lines.py`).

```bash
python3 -I tools/make_vo.py <models> stories/cow-eyes/assets af_heart stories/cow-eyes 1.12
node tools/still.mjs out/stills --story cow-eyes --w 540 --h 960 --shot night:0.6
node tools/render.mjs output/ce_video.mp4 --story cow-eyes --w 1080 --h 1920 --crf 16
python3 stories/cow-eyes/audio.py stories/cow-eyes/assets/timing.json stories/cow-eyes/assets/vo.wav output/ce_mix.wav
python3 tools/mask_check.py output/ce_mix.wav output/ce_mix_voice.wav stories/cow-eyes/assets/timing.json \
  --stems output/ce_mix_music.wav output/ce_mix_sfx.wav output/ce_mix_amb.wav   # words the music or SFX cover
python3 tools/master.py output/ce_mix.wav output/ce_mix_norm.wav      # -14 LUFS, true peak -1.5 dBTP
ffmpeg -i output/ce_video.mp4 -i output/ce_mix_norm.wav -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=1.4,format=yuv420p[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest output/eyes_on_their_butts.mp4
python3 tools/make_srt.py stories/cow-eyes/assets/timing.json seo/cow-eyes/eyes_on_their_butts.en.srt
```

`audio.py` also writes `_music`, `_sfx`, `_amb`, `_voice` and `_nomusic` stems, all at the mix's scale. Run Whisper on the mix
and on `_nomusic` to find any word the music or the effects hide.

### The Dog That Found the World Cup (`stories/pickles`), the first full film on the cine renderer

London, 1966: the Jules Rimet Trophy is stolen from a stamp show, a dog called Pickles finds it a week later, and the story ends
with the 1983 theft in Rio that nobody has solved. 64.6 s, 28 shots, 1080x1920, `PIPELINE = 'cine'`. Everything is 3D: a clay-toy
`Toon` cast in different outfits (bobby, trilby, coat, cap, shorts), a four-legged `Pickles` rig, Westminster Central Hall, a London
street, a police station, a park, a Wembley stand, a newsroom, the Rio facade at night. The shots are split over `shots_a.js`
(1-9), `shots_b.js` (10-20) and `shots_c.js` (21-28); `common.js`, `props.js`, `sets_out.js`, `sets_in.js` and `envs.js` hold the shared parts.

```bash
python3 -I tools/make_vo.py <models> stories/pickles/assets bm_george stories/pickles 1.25
node tools/still.mjs out --story pickles --w 540 --h 960 --shot arrest:0.9 --shot empty:1.1      # look at single moments
node tools/probe.mjs --story pickles --shot arrest:0.9 'return JSON.stringify(c.position.toArray())'   # read a value (here the camera) inside a shot at local time 0.9
KEEP_TMP=1 tools/render_parallel.sh output/pk_video.mp4 --story pickles --w 1080 --h 1920 --crf 16 --jobs 4 --chunks 16 --frames 1937
python3 stories/pickles/audio.py stories/pickles/assets/timing.json stories/pickles/assets/vo.wav output/pk_mix.wav
python3 tools/mask_check.py output/pk_mix.wav output/pk_mix_voice.wav stories/pickles/assets/timing.json \
  --stems output/pk_mix_music.wav output/pk_mix_sfx.wav output/pk_mix_amb.wav
python3 tools/master.py output/pk_mix.wav output/pk_mix_norm.wav --lufs -14 --tp -1.5
ffmpeg -i output/pk_video.mp4 -i output/pk_mix_norm.wav -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=1.4,format=yuv420p[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest output/the_dog_that_found_the_world_cup.mp4
python3 tools/make_srt.py stories/pickles/assets/timing.json seo/pickles/the_dog_that_found_the_world_cup.en.srt
```

`stories/pickles/audio.py` writes the whole sound track: a 28-section MIDI score (swing band with jazz kit, a samba for Brazil, creeping
pizzicato for the thefts, choir and brass for the find, a lonely oboe for the empty cabinet) rendered with FluidSynth, about 600 synthesized
effects placed on the frames where the shots act (footsteps from the gait phase, the glass break on the crowbar's strike, a record scratch
after "cup"), ambience beds per place, and a dynamic-EQ pass that keeps the voice 9 dB above everything else in the speech bands.

## The cine renderer: PBR 3D with a film-style post stack (`PIPELINE = 'cine'`)

The default pipeline draws flat, ink-outlined 2D characters in a painted 3D world. A story can instead opt into the
**cine** pipeline (`export const PIPELINE = 'cine'` in its `shots.js`) and get a physically based, HDR, "animated feature" look.
It is still three.js on a software GPU (SwiftShader), so the target is stylised Pixar-grade 3D, **not** photoreal AI video.

| Piece | File | What it does |
| --- | --- | --- |
| Renderer | `src/cine.js` | HDR (RGBA16F, every read goes through `safe()`: NaN to 0, limited to +-1000, so one Inf pixel cannot poison the bloom pyramid) 4x MSAA scene, optional sub-frame accumulation (real motion blur + AA), half-res ambient occlusion with a bilateral blur, god rays toward the sun, camera-reprojection motion blur, bokeh depth of field (near and far, highlight weighted), 5-level bloom, ACES / neutral tone map, lift-gamma-gain, split toning, chromatic aberration, vignette, grain, dither |
| World kit | `src/cine_kit.js` | procedural HDR sky (5-stop golden-hour gradient, clouds, sun) that also feeds image-based lighting, sun + fill lights, wind-blown instanced grass with backlit translucency and a clearing, acacia trees, hazy ridge layers (atmospheric perspective), dust motes, `softShade()` wrap/SSS patch |
| Characters | `src/cine_chars.js` | `Toon`: a vinyl-toy figure with PBR skin / cloth / leather, glossy eyes with lids, brows, a smiling / open mouth, hat, binoculars on a strap, analytic two-bone IK for arms and legs, a procedural walk, breathing and head noise |
| Demo | `stories/cine-lab` | the 6.4 s "scout" shot: walk in, binoculars, a fright, a hat tip. `audio.py` scores it |

Per-shot `look` knobs: `focus, aperture, maxCoc, nearBlur, bokeh, exposure, contrast, saturation, motionBlur, subframes, shutter, mbFill, adaptive,
ao{radius,intensity,strength}, rays{strength,color}, bloom{strength,threshold}, tonemap, vignette, grain, ca, lift, gamma, gain,
shadowTint, highTint, fade, debug (1 scene, 2 AO, 3 depth, 4 bloom, 5 non-finite pixels: magenta NaN/Inf, yellow >1000, cyan >60, 6 circle of confusion)`. `look.focus` can be set from `update()` every frame: the demo
auto-focuses on the actor.

### Motion blur: sub-frames, gap-fill and `adaptive`

`subframes` (K) renders K moments inside the shutter (`shutter` = fraction of a frame, 0.5 = a 180-degree shutter) and averages them in HDR. That gives
real object motion blur plus anti-aliasing, but the copies must sit only a few pixels apart (`speed * shutter / K <= 4 px`) or they show as steps.

* `adaptive: { gap: 4, kmax: 12, camGap: 70, minShutter: 0.15 }` (on by default in `stories/pickles`): per frame `src/adaptive.js` measures the on-screen
  speed of the visible meshes, each instance of an `InstancedMesh` and a lattice on big surfaces (object-only, camera-only and both) and sets K from it, so a still
  frame costs 2-3 renders and a whip-pan or a flung arm gets up to `kmax`. If K would pass `kmax` the shutter is shortened instead (down to `minShutter`).
  `camGap` is the largest camera-only gap that the gap-fill is trusted to weld: the default suits banners and whip-pans, a close curved face wants about 3.5.
  `?ov=adaptive:0` turns it off for a comparison still.
* `mbFill: 1`: a centred camera-reprojection blur as long as the gap between sub-frames, applied to the K-averaged image. It welds the copies of a camera-only move
  (whip-pan, push-in) into one streak. `adaptive` switches it on by itself when the camera dominates. Do not use it while the camera tracks a moving subject.
* `tools/ghost_looks.mjs` + `tools/ghost_audit.py` audit a finished film: optical flow times `shutter / K`, ranked by how much edge-bearing picture shows a
  gap above 5 px (`node tools/ghost_looks.mjs --story pickles > looks.json; python3 tools/ghost_audit.py film.mp4 looks.json --cache flow.npz --json all.json --sheet worst.jpg`).
  `--cache` keeps the film's optical flow so another `looks.json` can be scored in seconds; `ghost_looks.mjs --only shot --debug` lists which meshes the estimator kept or dropped.
  `window.renderFrame(0, {shot, lt, noReturn: true, adaptOnly: true})` returns the decision (K, shutter, fill, D) for one frame without rendering.

Measured on 4 CPU cores, no GPU, 1080x1920: **about 2.4 s per frame with 1 sub-frame, about 5.9 s with 3** (the grass and the
4096 shadow map dominate; the post passes are cheap). A 60 s film at 30 fps is therefore about 1.2 h (K=1) to 3 h (K=3) on one core; `tools/render_parallel.sh` splits it over all cores (the 6.4 s demo, 192 frames, K=3, took 5 min on 4 cores, so a 60 s film is about 50 min).

```bash
node tools/still.mjs out --story cine-lab --w 540 --h 960 --shot scout:4.6 --param k=1   # fast look-dev still
node tools/still.mjs out --story cine-lab --w 1080 --h 1920 --shot scout:3.4 --profile     # per-pass timing
tools/render_parallel.sh raw.mp4 --story cine-lab --w 1080 --h 1920                     # the film, one chunk per CPU core (video only)
python3 stories/cine-lab/audio.py stories/cine-lab/assets/timing.json mix.wav 1.0
python3 tools/master.py mix.wav mix14.wav --lufs -14 --tp -1.5
```

## Checks before upload

```bash
bash tools/qa.sh output/<film>.mp4 stories/<name>/assets/timing.json   # streams, black frames, freezes, one-frame black blocks, loudness, Whisper WER, contact sheets
python3 tools/blackpop_scan.py output/<film>.mp4   # on its own: a block that is black in one frame and bright in both neighbours (NaN blots)
node tools/still.mjs out --story <name> --nocap --q 0.97 --param "ov=adaptive:0,subframes:16,shutter:0.02,motionBlur:0" --shot name:lt   # crisp caption-free cover still
python3 tools/asr_check.py stories/<name>/assets/vo.wav stories/<name>/assets/timing.json   # the dry voice's WER, for comparison
```

## Prompts for other AI tools

`prompts/chatgpt_production_pack.md` asks a chat model for a researched script, shot list,
sound plan and SEO in the shape this pipeline needs. `prompts/codex_make_short.md` asks a
coding agent (Codex, or a Claude Code session) to build, render and check a new story with
this engine.
