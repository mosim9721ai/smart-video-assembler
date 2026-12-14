#!/usr/bin/env bash
# Installs everything the cartoon-short pipeline needs on Ubuntu or Debian: a fresh VM, WSL,
# or a Codex cloud environment (its setup script: `bash cartoon-short/tools/setup.sh`).
# Safe to run again: it skips whatever is already there.
#   SKIP_SYSTEM=1 bash tools/setup.sh   only fetches the models (no apt, npm, pip or browser)
set -euo pipefail
cd "$(dirname "$0")/.."                                    # cartoon-short/
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
if [ "${SKIP_SYSTEM:-0}" != 1 ]; then
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq ffmpeg fluidsynth fluid-soundfont-gm curl bzip2
  npm install --no-audit --no-fund
  [ -e node_modules/playwright ] || npm install --no-save --no-audit --no-fund playwright@1.63.0
  npx playwright install --with-deps chromium              # headless Chromium; WebGL runs on SwiftShader, no GPU needed
  PKGS="numpy scipy soundfile mido kokoro-onnx==0.6.1 sherpa-onnx"
  python3 -m pip install -q $PKGS || python3 -m pip install -q --break-system-packages $PKGS
fi
# models, about 870 MB: Kokoro TTS, the zipformer aligner for word timings, Whisper base.en for QA
mkdir -p models && cd models
get() { [ -s "$2" ] || { curl -fsSL --retry 4 -o "$2.part" "$1" && mv "$2.part" "$2"; }; }
K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
S=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
get "$K/kokoro-v1.0.onnx" kokoro-v1.0.onnx
get "$K/voices-v1.0.bin" voices-v1.0.bin
for d in sherpa-onnx-zipformer-en-2023-06-26 sherpa-onnx-whisper-base.en; do
  [ -d "$d" ] || { get "$S/$d.tar.bz2" "$d.tar.bz2" && tar xjf "$d.tar.bz2" && rm "$d.tar.bz2"; }
done
echo "setup done; models in $(pwd)"
