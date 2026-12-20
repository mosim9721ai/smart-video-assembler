#!/usr/bin/env bash
# Render a story in N parallel chunks (one browser = one CPU core each) and join them.
#   tools/render_parallel.sh out.mp4 --story cine-lab [--w 1080 --h 1920 --crf 16 --jobs 4]
# Software WebGL uses about one core per page, so 4 jobs on 4 cores is about 3.5x faster than one render.
set -euo pipefail
OUT=$1; shift
JOBS=$(nproc); ARGS=()
while [ $# -gt 0 ]; do case $1 in --jobs) JOBS=$2; shift 2;; *) ARGS+=("$1"); shift;; esac; done
HERE=$(cd "$(dirname "$0")" && pwd)
N=$(node "$HERE/render.mjs" /dev/null "${ARGS[@]}" --info 1 | tail -1)
PER=$(( (N + JOBS - 1) / JOBS )); TMP=$(mktemp -d); PIDS=()
echo "frames: $N, jobs: $JOBS, per job: $PER, tmp: $TMP"
for ((i = 0; i < JOBS; i++)); do
  a=$((i * PER)); b=$((a + PER)); [ "$a" -ge "$N" ] && break
  node "$HERE/render.mjs" "$TMP/p$(printf %02d "$i").mp4" "${ARGS[@]}" --from "$a" --to "$b" > "$TMP/p$i.log" 2>&1 & PIDS+=($!)
done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=1; done
[ "$FAIL" = 0 ] || { echo "a chunk failed, logs in $TMP"; exit 1; }
printf "file '%s'\n" "$TMP"/p*.mp4 > "$TMP/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$TMP/list.txt" -c copy "$OUT"
echo "done $OUT"; rm -rf "$TMP"
