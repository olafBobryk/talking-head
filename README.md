# Talking Head

![Editing workflow with separate approval for the opening and full preview](workflow.svg)

Turn raw talking-head recordings into an edit you can review with your agent. Choose clean cuts or give the agent creative control. Check the first few seconds before it spends time on the rest.

## Instant Setup

**First-time bootstrap** · Paste this into an agent that can work on your Mac.

```text
I want to edit talking-head videos on my Mac. Set up a fresh, reusable project from https://github.com/olafBobryk/talking-head. Keep any earlier setup and recordings untouched.

Explain my editing options and ask which defaults to save. Show me it works by checking the local tools, generating the project map and opening the sample trackboard. Verify playback and that you can add and undo a marker. Tell me what you actually tested, where to return for my next video and what to say to start it.

First check whether you can work directly on my Mac. If switching environments or granting access would help, tell me what and why in one line. Otherwise start now. Follow the project instructions, explain things plainly and do everything you can yourself. If only I can do something, give me that one step and wait. Ask before installing software, accepting security warnings, deleting anything, spending money, changing account settings or sharing anything. If blocked, show the exact error and what you tried.
```

**Already cloned** · Open the project folder and paste this.

> Set up this copy of Talking Head. Follow AGENTS.md, keep my existing work intact, check the tools and show me the sample board and project map. Explain what you verified and what still needs my attention.

**Continue an existing video** · Open a fresh conversation in the same project.

> Show me the latest preview and decisions for the video I was working on. Tell me what needs my input before you continue.

Setup can require Apple's developer tools, Homebrew, a local English speech model and permission to install software. Your agent can explain any step. Setup and each new video fetch the latest [track-board](https://skills.sh/olafbobryk/skills/track-board) player from [Olaf’s public skills](https://github.com/olafBobryk/skills/tree/main/track-board) through the skills.sh CLI. The download runs in a temporary project with CLI telemetry disabled. Talking Head keeps its own generator for marker-only reviews, removes external fonts and keeps feedback local. If an update fails validation or the network is down, the last working or bundled player stays available. Existing boards keep their original playback code. Run `python3 engine/refresh_board.py` to refresh manually.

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

Mac first. English speech by default. Local media processing, with the usual access of your chosen agent to files you give it. Keep this project private after setup. Share a fresh copy without your footage or settings. The editor never posts or sends a DM.

This is an agent-driven editor. The agent chooses takes, interprets feedback and designs Free range visuals. Commands and file formats are in [the workflow](SKILL.md). The tools can also run on Linux with Python 3.9+, NumPy, Node 22+, FFmpeg and ffprobe. Local transcription needs whisper-cli and a model. Without them, the agent needs timed notes or direct access to review speech. Apple gaze analysis requires macOS and Swift. For HDR recordings, HLG uses the FFmpeg lut3d filter. PQ requires zscale and tonemap. See [verification](TESTING.md).

## Docs

- [Editing workflow](SKILL.md) · Agent instructions and approval rules.
- [Testing](TESTING.md) · Try a complete edit and check the result.
- [Project map](Workflow.md) · The steps in each video.
- [Sample files](Example/) · Open index.html locally after setup.
