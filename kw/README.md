# kw: countryball map-history Shorts engine

The whole pipeline is Python plus local tools. It uses no paid APIs, no stock assets and no samples.

```
research/<id>_facts.md        facts, sources, quotes, disputed points (every on-screen number lives here)
episode/<id>_lines.py         script: (id, speaker, text, pause) + voices, speaker tags, caption keywords
episode/<id>_map.py           map atlas levels (Mercator, north-up; antimeridian-safe via lon unwrapping)
episode/<id>_timeline.py      shot-by-shot direction in the DSL
src/setup_models.py           fetch Kokoro q8 ONNX + voices from npm, verify sha256, expose duration output
src/tts.py                    Kokoro voices -> audio/lines/<line>.wav, <line>.words.json, audio/cues_<id>.json
src/goldballs.py              gold 3D countryball sprites -> assets/gold/*.png (replace with your own if you like)
src/mapbake.py                bakes natural map atlases (NE shaded relief + bathymetry + glaciers, GSHHS coasts)
src/dsl.py                    L(), Scene, Cam, Actor, Do, M, Sfx, Shake, Fx, Music
src/compile.py                lines + word timings + direction -> build/<id>_timeline.pkl
src/stage.py                  frame compositor (map | scene back -> props -> actors -> front -> HUD/captions)
src/actors.py, anim.py        faces, gloves, hats, held props, squash/stretch, blinks, lip-sync from audio
src/hud.py                    captions, speaker tags, chips, stamps, counters, bursts, focus lines, poll card
src/mapview.py                map layer + overlays (tints w/ radial reveal, dim, lines/routes/arrows, pins, labels)
src/scenery.py                reusable vector scenery (sky, clouds, ridges, sea, gulls, grass, houses) + camera
src/props_<id>.py             episode props + ground scenes (drawn procedurally)
src/sfx_<id>.py               synthesized SFX library (compile fails on unmapped names, so no cue can be silent)
src/score.py                  procedural music (comic, sneaky, tension, sad, calm, march, anthem, victory, stop)
src/audio_<id>.py             mix + ducking, master to -14 LUFS / < -1 dBTP, AAC 320k
src/mg.py                     v2 motion graphics: kinetic slams, impacts, confetti, VS cards, callouts, phone counter,
                              big counters, emoji reactions, sunburst/halftone/speed backgrounds, typewriter, wipe bars
src/score2.py                 v2 beat-grid score (124 BPM styles: groove, drop, tiptoe, military, build, action, calm)
src/mix.py                    shared mixer: voice compression/EQ, SFX pitch variation + room reverb, ducking, mastering
src/qa.py                     stills + contact sheets (frame 0, line starts, camera moves, gags)
src/deliver.py                SRT, cover, final encode, spot checks
render.sh                     2160x3840 @ 60 fps in parallel chunks, lossless concat
```

High-energy options (set in episode/<id>_timeline.py): `BPM`/`BEAT0` (beat-synced camera pulses, actor bounce,
score grid), `CAPTION_STYLE = "box"`, `HANDHELD`, `AUTO_PUNCH` (camera punches on slams/stamps), transitions
`whip` (motion blur), `zoompunch`, `iris`, `stripes`, `glitch`, plus `Punch()` and the actor `take` reaction.

Episodes: `fork` (Operation Fork, 1940) and `perejil` (Parsley Island, 2002, high-energy style).

## Make an episode

```bash
cd kw
python -m src.setup_models          # once
python -m src.goldballs             # once (keeps existing sprites)
python -m src.tts <id>
python -m src.mapbake <id>
python -m src.compile <id>
python -m src.qa <id> sheets 0.3    # look at build/qa/sheet_*.png and fix
python -m src.audio_<id>
./render.sh <id> 4
python -m src.deliver <id> all      # srt + cover + final encode + checks
```

Python deps: `kokoro-onnx onnx skia-python numpy scipy pillow soundfile pyloudnorm basemap-data-hires`
(skia needs `libegl1 libgl1`). Map data: Natural Earth 10m GeoJSON from the
`nvkelso/natural-earth-vector` repo into `data/ne/`, plus `shadedrelief.jpg` from the `basemap-data` wheel
into `data/raster/`.
