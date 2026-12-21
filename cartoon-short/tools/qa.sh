#!/usr/bin/env bash
# Checks on a Short, or on a silent preview straight from render.mjs:
#   bash tools/qa.sh output/<film>.mp4 [stories/<name>/assets/timing.json] [outdir]
# Prints the streams, black frames, freezes over 0.6 s (only the 1.4 s end hold should show),
# one-frame black blocks (blackpop_scan.py: NaN/Inf blots from the bloom pyramid),
# loudness (target -14 LUFS, true peak at most -1.5 dBTP) and the Whisper word error rate, and
# writes contact sheets to <outdir>/sheet_NN.jpg: one frame per second, left to right, top to bottom.
# Loudness and Whisper are skipped when the file has no audio; Whisper also needs the timing file.
set -euo pipefail
V=$1; T=${2:-}; OUT=${3:-$(dirname "$V")/qa}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"; rm -f "$OUT"/sheet_*.jpg
echo "== streams"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels -show_entries format=duration,size -of compact "$V"
echo "== black frames"
ffmpeg -hide_banner -i "$V" -vf blackdetect=d=0.1:pix_th=0.08 -an -f null - 2>&1 | grep -o "black_start.*" || echo "none"
echo "== freezes over 0.6 s"
ffmpeg -hide_banner -i "$V" -vf freezedetect=n=0.002:d=0.6 -an -f null - 2>&1 | grep -o "freeze_start: [0-9.]*\|freeze_duration: [0-9.]*" | paste - - || echo "none"
echo "== one-frame black blocks (every frame; a 1 fps sheet can miss them)"
python3 "$HERE/blackpop_scan.py" "$V" | sed 's/^/  /' || true
if [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$V")" ]; then
  echo "== loudness"
  ffmpeg -hide_banner -i "$V" -vn -af ebur128=peak=true -f null - 2>&1 | grep -A20 Summary | grep -E "I:|Peak:"
  if [ -n "$T" ]; then
    echo "== whisper"
    ffmpeg -loglevel error -y -i "$V" -vn -ac 1 -ar 48000 "$OUT/audio.wav"
    python3 "$HERE/asr_check.py" "$OUT/audio.wav" "$T"
  fi
else
  echo "== no audio stream: loudness and Whisper skipped"
fi
echo "== contact sheets"
ffmpeg -loglevel error -y -i "$V" -vf "fps=1,scale=180:320,tile=6x10" "$OUT/sheet_%02d.jpg"
ls "$OUT"/sheet_*.jpg
