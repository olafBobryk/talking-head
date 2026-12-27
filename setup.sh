#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ "$(uname)" != Darwin ]; then
  exec python3 bootstrap.py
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
exec python3 bootstrap.py
