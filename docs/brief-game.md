# Brief: the rest of the game

Started 2026-12-26, with Tom away for a few hours, from the demo Tom had last seen (this branch's first commit). Tom agreed
everything in `docs/decisions.md` up to 15, and commits to this branch, `port`, one a finished piece. **Nothing is pushed.**

| Step | What | Proof |
|---|---|---|
| 1 | Read all of the ST's game code | `docs/st-rules.md` |
| 2 | The player: keys, walking, walls, firing, dying | state against the ST's, pass by pass |
| 3 | Robots, shots, generators, exits | likewise, with the ST's random numbers |
| 4 | Status bar, lives, time, score, levels in turn, title pictures, high scores, the cheat | likewise, and pictures |
| 5 | Sound effects: a first draft | pitch and length against the samples |
| 6 | Report | `docs/report-game-2026-12-26.md` |

What isn't settled is taken, the easiest to undo, and marked TAKEN in `docs/decisions.md`.

**Resume point**: step 5. Steps 1 to 4 are done: `src/rules.6502` and `make allrules`, `src/front.6502` and `make check-front`.
