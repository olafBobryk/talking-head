# Talking Head

![Editing workflow with separate approval for the opening and full preview](workflow.svg)

Turn raw talking-head recordings into an edit you can review with your agent. Choose clean cuts or give the agent creative control. Check the first few seconds before it spends time on the rest.

## Instant Setup

**First time** · Paste this into your agent.

```text
Set up https://github.com/olafBobryk/talking-head so I can edit talking-head videos and reuse the same project for future recordings. Keep my existing work untouched and my footage private.

First check your tools, permissions and access to the computer where I’ll edit. If you need a different environment or permission, tell me what and why in one line. Otherwise start now. Read AGENTS.md and SKILL.md, adapt setup to my system and do as much as you can yourself.

Explain my editing options and ask which defaults to save. Generate the project map, play the sample trackboard, add a marker and undo it. Show me what passed, what’s unavailable and how to start my next video.

Ask before installing software, deleting anything, accepting security warnings, spending money, changing account settings or sharing anything. If only I can do a step, give me that step and wait. If blocked, show the error and what you tried.
```

**Already cloned** · Open the project folder and paste this.

> Set up this copy of Talking Head. Follow AGENTS.md, keep my existing work intact, check the tools and show me the sample board and project map. Explain what you verified and what still needs my attention.

**Continue an existing video** · Open a fresh conversation in the same project.

> Show me the latest preview and decisions for the video I was working on. Tell me what needs my input before you continue.

Use an agent with project file and command access. Browser access lets it verify playback. Ask your agent to run `bootstrap.py` with Python 3 once the core tools are available. On macOS, `bash setup.sh` can also install missing dependencies. Setup and each new video fetch the latest [track-board](https://skills.sh/olafbobryk/skills/track-board) player from [Olaf’s public skills](https://github.com/olafBobryk/skills/tree/main/track-board) through the skills.sh CLI. The download runs in a temporary project with CLI telemetry disabled. Talking Head keeps its own generator for marker-only reviews, removes external fonts and keeps feedback local. If an update fails validation or the network is down, the last working or bundled player stays available. Existing boards keep their original playback code. Run `python3 engine/refresh_board.py` to refresh manually.

The first download needs internet. Keep the originals in place through export.

Open [the sample trackboard](Example/index.html) locally after cloning. It uses synthetic speech and a test pattern.

## How It Works

Open a new conversation **in this same project** and say “I’m making a video. My clips are in Downloads.” Add a script if you have one. Point to the exact files if other recordings are mixed in.

- **Clean cut** keeps your picture and voice. The editor looks for complete lines delivered to camera. Choose your pace and which pauses to keep.
- **Free range** gives your agent creative control over the visuals. You still approve the opening and the full edit.
- **My style** is a personal setup service. [DM Olaf on Instagram](https://www.instagram.com/olaf.bobryk/) for reference analysis, an interview, personalised checks or custom cutting logic.

## Review and finish

Watch the opening. Click the picture to leave a marker. Copy your notes into the conversation and say what to change. You can scrub, use arrow keys to step frames, or try alternate takes when offered. Previewing a deletion leaves the actual recording intact.

Approve the opening to start the rest. The full preview is a lighter review copy. Approve it separately for the **master**, the final high-quality video rendered from the originals. Check the master before posting. Tell the agent whether to remember any changes.

Open Map.html after setup to find the current step and earlier rounds. Each video has its own folder under videos. The timeline is the list of source ranges used in the edit. Your agent can explain any term.

## Boundaries

English speech by default. Local media processing, with the usual access of your chosen agent to files you give it. Keep this project private after setup. Share a fresh copy without your footage or settings. The editor never posts or sends a DM.

This is an agent-driven editor. The agent chooses takes, interprets feedback and designs Free range visuals. Commands and file formats are in [the workflow](SKILL.md). The core editor uses Python 3.9+, NumPy, Node 22+, FFmpeg and ffprobe. Use the Python entry point on systems without a POSIX shell. macOS and Linux have been tested to different extents. Native Windows remains unverified. Local transcription needs whisper-cli and a model. Without them, the agent needs timed notes or direct access to review speech. Automatic gaze analysis uses Apple Vision on macOS with Swift. Elsewhere, review the frames manually. For HDR recordings, HLG uses the FFmpeg lut3d filter. PQ requires zscale and tonemap. See [verification](TESTING.md).

## Docs

- [Editing workflow](SKILL.md) · Agent instructions and approval rules.
- [Testing](TESTING.md) · Try a complete edit and check the result.
- [Project map](Workflow.md) · The steps in each video.
- [Sample files](Example/) · Open index.html locally after setup.
