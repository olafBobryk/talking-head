#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ "$(uname)" != Darwin ]; then
  echo "Automatic installation is for Mac. Checking the tools already available."
  exec python3 edit.py doctor
fi
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Complete Apple's developer tools installation, then run setup again."
  xcode-select --install
  exit 1
fi
if ! command -v brew >/dev/null; then
  echo "Install Homebrew from https://brew.sh/ first, then run setup again."
  exit 1
fi
for pair in "python3 python" "node node" "ffmpeg ffmpeg" "whisper-cli whisper-cpp"; do
  set -- $pair
  if ! command -v "$1" >/dev/null; then brew install "$2"; fi
done
if ! node -e "process.exit(Number(process.versions.node.split('.')[0])>=22?0:1)"; then
  echo 'Node 22 or newer is required. Ask before changing an existing Node installation.'
  exit 1
fi
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -c 'import numpy' 2>/dev/null || .venv/bin/python -m pip install numpy
if [ -z "${WHISPER_MODEL:-}" ]; then
  model="$HOME/.cache/whisper-cpp/ggml-small.en.bin"
  mkdir -p "$(dirname "$model")"
  valid() { [ -f "$1" ] && [ "$(shasum -a 1 "$1" | cut -d' ' -f1)" = db8a495a91d927739e50b3fc1cc4c6b8f6c2d022 ]; }
  if ! valid "$model"; then
    tmp=$(mktemp "$model.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    curl -fL --retry 2 -o "$tmp" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin
    valid "$tmp" || { echo "Speech model download failed verification."; exit 1; }
    mv "$tmp" "$model"
  fi
fi
.venv/bin/python engine/refresh_board.py
.venv/bin/python edit.py doctor
