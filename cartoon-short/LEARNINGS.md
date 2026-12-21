# Learnings: what makes these Shorts better

A running playbook. Every video adds to it, and every new video starts by reading it.
Each lesson comes from a real mistake or a real check on one of our videos.

## Story and script
- Open on the payoff, not the setup. "In 1902, a city paid people to kill rats. So people started farming them." gives the twist away up front, but makes people need the *how*.
- Use a fixed spine: hook → context → escalation → "But here's the strange part" → "You see…" → twist → a one-line moral.
- Fact-check every claim in the script before recording, and keep the SEO text to the same facts (no clickbait).
- About 230 words fits 70 s at Kokoro speed 1.12.
- A mocking voice in the hook ("Ha! So the lion's gonna be scared of a butt?") says what the viewer is thinking, and sets up the payoff ("So yes. The lions really were scared of a butt."). A second TTS voice for that one line breaks up the narration.
- End on a flip of the premise ("painted on cows, but there to save lions"): it gives a quotable last line.

## Picture (9:16 framing)
- The frame is narrow: horizontal half-FOV is only about 11–15°. Check every framing with the projection helper (`scripts/proj.py` idea: project key points to frame x/y) before rendering.
- Captions sit at 70% of the height. Keep faces and the key action above about 62%. Feet under the caption are fine.
- Leave headroom for jumps and raised arms (the head plus hat plus about 0.5 m).
- Wide, horizontal groups (a family, a crowd) don't fit 9:16. Break them into separate cards and cluster them, or shoot from a high angle.
- Any room the camera can turn around in needs all four walls and a ceiling, or it shows a black void.
- Solid cards (rats, props that stand in for 3D objects) must write depth (`material.depthWrite = true`). Otherwise the ink pass draws background lines through them and DOF blurs them wrongly.
- Card texture resolution should scale with on-screen size (the rat card uses about 1100 px per metre), or close-ups go soft.
- Arm targets near the face read as "eating" or "picking his nose". Hold props at the side at chest level (`to: [±0.66, -1.9]`).
- Mutable env state (lids, chairs) is shared between shots through the env cache, so reset it in each shot's setup.
- Drawn props are clipped by the actor's canvas. Actors that hold a long prop sideways (a rifle) need `wide: 1.3`–`1.8`.
- Animal cards clip heads, noses and tails in extreme poses (stalk, freeze, big cub heads). Pad the canvas (`pad` in `animalCard`) instead of moving the art.
- Check that crouching or lying animals don't sink below the ground: the ground line cuts them flat.
- Eyes in the dark read as a lit window unless they look like eyes: almond shapes with slit pupils, above the cover, and a blink.
- Small things vanish against busy backgrounds: put birds against the sky, not the trees.
- Never pull back from a head-only card: the missing body shows. Push in instead (a snap zoom).
- Judge framing on full-size frames or by projection, not on contact-sheet thumbnails.

## Motion
- Every shot needs one clear action that matches the words. A static talking head is a skipped Short.
- Camera: one motivated move per shot (push, crane, tilt to reveal), with a settle after each cut.
- A tilt-up reveal of a reaction (babies → greedy hunter) lands a beat better than a cut.

## Sound
- Real instrument samples (FluidSynth + FluidR3 GM) sound far better than synthesized notes.
- Never put a hit, crash or noisy SFX on top of a key word. Land it in the breath *after* the word (the word's end time + 20 ms): "Zero.", "lions.", "twist.", "up.". Under the word itself, only low instruments (timpani, tuba).
- Keep stabs short (0.2–0.3 s), with no cymbal tail. A held chord keeps masking the next words: the twist chord sat 8 dB above "twist" and Whisper heard "Not every cow".
- Punchline: stop the music for the line, then hit after the last word.
- QA with Whisper on the final mix against the dry voice. The mix WER should be within about 0.5% of the dry WER. Any word lost in the mix but not in the dry voice is being masked.
- Fade every sound's edges (2 ms in, 6 ms out) to avoid clicks. Hold the last frame about 1.4 s so the closing sting can ring out.
- Loudness: `tools/master.py` (−14 LUFS, true peak ≤ −1.5 dBTP). It finds peaks on a 4× oversampled copy and limits with look-ahead, then applies one constant gain. A gunshot's crack hides between samples: ffmpeg's loudnorm fell back to "dynamic" mode on it.
- Rhythmic sounds come from the same formula as the animation: pats, bell clanks and paw steps are computed from the `sin()` that moves the hand, bell or gait, so they land on the contact frame.
- Duck the music on a held speech gate (about 0.3 s), not only on the voice's loudness. Soft word endings ("herds.") were lost when the duck followed loudness alone.
- While the voice talks, carve the music and the SFX (dynamic EQ on the speech envelope, 80 ms smoothing). Music: about 5 dB at 1–5.2 kHz and 3 dB at 300 Hz–1 kHz. SFX: 3 dB at 300 Hz–1 kHz, 8 dB at 1–4 kHz and 6 dB at 4–8 kHz. Both stay full in the gaps.
- Under a word, whooshes, zips and swishes live low (200–1300 Hz, not 600–4000 Hz). Keep a gunshot's crack bright for 40 ms, then low-pass the tail at about 1.1 kHz. Texture sounds that repeat (brush strokes, bell clanks) sit 4 dB lower when they fall on a word.
- Cut whooshes only where no word is spoken: one on "Ha!" turned it into "saw".
- Under a word, keep only the sounds the picture needs, low-passed (roar, thud, brawl below 1.3 kHz), and let the top end open after the word.
- Run `tools/mask_check.py` on every mix. It measures each word's voice against everything else in three bands: vowels (200 Hz–1 kHz), consonants (1–4 kHz) and sibilants (4–8 kHz, s/t/ch). Each band is judged only on the 10 ms frames where the voice really has energy in it, so a /t/ burst is judged on sibilants and an aligner window that holds only a pause is skipped. `--stems` names the sound to blame. Fix every content word below +6 dB; Whisper only says *that* a word got lost, not *why*.
- Aligner word windows drift by up to 0.3 s. Before fixing a flagged word, look at its 10 ms trace: "Once" and "it." were flagged at −6 dB only because their windows held silence.
- Level the music by its median bed under speech (about 19.5 dB below the voice), and the SFX by their RMS over the whole film. Normalizing a bus to its mean while the voice talks undoes every masking fix: lowering the music under one word makes the normalizer raise the whole bus back up.
- Write the stems at the final mix's scale (divide by the mix's own peak), or every stem check measures the wrong level.
- Before chasing a Whisper flip ("lions" → "lion"), measure the music against the voice in that word's bands. At 26 dB below, it is an ASR quirk, not masking. The same flip came back on a mix that measured better: the final /z/ was +19.8 dB clear in its band.
- To see how hard the limiter works, compare the peaks of 10 ms windows (input × gain against output). A per-sample ratio is meaningless near zero crossings and reports 30 dB of reduction that is not there.

- **A static carve is not enough once the film is dense.** The Pickles film has about 600 effects over 65 s. A deeper EQ carve plus turning effects down by half where they fall on a word moved mask_check from 63 flagged words to 59. What fixed it was a **sidechained dynamic EQ** (`masker_notch` in `stories/pickles/audio.py`): an STFT of the voice and of the rest in the three speech bands, and in each band and 5 ms frame the music, effects and ambience are cut just enough to sit 9 dB under the voice (max cut 24 dB, 40 ms release). Only frames where the voice really has energy in that band are touched, and nothing below 200 Hz or above 8 kHz. Result: 0 of 196 words under +6 dB, while the music is on average only 2.6 dB lower under speech and the effects 1.7 dB. Whisper WER 1.5% on the mix against 2.0% on the dry voice.
- **Deliberate hits are marked.** `Bus.add(..., keep=True)` leaves an effect alone; any other effect that overlaps a word is turned down by up to half (`DUCK`). Ambience beds are `keep=True`.
- **Take hit times from the picture, not from the ear.** Footsteps come from the same gait-phase functions that move the legs (`walk_phase`, `dog_phase`, `steps_of`). For a prop that falls under physics (a sack), read its landing frame with `tools/probe.mjs` (here local time 0.915 s) instead of estimating. After the mix, read the envelope of the effects stem around each key event: all the key hits sat within 30 ms of their frame.
- **Smoke-test every synthesized effect alone, under several random seeds, before placing it.** Three kinds of bug turned up: adding arrays of different length (sum with `mx()`, which pads), an event that starts past the end of its buffer (use `addat()`, which clips), and a filter cutoff given as an array (`butter()` cannot move; fake moving formants with fixed band-passed noise times slow LFOs). One of them only showed for some seeds.
- **Check a drum kit before writing for it.** Render each percussion note on each kit and measure RMS. In FluidR3 the jazz kit (program 32) has every note of the standard kit, so a samba (agogo, cuica, surdo, congas, shaker: notes 63-87) can sit on top of a jazz band without a kit change.

## Process
- Stills first (cheap), then a 540p full preview with 1 s contact sheets, then the full render.
- Look at every contact sheet. Problems found at 540p cost minutes; problems found after the final render cost half an hour.
- Subtitles: `tools/make_srt.py` (one-line captions, balanced breaks, names kept whole).
- **Render in small chunks.** `tools/render_parallel.sh out.mp4 --story X --w 1080 --h 1920 --jobs 4 --chunks 16 --frames N` hands the film out in 16 pieces as cores free up (shots with heavy motion blur cost several times more per frame, so one equal piece per core leaves three cores idle at the end). `KEEP_TMP=1` keeps the chunk files, so a reworked shot only needs the chunks that cover it. Pass `--frames` (duration x 30, rounded up) rather than asking the browser with `render.mjs --info 1`: an earlier `--info` call hung and left a node process behind. Check `pgrep -af render.mjs` before a long render.
- **Shell:** `SP=/path && cmd &` puts the assignment inside the background job. Set variables on their own line first.
- **Look-dev helpers:** `tools/camgrid.mjs` (grid views for placing the camera), `tools/probe.mjs` (evaluate an expression inside a shot at a local time; it needs an explicit `return`, and exposes `s`, `c`, `at(lt)`, `wp(obj)`).
- Scores so far (Whisper WER, mix vs dry voice): Rat Tail Bounty 2.1% vs 1.7%; Eyes on Their Butts 5.7% vs 7.3% on the final file (the dry voice's errors are numbers written as digits and "plain"/"plane"), with 5 of 187 words under +6 dB in mask_check (18 before the SFX carve and the darker effects). The Dog That Found the World Cup: mix 1.5% vs dry 2.0% (all three errors are digits written as words), 0 of 196 words under +6 dB after the dynamic EQ (63 before). Final file: -14.0 LUFS, peak -1.7 dBFS, 0 black frames, 0 black blocks, WER 1.5% (3 of 200), ghost audit 72 flagged frames against 103 before the adaptive rework (what is left are gap-fill frames, sparkle fields and 1-3 frame flashes, cropped at 100%). Timing on 4 cores: the full film about 40 min in 16 chunks; re-rendering 4 chunks in parallel 8-20 min (the paper-tear shot is the slowest); one chunk split in 3 parts 7 min. A share copy at crf 22 is 30 MB against 115 MB for the master and sits at 45.7 dB PSNR from it.

## Competitor analysis (to fill per channel)
For each reference video, note: hook in the first 2 s, words per second, cuts per 10 s, caption style, number of characters, music style, length, views, and the one moment that made it shareable. Then beat each of those deliberately.

### Rick's Clips (@ricksclips3000), from public stats pages, early December 2026
- About 229K–237K subscribers, about 485M total views, about 150 videos (CreatorRecon, vidIQ; the figures differ a little by source and date).
- Top videos (CreatorRecon): "The Ancient Jar That Warned an Empire" 36.1M, "Why Perfect Railroads Don't Work" 33.1M, "The Job Nobody Wants in Japan" 19.4M, "Why Sailors Carried Storm Oil" 17.5M, "This Shape Saved Roller Coasters" 14.7M, "The Pink Prison Cell Experiment" 12.0M.
- Title patterns that win: a concrete object plus a big consequence ("The ___ That ___"), or "Why ___" about something that sounds wrong. Short, no numbers, no clickbait words.
- Not yet done: a frame-by-frame study of their videos. It needs the video files (YouTube is blocked in this environment), so it waits for uploads.

## 3D engine (cine renderer)

- **Say what the engine is.** Software WebGL cannot match Sora/Veo-style photorealism. Build a stylised PBR look on purpose and call it that.
- **Additive accumulation needs `autoClear = false`.** `renderer.render()` clears the target first, so K sub-frames overwrote each other and the
  image came out at 1/K brightness. Compare mean luma of a K=1 and a K=3 still after touching the accumulation code.
- **A mauve sky is a mixing bug.** Mixing orange and blue directly passes through grey-pink. Use a 5-stop gradient (orange, amber, pale teal, blue, deep blue).
- **Backlit characters need a fill light.** Golden-hour rim light alone gives a black silhouette. Add a cool, shadowless fill from the camera side (about 0.75-0.9).
- **Depth-of-field strength is in pixels at far focus:** `far blur = aperture * (1 - focus / d)`. For a portrait look use `aperture` 15-20 and `maxCoc` 26-30; 7 is barely visible.
- **Keep grass off the lens.** Tall blades between camera and actor hide the acting. Use a `clearing` around the actor and `grassFront` to keep the near field empty.
- **Eyes must bulge a little more than the iris.** An iris sphere whose front is inside the eyeball never shows. Put its front at about 1.1 x the eye radius.
- **Hold props continuously.** Binoculars that appear only when grabbed pop in. Hang them on a strap from frame 1 and let the hands reach for them.
- **Time the reaction before the reveal.** Fright first with the binoculars still up, then drop them to show the face.
- **Measure at the real size.** A 540x960 still is 4x cheaper than 1080x1920. Time the final size before planning a long render.
- **Ghosting is the gap between sub-frames, not K itself.** Copies sit `v * shutter / K` pixels apart (v = pixels per frame). Up to about 4 px it reads as blur, past 6 px you see separate copies. A whip-pan at 900 px/frame with K=8 and shutter 0.85 leaves 100 px gaps, so no K you can afford fixes it.
- **Camera moves: weld the copies with the gap-fill blur.** `look.mbFill: 1` runs a centred camera-reprojection blur as long as the gap on the K-averaged image, which turns the copies of a whip-pan or a push-in into one streak for the price of one pass. It assumes a static world, so leave it off when the camera tracks a moving subject (the subject would be smeared).
- **Let the engine pick K: `look.adaptive`.** `src/adaptive.js` projects the vertices of every visible mesh at the start, middle and end of the shutter and chooses K from the speed the fastest 3% of the covered picture reaches (`K = D / 4 px`, capped at `kmax`; past the cap the shutter is shortened). Still frames stay at 2-3 samples, a flung arm gets 8-16. On the Pickles film it added about 28% to the sub-frame count and removed the visible ghosting everywhere.
- **Sample the surface, not the bounding box.** The first estimator used box corners and the centre: a push-in on a dog's face has no motion at the centre, so it read as static and the face came out with five rings. Use real vertices, only the on-screen ones, and weight them by the screen area their mesh covers.
- **The estimator must see everything that moves, or K stays low and the copies show.** The first `adaptive` skipped instanced meshes and judged big surfaces by their few vertices, so the torn-paper scraps (an `InstancedMesh`) and a bus filling the frame got K=2-8 and showed 7-8 stacked copies at 100%. Now each instance counts (at most 240 per mesh), every mesh gets a 4x4 lattice on each bounding-box face, and a mesh that is partly behind the lens is measured from the samples that land on screen. Each figure is the larger of the old vertex-only estimate and the new ones, so the extra samples can only add motion (a first attempt without the max diluted the real vertices and lowered K in 39 frames). Still not seen: `Points` (sparkles, soft enough to hide it) and skinned meshes.
- **Ask the estimator why.** `node tools/ghost_looks.mjs --story X --only shot --debug` lists, per frame, which meshes were kept, partial or dropped and their screen area. My first guess ("a mesh behind the lens is dropped") was wrong; the dump showed the bus had been dropped for having no vertices on screen, in 5 seconds instead of a re-render.
- **Gap-fill is for flat or far content, not a close curved face.** With a 10.8 px camera gap, K=3 + fill left a layered echo on a dog's eyes and ear rims; K=6 was better and K=10 matched a K=24 reference. Banners, buildings and whip-pans at 25+ px gaps were clean at 100%. For a close-up with a camera move set `adaptive: { gap: 4, kmax: 12, camGap: 3.5 }` on that shot.
- **Stepped copies are worse than less blur.** When K would pass `kmax` the shutter shrinks; its floor `minShutter` is now 0.15 (was 0.25), so a flying scrap at 360 px/frame gets 12 sub-frames over a short shutter instead of stepped copies.
- **Cache the optical flow, then ask "what if".** `ghost_audit.py --cache flow.npz` keeps the flow of a film (60 MB); re-scoring it against a new `looks.json` takes seconds. Compare the old and new decisions per chunk, and re-render only the chunks whose decisions changed AND whose score improves (4 of 16 here, about 12 minutes in parallel).
- **Audit false alarms to expect.** Gap-fill frames (the audit ignores `fill`), sparkle fields (soft bokeh stars), and any flow above about 100 px at the 270 px analysis size (Farneback loses track). Before acting on a flag, crop the frame at 1080 px; after an engine change, crop it again.
- **Check `update()` before editing a shot's `LOOK`.** Several shots set `this.look.subframes` and `this.look.shutter` every frame (the whip-pans); a static edit then changes nothing. `grep -n "look.subframes" stories/*/shots*.js` first.
- **Ease-out from rest is an instant top speed.** `easeOut` (cubic) over 0.5 s peaks at 3x the average speed, smoothstep at 1.5x; a double ease (`easeInOut(ss())`) peaks at 4.5x. For fast hoists and thrusts use smoothstep: the arms stop jumping and half the blur is needed.
- **Audit with flow, then look at 100% crops.** `tools/ghost_looks.mjs` + `tools/ghost_audit.py` multiply the optical flow of the rendered film by `shutter / K` and rank frames by how much edge-bearing picture has a gap above 5 px. It does not know about depth of field (blurred backgrounds hide the steps, so they are false alarms), so crop the top frames at 1080 px before deciding. Steps that vanish in a 360 px contact sheet are obvious at full size: doubled banner letters, rings around a dog's eyes.
- **One Inf pixel can black out half the frame.** The HDR buffers are half float (max 65504). A very glossy highlight under a strong spot (the gold trophy behind the glass, roughness 0.03 under a 330-intensity spot) overflows to Inf; the bloom pyramid turns Inf into NaN (`Inf / Inf` in the Karis average) and the 13-tap down and tent-up passes spread it, so 6 bad pixels became an 860x870 px black rectangle in ONE frame (f344), visible only at 1080p with K=12: it never showed in the 540p previews, nor with K=2 or K=6, because only some sub-frame jitters hit the highlight. Fix in `src/cine.js`: every read of an HDR buffer goes through `safe()` (NaN to 0, limited to +-1000; nothing the grade can show is above that), checked at the same frame (0 non-finite pixels, 6 before) and against three untouched frames (PSNR about 40 dB, the same as the encode noise).
- **Find a one-frame glitch by bisecting the pipeline, not by guessing.** Reproduce at the real size and K first (`still.mjs --param "ov=adaptive:0,subframes:12,shutter:0.226"`), then switch off one thing at a time (adaptive, K, size). The look-dev views then tell the stage: `debug:1` scene after the pre pass was clean, `debug:4` bloom had the block, so the poison entered between them. `debug:5` paints non-finite pixels magenta, above 1000 yellow, above 60 cyan.
- **A 1 fps contact sheet found it by luck; scan every frame.** `python3 tools/blackpop_scan.py film.mp4` flags a block that is exact black in frame f but bright in f-1 and f+1, as a connected region of 12+ 8x8 blocks (at quarter size). Designed dark sets, cuts and sparkle fields do not trigger it; on the Pickles film it flags f344 (475 blocks) and nothing else. Run it on every final film next to `qa.sh`.
- **Known minor artifact: DOF over a K-averaged smear.** The depth buffer holds the LAST sub-frame only, so where a close-up moves 15+ px inside the shutter (Pickles sitting down, `pickles` shot, f962-966) the DOF pass leaves faint stacked arcs (about 10 levels) on high-contrast rims such as the top of the nose. They vanish with `aperture:0`, are not the bokeh weighting (`bokeh:0` keeps them) and are visible only in a 4x crop; a real fix needs the depth accumulated over sub-frames. For a cover still render with `ov=adaptive:0,subframes:16,shutter:0.02,motionBlur:0` instead.
- **Long coats poke the knees through.** A coat skirt built as a narrow lathe is crossed by the legs when they swing; widen the skirt (done for the 1966 trench coat).
- **Portrait framing needs a caption band.** The captions sit at about 70% of the frame height; keep faces and the key prop above it.
