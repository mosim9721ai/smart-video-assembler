#!/bin/sh
# One command: «How a Black Hole Bends Time» (Farend), 60 s, vertical 1080×1920 at 60 fps.
#   sh build.sh      font (if missing) → voice (if missing) + speech check + word timings → events → picture →
#                    score + voice mix → subtitles (+ hold check) → master (−14 LUFS) → reading-time check → poster
# Needs the Lemo-Opuscar library with its core, voice and music tiers (LIB below), ffmpeg/ffprobe (6.1 or newer),
# and for the speech check a Python with sherpa-onnx and the Whisper base.en + Zipformer models (ASR_PY, MODELS in tools/asr_sherpa.py).
set -e
LIB=${LIB:-/root/lemo-opuscar}
export LIB
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=how-a-black-hole-bends-time
SIZE=1080x1920
WORKERS=${WORKERS:-4}
ASR_PY=${ASR_PY:-$HOME/tools/asr-venv/bin/python}
PY="$LIB/.venv/bin/python"
[ -f "$LIB/core/render/video.mjs" ] || { echo "build.sh: set LIB to the Lemo-Opuscar library folder"; exit 1; }

# font (OFL): Jost from github.com/google/fonts
if [ ! -f "$HERE/fonts/Jost-VF.ttf" ]; then
  mkdir -p "$HERE/fonts"
  curl -sfL -o "$HERE/fonts/Jost-VF.ttf" "https://raw.githubusercontent.com/google/fonts/main/ofl/jost/Jost%5Bwght%5D.ttf"
fi

# voice: Kokoro am_puck (deterministic); every line must transcribe back, and the check gives the word timings for the captions
NEED=""; for i in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15; do [ -f "$HERE/voice/v$i.wav" ] || NEED=1; done
if [ -n "$NEED" ]; then (cd "$LIB" && "$PY" core/tts/tts.py "$HERE/voice/lines.json" "$HERE/voice"); fi
if [ -x "$ASR_PY" ]; then
  "$ASR_PY" "$HERE/tools/asr_sherpa.py" "$HERE/voice/lines.json" "$HERE/voice"
elif [ ! -f "$HERE/voice/words.json" ]; then
  echo "build.sh: no speech-check Python at $ASR_PY and no voice/words.json: set ASR_PY (see tools/asr_sherpa.py)"; exit 1
else
  echo "build.sh: note: speech check skipped (no $ASR_PY); using the word timings in voice/words.json"
fi
python3 "$HERE/tools/gen_words.py"

# events, picture, mix, subtitles, master
cd "$LIB"
node core/render/events.mjs "$HERE" --size $SIZE
node core/render/video.mjs "$HERE" --fps 60 --size $SIZE --workers "$WORKERS" --out "$HERE/out/video.mp4"
"$PY" "$HERE/mix.py"
python3 "$HERE/tools/subs.py"
sh "$HERE/tools/mux.sh" "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/$NAME.mp4" 60

# checks: reading time of every on-screen text; every voice line heard inside the final mix
node core/render/readcheck.mjs "$HERE" --size $SIZE > "$HERE/out/readcheck.txt" && echo "readcheck ok"
if [ -x "$ASR_PY" ]; then
  ffmpeg -v error -y -i "$HERE/$NAME.mp4" -vn -ac 1 -ar 16000 "$HERE/out/final16k.wav"
  "$ASR_PY" "$HERE/tools/asr_sherpa.py" "$HERE/voice/lines.json" --file "$HERE/out/final16k.wav" --events "$HERE/events.json"
fi

# poster: the hook, both numbers up
ffmpeg -v error -y -ss 5.5 -i "$HERE/$NAME.mp4" -frames:v 1 -q:v 2 "$HERE/poster.jpg"
echo "done: $HERE/$NAME.mp4"
