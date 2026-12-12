# Learnings: what makes these Shorts better

A running playbook. Every video adds to it, and every new video starts by reading it.
Each lesson comes from a real mistake or a real check on one of our videos.

## Story and script
- Open on the payoff, not the setup. "In 1902, a city paid people to kill rats. So people started farming them." gives the twist away up front, but makes people need the *how*.
- Use a fixed spine: hook → context → escalation → "But here's the strange part" → "You see…" → twist → a one-line moral.
- Fact-check every claim in the script before recording, and keep the SEO text to the same facts (no clickbait).
- About 230 words fits 70 s at Kokoro speed 1.12.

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

## Motion
- Every shot needs one clear action that matches the words. A static talking head is a skipped Short.
- Camera: one motivated move per shot (push, crane, tilt to reveal), with a settle after each cut.
- A tilt-up reveal of a reaction (babies → greedy hunter) lands a beat better than a cut.

## Sound
- Real instrument samples (FluidSynth + FluidR3 GM) sound far better than synthesized notes.
- Never put a hit, crash or noisy SFX on top of a key word. Land the fanfare *after* the word.
- Punchline: stop the music for the line, then hit after the last word.
- QA with Whisper on the final mix against the dry voice. The mix WER should be within about 0.5% of the dry WER. Any word lost in the mix but not in the dry voice is being masked.
- Fade every sound's edges (2 ms in, 6 ms out) to avoid clicks. Hold the last frame about 1.4 s so the closing sting can ring out.
- Loudness: two-pass loudnorm to −14 LUFS, then a limiter, before AAC.

## Process
- Stills first (cheap), then a 540p full preview with 1 s contact sheets, then the full render.
- Look at every contact sheet. Problems found at 540p cost minutes; problems found after the final render cost half an hour.

## Competitor analysis (to fill per channel)
For each reference video, note: hook in the first 2 s, words per second, cuts per 10 s, caption style, number of characters, music style, length, views, and the one moment that made it shareable. Then beat each of those deliberately.
