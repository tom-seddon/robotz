# Where it stands: start here

2026-12-26. **The game's complete**: every level, the ST's rules, titles, high scores, sound, keys and an
analogue joystick, at 50 passes a second. `make check` passes all of its 38 checks on macOS; on Linux, all there were at `9d6ae6d`.

| Where | State |
|---|---|
| A real Master 128 | Tom has played it: plays well, sounds good, and the titles and high scores look good. The title page while it loads looks good to Tom too (`bf785d5`). Not yet heard of: pausing (P), and the version (V) |
| A real Model B, the target | **not tried**. It needs 32K of sideways RAM |
| jsbeeb: B with either DFS, Master | every check |
| b2, b-em | not tried |
| Building and checking on macOS (ARM) | works, from a fresh copy too |
| GitHub's CI, on Linux | builds and releases the disc at each push to `ci-build`, and only there; has made one release, as a test |
| Building and checking on Linux (x86-64) | works, from a fresh copy too, with the same discs as macOS |

It's at https://github.com/tom-seddon/robotz, which is public. Work starts from `main`. `ci-build` is only for making
releases, and is only ever fast-forwarded to `main`.

## What's next

1. **A real Model B** (Tom). Look for flicker on busy levels, and at the palette change above the status bar.
2. **The sounds beside the ST's** (Tom), not yet done: `.venv/bin/python tools/sounds.py build/sounds.wav` has each of the
   ST's and then ours.
3. Tom's word on what's still TAKEN in `docs/decisions.md` (16, 17, 20 to 22, and parts of 18, 23 and 27 to 29). Tom's been told of
   them all and hasn't objected.
4. A README for the release's zip (Tom), which `tools/release.py` will need to put in.
5. A real release, when Tom asks: the CI part of `docs/building.md` says how.

## Working with Tom

- **Commit to a branch as pieces are finished. Don't push, merge or publish until Tom asks.**
- How things look and sound is Tom's choice. Show mock-ups beside the ST's and what's there now, with one recommended, and
  change the game once Tom's picked. Tom then judges on the real Master, which has changed minds: the title's robot was better
  dithered, though lettering and lines are better solid (decision 19).
- Something that isn't settled: take what's easiest to undo, and mark it TAKEN in `docs/decisions.md`.
- Say what was measured, on what, and what wasn't tried. "Works in jsbeeb" isn't "works".

## Finding your way

The first line of every file in `src/` and `tools/` says what it's for. `src/robotz.6502` has them in order, and
`src/memory.6502` has the memory map; `docs/proposal.md` says how it works and how much memory's free.

- `node tools/shots.mjs` takes pictures of the loading, title, credits, high scores and first level, from the disc.
- `.venv/bin/python tools/titles.py build/titles.png` draws the titles beside the ST's, without building anything.

## Things that have caught us out

- **jsbeeb's memory at the end of a frame can be halfway through a redraw.** To test what's drawn, look when the program
  gets to a routine (`debugInstruction`), as `tools/front_check.mjs` does, or at the picture.
- jsbeeb starts with its RAM clear. A real machine doesn't, so anything that must be 0 has to be set.
- A key that a check lets go and presses again within a frame was never let go, as far as the game can tell.
- `process.exit` in Node loses what's left of a long `console.log` to a pipe: print little.
- Labels inside braces are `routine.label`, in Baron and in `build/robotz.json` alike.
- `STX` and `STA` don't set the flags.
- The sound chip needs port A as outputs (`&FE43` = `&FF`) and the keyboard's latch at `&0B`; put both back after, or no key
  reads (`src/chip.6502`).
- The joystick's ADC takes 4 ms a reading, so each axis is asked for well before it's read: across after down's read, and
  down in `wait_frame`. Waiting twice without a `read_joystick` between swaps them. It's at `&FEC0` on a B and
  `&FE18` on a Master: `src/entry.6502` changes the code to suit, after the code's been copied into place.
- Before the game's loaded, other ROMs run at its banks' addresses, so a check that waits for one sees them too: use
  `onceLoaded` in `tools/jsbeeb.mjs`.
- The original only on TOS 1.04: EmuTOS slows it, and gave a wrong figure once.
