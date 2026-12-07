#!/bin/sh
# Mux the finished film: sh tools/mux.sh video.mp4 mix.wav out.mp4 [fps=24] [grain=3]
# A project copy of the library's core/render/mux.sh that runs on ffmpeg 6.1 (the library's needs ffmpeg 7; this machine has 6.1):
#   · two-pass loudnorm to −14 LUFS / TP −1.2, linear (one gain for the whole film). LRA target 18 instead of 11: the film has two
#     silences and a quiet end card (measured LRA ≈ 14), and with 11 loudnorm would fall back to its dynamic mode and squash them;
#   · then the same 4× oversampled limiter at −1.6 dBFS with its look-ahead compensated (latency=1, supported by 6.1);
#   · the length is pinned to the picture with -t (older ffmpeg can misreport an audio stream's length), audio padded if short;
#   · if the encoded film still peaks above −1 dBTP, the audio alone is encoded again with the limiter lower (picture copied);
#   · film grain on the luma (noise=c0s=grain, temporal; 0 = none; this film uses 3), x264 crf 19, AAC 256k, +faststart.
#     Prints the measured loudness, LRA and true peak at the end.
set -e
LC_ALL=C; export LC_ALL
die() { echo "mux.sh: $*" >&2; exit 1; }
V="$1"; A="$2"; O="$3"; FPS="${4:-24}"; GR="${5:-3}"
case "$GR" in ''|*[!0-9.]*) die "grain must be a number (0 = none), got '$GR'";; esac
if [ "$GR" = "0" ]; then VF="fps=$FPS"; else VF="fps=$FPS,noise=c0s=$GR:allf=t"; fi
[ -f "$V" ] && [ -f "$A" ] && [ -n "$O" ] || die "usage: sh tools/mux.sh video.mp4 mix.wav out.mp4 [fps] [grain]"
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || die "ffmpeg and ffprobe are needed"
M=$(ffmpeg -hide_banner -nostats -i "$A" -af loudnorm=I=-14:TP=-1.2:LRA=18:print_format=json -f null - 2>&1) || die "cannot read $A"
J=$(echo "$M" | sed -n '/{/,/}/p')
g() { echo "$J" | grep "\"$1\"" | sed 's/.*: "\(.*\)".*/\1/'; }
for k in input_i input_tp input_lra input_thresh target_offset; do case "$(g $k)" in ''|*inf*|*nan*) die "could not measure $A";; esac; done
LN="loudnorm=I=-14:TP=-1.2:LRA=18:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true"
CEIL=-1.6
lim() { echo ",aresample=192000,alimiter=limit=$(awk -v d="$1" 'BEGIN { printf "%.4f", 10 ^ (d / 20) }'):attack=10:release=200:level=disabled:latency=1"; }
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | head -1)
TMP="$O.$$.part.mp4"; trap 'rm -f "$TMP"' EXIT
ffmpeg -y -loglevel error -i "$V" -i "$A" \
  -filter_complex "[0:v]$VF,format=yuv420p[v];[1:a]$LN$(lim $CEIL),aresample=48000,apad=whole_dur=$VD[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 19 -r "$FPS" -c:a aac -b:a 256k -movflags +faststart -t "$VD" "$TMP" \
  || die "ffmpeg failed while writing $O"
[ -s "$TMP" ] && mv -f "$TMP" "$O" || die "no output"
measure() { ffmpeg -hide_banner -nostats -i "$O" -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | head -3; }
R=$(measure); N=0
while [ $N -lt 3 ]; do
  OP=$(echo "$R" | awk '$1 == "Peak:" { print $2 }'); [ -n "$OP" ] || break
  awk -v p="$OP" 'BEGIN { exit !(p + 0 > -1) }' || break
  CEIL=$(awk -v c="$CEIL" -v p="$OP" 'BEGIN { printf "%.2f", c - (p + 1.3) }'); N=$((N + 1))
  echo "mux.sh: true peak $OP dB after encoding; encoding the audio again with the limiter at $CEIL dBFS" >&2
  ffmpeg -y -loglevel error -i "$O" -i "$A" -filter_complex "[1:a]$LN$(lim $CEIL),aresample=48000,apad=whole_dur=$VD[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k -movflags +faststart -t "$VD" "$TMP" || die "re-encode failed"
  mv -f "$TMP" "$O"; R=$(measure)
done
echo "$O"; echo "$R"
