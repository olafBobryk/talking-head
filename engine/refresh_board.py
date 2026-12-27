"""Fetch the public player only. Never run its installer in a creator's project."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "track-board"
SOURCE = "olafBobryk/skills"


def adapt(html):
    # Keep media, feedback and fonts local even inside an embedded browser.
    html = re.sub(r'<link [^>]*href="https://fonts.googleapis.com/[^>]+>', '', html)
    if 'http://' in html or 'https://' in html or html.count('if (!window.claude?.use)') != 2:
        raise ValueError("unrecognized network or storage behavior")
    html = html.replace('if (!window.claude?.use)', 'if (CFG.localOnly || !window.claude?.use)')
    html = html.replace('navigator.clipboard.writeText(', 'copyNotes(').replace("Couldn't copy", "Copy manually")
    html = html.replace('<meta charset="utf-8">', """<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' file: blob: data:; media-src 'self' file: blob:; connect-src 'self' file:">""", 1)
    return html.replace('function setPick(', '''if (!CFG.slots.length) { $("foot").hidden=true; document.querySelector(".notes").hidden=true; }
async function copyNotes(text) {
  try { await navigator.clipboard.writeText(text); }
  catch { window.prompt("Select and copy your notes",text); throw Error("Manual copy"); }
}
function setPick(''', 1)


def refresh():
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        stage = Path(tmp)
        def run(*cmd):
            subprocess.run(cmd, cwd=stage, check=True, timeout=90, stdout=subprocess.DEVNULL,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "DISABLE_TELEMETRY": "1"})
        run("npx.cmd" if os.name == "nt" else "npx", "-y", "skills@1.12.2", "add", SOURCE, "--skill", "track-board",
            "--project", "--copy", "--no-telemetry", "-y")
        lock = json.loads((stage / "skills-lock.json").read_text(encoding="utf-8"))["skills"]["track-board"]
        rev = lock["commit"]
        if lock["source"] != SOURCE or not re.fullmatch("[0-9a-f]{40}", rev):
            raise ValueError("unexpected skill source")
        skill = stage / ".agents/skills/track-board"
        player = stage / "player.html"
        player.write_text(f'<!-- track-board {rev} -->\n' + adapt((skill / "assets/track-template.html").read_text(encoding="utf-8")), encoding="utf-8")
        run("node", ROOT / "tests/board-runtime.mjs", player)
        run("node", ROOT / "board/scripts/make-board.mjs", "--check", ROOT / "Example/board.json", player)
        player.replace(CACHE / "player.html")
        print("Track board updated from", SOURCE, rev)


def update():
    try:
        refresh()
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        print("Track board update unavailable. Keeping the last working or bundled player.", error)


if __name__ == "__main__":
    update()
