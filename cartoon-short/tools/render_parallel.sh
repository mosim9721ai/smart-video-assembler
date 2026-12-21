#!/usr/bin/env bash
# Render a story in parallel chunks (one browser = one CPU core each) and join them.
#   tools/render_parallel.sh out.mp4 --story cine-lab [--w 1080 --h 1920 --crf 16 --jobs 4 --chunks 16 --frames 1937]
# Software WebGL uses about one core per page, so 4 jobs on 4 cores is about 3.5x faster than one render.
# --chunks M (default = jobs) cuts the film into M pieces that are handed out as cores free up: shots with heavy motion
#   blur cost several times more per frame, so equal pieces per core would leave three cores idle at the end.
# KEEP_TMP=1 keeps the chunk files, so a reworked shot only needs the chunks that cover it re-rendered and the film joined again.
# --frames N skips the call that asks the browser for the frame count (the number printed by `render.mjs --info 1`).
set -euo pipefail
OUT=$1; shift
JOBS=$(nproc); CHUNKS=0; FRAMES=0; ARGS=()
while [ $# -gt 0 ]; do case $1 in --jobs) JOBS=$2; shift 2;; --chunks) CHUNKS=$2; shift 2;; --frames) FRAMES=$2; shift 2;; *) ARGS+=("$1"); shift;; esac; done
HERE=$(cd "$(dirname "$0")" && pwd)
if [ "$FRAMES" -gt 0 ]; then N=$FRAMES; else N=$(node "$HERE/render.mjs" /dev/null "${ARGS[@]}" --info 1 | tail -1); fi
[ "$CHUNKS" -gt 0 ] || CHUNKS=$JOBS
PER=$(( (N + CHUNKS - 1) / CHUNKS )); TMP=$(mktemp -d); FAIL=0
echo "frames: $N, jobs: $JOBS, chunks: $CHUNKS, per chunk: $PER, tmp: $TMP"
for ((i = 0; i < CHUNKS; i++)); do
  a=$((i * PER)); b=$((a + PER)); [ "$a" -ge "$N" ] && break
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do wait -n || FAIL=1; done
  node "$HERE/render.mjs" "$TMP/p$(printf %03d "$i").mp4" "${ARGS[@]}" --from "$a" --to "$b" > "$TMP/p$i.log" 2>&1 &
done
while [ "$(jobs -rp | wc -l)" -gt 0 ]; do wait -n || FAIL=1; done
[ "$FAIL" = 0 ] || { echo "a chunk failed, logs in $TMP"; exit 1; }
printf "file '%s'\n" "$TMP"/p*.mp4 > "$TMP/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$TMP/list.txt" -c copy "$OUT"
echo "done $OUT"
if [ "${KEEP_TMP:-0}" = 1 ]; then echo "chunks kept in $TMP"; else rm -rf "$TMP"; fi
