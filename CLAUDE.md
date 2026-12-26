# Robotz -> BBC Micro

A port of the freeware Atari ST game in `orig/robotz`. Use the `beeb-baron` skill for all 6502.

- **Start with `docs/status.md`**: where it stands, what's next, how Tom likes to work, and what's caught us out.
- **The rest**: `docs/proposal.md` (the plan, and how it works), `docs/decisions.md` (nothing is built on a PROPOSED one until
  Tom agrees it), `docs/st-original.md` (what the original does), `docs/st-rules.md` (its rules), `docs/building.md`.
- **Ask Tom before doing anything at all with a file that a person writes**: `README.md`, `docs/disk_readme.txt` (the disc's
  `README`), and any changes in the tree that you didn't make. That's not only editing them: it's adding them to a commit,
  moving, reverting or stashing them too, even if they look ready. Reading them's fine, and so is building with them. If
  something in them's wrong or out of date, tell Tom.
- **The original is the specification.** Check against it running (`tools/st.py` plays it in Hatari), on TOS 1.04 only:
  EmuTOS slows it, and once gave us a wrong figure.
- **Measure, don't recall**, and say what a number was measured on. Mark the rest as estimates.
- `make -j2 check` after any change; it takes about 10 seconds (minutes the first time). Keep checks quick: split them into runs at once.
- **Linux and macOS both** (CI only builds on Linux): POSIX sh, no BSD- or GNU-only flags, `PYTHON3` never assumed.
- 6502 is NMOS: the target is a Model B with 32K of sideways RAM. jsbeeb models: `B-DFS1.2`, `B1770`, `Master`.
- `submodules/beeb-port-kit` (skills linked into `.claude/skills`) is advice; this project's decisions come first. Its
  harnesses run on our jsbeeb with `JSBEEB_SRC=$PWD/node_modules/jsbeeb/src`. Useful and not merged there: its PRs 16 and
  12 (the original as oracle), 8 (trap BRK in tests), 6 (games that don't scroll), 4 (`label-1,X` at `&0100`), 20
  (probing sideways RAM).
