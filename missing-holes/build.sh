#!/bin/sh
# One command: «The Missing Holes» (Farend), 60 s, vertical 1080×1920 at 24 fps, 1930s rubber-hose cartoon.
#   sh build.sh      fonts (if missing) → voice (if missing) + speech check + word timings → events → picture →
#                    score → foley + voice mix → subtitles (+ hold check) → master (−14 LUFS, grain 3) →
#                    reading-time check → speech check inside the finished film → poster
# Needs the Lemo-Opuscar library with its core, voice and music tiers (LIB below), ffmpeg/ffprobe (6.1 or newer),
# and for the speech check a Python with sherpa-onnx and the Whisper base.en + Zipformer models (ASR_PY, models in tools/asr_sherpa.py).
set -e
LIB=${LIB:-$HOME/lemo-opuscar}
LEMO=$LIB; export LIB LEMO
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=the-missing-holes
SIZE=1080x1920
WORKERS=${WORKERS:-3}
ASR_PY=${ASR_PY:-$HOME/tools/asr-venv/bin/python}
PY="$LIB/.venv/bin/python"
[ -f "$LIB/core/render/video.mjs" ] || { echo "build.sh: set LIB to the Lemo-Opuscar library folder"; exit 1; }

# fonts (OFL): Shrikhand, Limelight, IM Fell English SC — fetched only if missing
sh "$HERE/tools/fonts.sh"

# voice: Kokoro am_michael (deterministic); every line must transcribe back, and the check gives the word timings for the captions
NEED=""; for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15; do [ -f "$HERE/voice/v$i.wav" ] || NEED=1; done
if [ -n "$NEED" ]; then (cd "$LIB" && "$PY" core/tts/tts.py "$HERE/voice/lines.json" "$HERE/voice"); fi
if [ -x "$ASR_PY" ]; then
  "$ASR_PY" -I "$HERE/tools/asr_sherpa.py" "$HERE/voice/lines.json" "$HERE/voice"
elif [ ! -f "$HERE/voice/words.json" ]; then
  echo "build.sh: no speech-check Python at $ASR_PY and no voice/words.json: set ASR_PY (see tools/asr_sherpa.py)"; exit 1
else
  echo "build.sh: note: speech check skipped (no $ASR_PY); using the word timings in voice/words.json"
fi
python3 "$HERE/tools/gen_words.py"

# events, picture, score, mix, subtitles, master
mkdir -p "$HERE/out"
cd "$LIB"
node core/render/events.mjs "$HERE" --size $SIZE --q preload=0
node core/render/video.mjs "$HERE" --fps 24 --size $SIZE --workers "$WORKERS" --q preload=0 --out "$HERE/out/video.mp4"
(cd "$HERE" && "$PY" music/score.py && "$PY" mix.py)
python3 "$HERE/tools/subs.py"
sh "$HERE/tools/mux.sh" "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/$NAME.mp4" 24 3

# checks: reading time of every on-screen text; every voice line heard inside the finished film
node core/render/readcheck.mjs "$HERE" --size $SIZE --q preload=0 > "$HERE/out/readcheck.txt" && echo "readcheck ok"
if [ -x "$ASR_PY" ]; then
  ffmpeg -v error -y -i "$HERE/$NAME.mp4" -vn -ac 1 -ar 16000 "$HERE/out/final16k.wav"
  "$ASR_PY" -I "$HERE/tools/asr_sherpa.py" --file "$HERE/out/final16k.wav" --events "$HERE/events.json" "$HERE/voice/lines.json"
fi

# poster: the officers' jaws drop in front of the shot-up plane
ffmpeg -v error -y -ss 2.1 -i "$HERE/$NAME.mp4" -frames:v 1 -q:v 2 "$HERE/poster.jpg"
echo "done: $HERE/$NAME.mp4"
