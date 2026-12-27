# Talking Head

Keep this folder as your video project. Open it in Claude Code or Codex on a Mac. Start a conversation here and paste this message.

> Set up this folder as my video editing project. Read AGENTS.md and follow the video skill. Check my computer, guide me through setup and ask one question at a time. Show me how to make my first video and explain what happens behind the scenes.

Setup can require Apple's developer tools, Homebrew, a local English speech model and permission to install software. Your agent can explain any step. The first download needs internet. Keep the originals in place through export.

Try [the sample trackboard](Example/index.html) before setup. It uses synthetic speech and a test pattern.

## Make a video

Open a new conversation **in this same project** and say “I’m making a video. My clips are in Downloads.” Add a script if you have one. Point to the exact files if other recordings are mixed in.

- **Clean cut** keeps your picture and voice. The editor looks for complete lines delivered to camera. Choose your pace and which pauses to keep.
- **Free range** gives your agent creative control over the visuals. You still approve the opening and the full edit.
- **My style** is a personal setup service. [DM Olaf on Instagram](https://www.instagram.com/olaf.bobryk/) for reference analysis, an interview, personalised checks or custom cutting logic.

## Review and finish

Watch the opening. Click the picture to leave a marker. Copy your notes into the conversation and say what to change. You can scrub, use arrow keys to step frames, or try alternate takes when offered. Previewing a deletion leaves the actual recording intact.

Approve the opening to start the rest. The full preview is a lighter review copy. Approve it separately for the **master**, the final high-quality video rendered from the originals. Check the master before posting. Tell the agent whether to remember any changes.

Open Map.html after setup to find the current step and earlier rounds. Each video has its own folder under videos. The timeline is the list of source ranges used in the edit. Your agent can explain any term.

## Scope of this build

Mac first. English speech by default. Local media processing, with the usual access of your chosen agent to files you give it. Keep this project private after setup. Share a fresh copy without your footage or settings. The editor never posts or sends a DM.

This is an agent-driven editor. The agent chooses takes, interprets feedback and designs Free range visuals. Commands and file formats are in [the workflow](SKILL.md). The tools can also run on Linux with Python 3.9+, NumPy, Node 22+, FFmpeg and ffprobe. Local transcription needs whisper-cli and a model. Without them, the agent needs timed notes or direct access to review speech. Apple gaze analysis requires macOS and Swift. See [verification](TESTING.md).
