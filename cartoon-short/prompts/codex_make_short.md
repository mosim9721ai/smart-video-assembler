# Prompt: build a new Short with this engine (Codex, or any coding agent)

The engine lives on the branch `claude/video-banane-sikhna-2mlosw` (not on `main`), so run
the agent on that branch.

Codex cloud, once: create an environment for this repository with the setup script
`bash cartoon-short/tools/setup.sh` (it installs ffmpeg, FluidSynth, Chromium and the Python
packages, and downloads about 870 MB of models while setup still has internet access).
The agent itself needs no internet after that.

Then start a task on that branch with the prompt below, after pasting in the production
pack from `chatgpt_production_pack.md`. A full 1080x1920 render takes about 20-35 minutes
on CPU.

```text
Make a new animated YouTube Short with the engine in cartoon-short/, in the same style as stories/cow-eyes ("Eyes on Their Butts") and at least as good.

Read first, in this order:
1. cartoon-short/README.md (the pipeline and every command)
2. cartoon-short/LEARNINGS.md (each rule comes from a real mistake; follow all of them)
3. cartoon-short/stories/cow-eyes/ as the reference story: vo_lines.py, shots.js, envs.js, props.js, cards.js, cast.js, fx.js, audio.py

THE STORY (script, shot list, characters and worlds, sound plan):
[paste the production pack here]

Steps:
1. Create cartoon-short/stories/<slug>/ with the same structure as stories/cow-eyes. Original characters and worlds only. Put the script in vo_lines.py: narrator af_heart, and the [VOICE 2] line as (text, "am_onyx", 1.05) like the cow-eyes mocker.
2. Voice and word timings: cd cartoon-short && python3 -I tools/make_vo.py models stories/<slug>/assets af_heart stories/<slug> 1.12
3. Build every shot as a deterministic function of time, timed to stories/<slug>/assets/timing.json. Render a still of every shot at 540x960 (node tools/still.mjs out/stills --story <slug> --w 540 --h 960 --shot <shot>:<seconds>) and look at each one: faces and the key action above 62% of the height, captions at 70%.
4. Render a 540x960 preview of the whole film (node tools/render.mjs output/<slug>_preview.mp4 --story <slug> --w 540 --h 960), run bash tools/qa.sh output/<slug>_preview.mp4 on it, look at every frame of the contact sheets, fix and repeat until every shot reads clearly.
5. Write stories/<slug>/audio.py: a MIDI score played by FluidSynth (FluidR3 GM) plus synthesized sound effects placed on the frames of the actions, following every Sound rule in LEARNINGS.md. Run tools/mask_check.py and fix every content word under +6 dB. Master with tools/master.py (-14 LUFS, true peak -1.5 dBTP).
6. Render 1080x1920 with --crf 16, mux with the 1.4 s end hold as in README.md, run tools/qa.sh on the final MP4 and compare its Whisper WER with tools/asr_check.py on the dry vo.wav. Write subtitles with tools/make_srt.py.
7. Add the story to README.md and every new lesson to LEARNINGS.md. Save the final MP4 and the SRT in cartoon-short/releases/ (git add -f; the MP4 must stay under 95 MB), commit everything on a new branch and open a pull request that lists the QA numbers: loudness, true peak, Whisper WER of the film vs the dry voice, black frames and freezes.

Never invent facts: every claim must come from the production pack's fact table. Treat the first render as a draft, not the result.
```
