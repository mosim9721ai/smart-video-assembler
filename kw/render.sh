#!/usr/bin/env bash
# Render an episode at 2160x3840 / 60 fps in parallel chunks, then join them losslessly (concat demuxer).
# Usage: ./render.sh <id> [chunks] [first_frame] [last_frame]
set -euo pipefail
cd "$(dirname "$0")"
ID="${1:-fork}"
CHUNKS="${2:-4}"
python3 -m src.compile "$ID" >/dev/null
NF=$(python3 -c "import pickle;print(pickle.load(open('build/${ID}_timeline.pkl','rb'))['nframes'])")
F0="${3:-0}"; F1="${4:-$NF}"
OUT="build/${ID}_4k"
mkdir -p "$OUT"
rm -f "$OUT"/chunk_*.mp4 "$OUT"/list.txt
N=$((F1 - F0)); STEP=$(( (N + CHUNKS - 1) / CHUNKS ))
echo "rendering $ID frames $F0..$F1 ($N) in $CHUNKS chunks of $STEP"
pids=()
for ((k=0; k<CHUNKS; k++)); do
  a=$((F0 + k*STEP)); b=$((a + STEP)); (( b > F1 )) && b=$F1
  (( a >= b )) && continue
  f=$(printf "%s/chunk_%02d.mp4" "$OUT" "$k")
  echo "file '$(basename "$f")'" >> "$OUT/list.txt"
  ( python3 -m src.render "$ID" "$a" "$b" 2.0 2>"$OUT/chunk_$k.log" \
    | ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgra -s 2160x3840 -framerate 60 -i - \
        -c:v libx264 -preset ultrafast -crf 12 -pix_fmt yuv420p -threads 1 "$f" ) &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$OUT/list.txt" -c copy "$OUT/video.mp4"
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=width,height,r_frame_rate,nb_read_packets -of csv=p=0 "$OUT/video.mp4"
