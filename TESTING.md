# Try the editor

## Five-minute review of the controls

Open Example/index.html in a desktop browser. It contains a short synthetic speech edit with a test pattern. No face or personal footage is included. Play it, click the image to mark a moment, use Copy, then undo. Toggle the middle line and play again. The copy button may require clipboard permission. The example is independent of your own edits.

## First real video

1. Clone a fresh copy from GitHub. Open the entire folder in an agent and use the README setup prompt. Check the agent explains the technical steps and offers Clean cut, Free range and the Instagram referral. Choosing My style should only offer contact.
2. Choose Clean cut. Give it a copy of a raw phone take with a false start, a glance away and a deliberate pause. Keep the published version and previous edit decisions to yourself until after the test.
3. Check that the first board plays just the opening. Leave a marker, copy the notes, and request a change. The revised opening should pause again. Check both boards in Map.html.
4. Approve the revised opening. Check where each cut lands, listen for doubled words and compare the pauses with the source. The master must wait for separate approval. Inspect the final file at full resolution, including skin tones, audio sync and end frame.
5. Accept the result. Save one preference and decline another. Start a new conversation in this project with another recording and optional script. Try Free range. Check that only the approved preference carried over and the opening still waits.
6. Have a first-time creator try a pristine copy with their own clip. Give them only the README prompt. Note every point where they ask for help.

## Repeatable checks for maintainers

Run from the root with Node 22+, Python and FFmpeg available.

    node --test board/scripts/test/make-board.test.mjs
    node tests/board-runtime.mjs
    python3 tests/walkthrough.py

Use .venv/bin/python for the last command if NumPy is installed there. The walkthrough uses a temporary folder, generated footage, placeholder speech and simulated approvals. It covers both modes, reapproval, stale decisions, preview-to-master comparison, script intake, persistence and history. The runtime test uses a stub browser environment.

## Verification notes

Linux checks passed for the 29 original board tests, marker and cutdown logic, two-mode walkthrough, and a synthetic HLG opening. A separate agent in a fresh directory with an isolated home edited a synthetic spoken recording with timed notes, returned two opening rounds and a full preview, then exported a 6.93-second master. The agent used the host's existing tools. This was not a fresh Mac installation.

On an Apple silicon Mac with Homebrew, Swift, Node, FFmpeg and whisper-cli already installed, a fresh agent cloned the public repository, installed NumPy, downloaded the English model and transcribed the synthetic sample. WebKit played the board and verified marker creation and undo. Chrome also passed copy, redo, reload and cut toggling. Both synthetic walkthrough modes passed on macOS. A Mac without these prerequisites and an independent human trial remain unverified. Synthetic media cannot validate cut taste. The comparison checks sample visual similarity, not audio content. Inspect sound and color yourself before posting.

## Implementation notes

The original board template, generator, test suite, gaze checks, preview comparator, speech interval detection, HLG conversion and project index logic were reused or adapted. The local wrapper, project map view, approval state and source-range renderer are new. No private checkout is needed. The map and project preferences are regenerated locally. The saved timeline uses seconds, normalized to the first clip’s frame rate, and the master uses its display dimensions with SDR output. Preserve raw originals separately.

This release targets short talking-head videos. Board preview media must fit 15 MB per file. The editor makes a lower-bitrate board copy for larger previews. Very long clips, many simultaneous inputs, variable-rate footage or unusual codecs can require extra preparation. Free range uses filters or visual assets authored by your agent and available on your machine. Keep referenced assets stable. The agent records explicit approvals in local files. These are workflow safeguards for a trusted agent, not access controls.
