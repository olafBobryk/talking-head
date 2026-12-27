"""Prepare the local editor after the creator agrees to software downloads."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv

ROOT = Path(__file__).resolve().parent
MODEL = Path.home() / ".cache" / "whisper-cpp" / "ggml-small.en.bin"
URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin"


def verified(path):
    digest = hashlib.sha1()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == "db8a495a91d927739e50b3fc1cc4c6b8f6c2d022"


def speech_model():
    if os.environ.get("WHISPER_MODEL") or not shutil.which("whisper-cli"):
        return
    if MODEL.exists():
        if not verified(MODEL):
            raise SystemExit("Existing speech model failed verification. Choose a verified file with WHISPER_MODEL.")
        return
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MODEL.parent) as tmp:
        target = Path(tmp) / MODEL.name
        if shutil.which("curl"):
            subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", target, URL], check=True)
        else:
            with urllib.request.urlopen(URL, timeout=90) as response, target.open("wb") as file:
                shutil.copyfileobj(response, file)
        if not verified(target):
            raise SystemExit("Speech model download failed verification.")
        target.replace(MODEL)


def main():
    if sys.version_info < (3, 9):
        raise SystemExit("Python 3.9 or newer is required.")
    missing = [name for name in ("node", "ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing:
        raise SystemExit("Missing tools: " + ", ".join(missing))
    if int(subprocess.check_output(["node", "-p", "process.versions.node.split('.')[0]"])) < 22:
        raise SystemExit("Node 22 or newer is required.")
    env = ROOT / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        if env.exists():
            raise SystemExit("Existing .venv has no compatible Python. Choose a fresh project folder.")
        venv.create(env, with_pip=True)
    if subprocess.run([python, "-c", "import numpy"], stderr=subprocess.DEVNULL).returncode:
        subprocess.run([python, "-m", "pip", "install", "numpy"], check=True)
    speech_model()
    subprocess.run([python, ROOT / "engine/refresh_board.py"], check=True)
    subprocess.run([python, ROOT / "edit.py", "doctor"], check=True)
    print("Editor command:", python, ROOT / "edit.py")


if __name__ == "__main__":
    main()
