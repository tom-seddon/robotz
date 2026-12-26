# Building and checking

```
git submodule update --init --recursive
make                      # build/robotz.ssd, the game, and build/viewer.ssd, the palette viewer
make release              # the game's disc in a zip in dist/, named by its commit
make tools                # Baron, Hatari, the Python packages and jsbeeb: make asks for each as it's needed anyway
make -j2 check            # the original against our reading of it (Hatari), and the discs (jsbeeb): about 10 seconds, but minutes the first time
make expected             # note what the discs came out as, for another machine to compare
make allrules             # 126 of the ST's games compared with ours, where check has 42, and 4 with Hatari: 35 seconds
make busiest              # 120 more scenes with all there can be at once, for work on the sprites: about 15 seconds
```

GNU make 3.81 (macOS's own) or later.

**Python** has to be 3.12 or later, and make says so if it isn't. `python3` is, on Ubuntu 24.04 or later. On macOS it's
probably Apple's 3.9, so name another, on the command line (`make PYTHON3=/opt/local/bin/python3.14`), in the
environment, or once and for all in `local.mk`, which git ignores:

```
PYTHON3 ?= /opt/local/bin/python3.14
```

| Needs | For | Linux (apt) | macOS |
|---|---|---|---|
| a C compiler, CMake 3.21, Ninja | Baron, Hatari | `build-essential cmake ninja-build` | Xcode's tools; MacPorts or Homebrew |
| Python 3.12 with venv | everything | `python3 python3-venv` | MacPorts or Homebrew |
| SDL2 and zlib's headers, Perl | Hatari | `libsdl2-dev zlib1g-dev perl` | MacPorts or Homebrew for SDL2 |
| Node 24.15 | jsbeeb | not in Ubuntu 24.04's: nodesource, or CI's setup-node | MacPorts or Homebrew |

`build/robotz.ssd` starts with SHIFT+BREAK and needs 32K of sideways RAM, in any two banks. Z X : / walk and RETURN fires,
or start the game with an analogue joystick's button to play with that. ESCAPE gives up. P pauses, and
P again carries on. V, on the titles, shows which commit it was built from. For a high score,
type up to three letters: DELETE takes the last back, and RETURN ends it.

**The disc needs neither Hatari nor Node**: the original's data comes from unpacking `ROBOTZ.TOS` in Unicorn. Those two
are for the checks.

## What's pinned, and where

| What | Version | Pinned by |
|---|---|---|
| Baron | 0.6.0 + 2 commits | the submodule `submodules/baron` |
| Hatari | 2.6.1 | the submodule `submodules/hatari` |
| TOS | 1.04 UK | `orig/tos104uk-english-06-04-1989.img` |
| jsbeeb, jsbeeb-mcp | 3.6.0, 4.11.1 (the latest on 2026-12-26) | `package-lock.json`, installed by `npm ci` |
| Python packages | | `requirements.txt` |

`.mcp.json` runs the jsbeeb-mcp in `node_modules`, so an agent's emulator is the one the checks use: `make npm` before
connecting. To move jsbeeb, change `package.json`, run `npm install`, run the checks, and commit both files.

Hatari is built without its macOS app, which needs a desktop session and so can't run over SSH. `HATARI`, `TOS` and
`BARON` name others.

## Linux

**It works on Linux**: on 2026-12-26, on Ubuntu 24.04 (x86-64, gcc 13.3, Python 3.12.3, Node 24.23), from a fresh clone
too. Every hash is the same as an ARM Mac's, and `check`, `allrules` and `busiest` all pass. Nothing in it needed
changing but the checks' time limits. GitHub's runners make the same disc. Not tried: Debian, ARM Linux, or clang.

### The first run

On Ubuntu 24.04 or Debian 13, with Node 24.15 or later from nodesource, nvm or the like (`node --version`):

```
sudo apt install build-essential cmake ninja-build python3 python3-venv libsdl2-dev zlib1g-dev perl
git submodule update --init --recursive
make -j4 all build/plain.ssd                  # the discs: no Hatari or Node needed
shasum -a 256 -c docs/expected.sha256         # what an ARM Mac made
make tools
make -j3 check                                # 38 lines that start "ok", none "WRONG", and it ends without an error
shasum -a 256 -c docs/expected-checks.sha256  # what the checks were made from
make allrules busiest
```

`make -j` mixes the checks' output, so count the lines: `make -j3 check | grep -c '^ok'`. Then try a second `make`, which should
make nothing but ask Ninja, and a fresh clone.

### If something's different

- **A hash**: `docs/expected.sha256` has every file the disc's made from, so the first that's wrong says which tool to look at;
  `tools/export.py` makes them all. The likeliest is `sounds.6502`, the only one worked out in floating point. It shouldn't be:
  its inputs were changed at random by up to a millionth, far more than one processor's rounding differs from another's, and
  the same 305 frames came out. If that's all that's different, the disc still works, and `make check-sound` should pass.
- **The game's disc says which commit it's from**, so every commit's is different, and it isn't in the list. `build/plain.ssd` is: it's
  the same but for that.
- **The hashes are for the commit that last changed those files.** Anything that changes the game changes them: `make expected`
  notes them again. They're how Linux's discs are compared with macOS's: CI only has Linux.
- **Hatari**: built without a desktop (`SDL_VIDEODRIVER=dummy`), and driven by its debugger's scripts from `tools/st.py`. CMake
  uses other libraries it finds, such as readline, PNG, PortMidi and udev; none is needed.
- **Slow or few cores**: `make -j3 check` can have 26 jsbeeb runs going at once. Each has 10 minutes (`Limit` in
  `tools/jsbeeb.mjs`), only to end one that's stuck, and says so if it's stopped. It was 100 seconds, which failed on 4 CPUs.
  Hatari's is in `tools/st.py`.
- Keep to POSIX sh in scripts, no BSD- or GNU-only flags, and both systems: run the checks on macOS again after a change, or say
  that it's needed.

### CI

**A push to the branch `ci-build` builds the game's disc and makes a release of it**, whatever's changed, and no other push starts
anything (decision 26): `git push origin main:ci-build`, when Tom asks for one. `.github/workflows/build.yml` does it, on Ubuntu
24.04. **It doesn't run the checks** (decision 24): run `make -j2 check` before pushing. So it needs no Hatari or Node, and
fetches only the two submodules that the disc does.

The zip and the disc in it are named by their commit, `robotz-YYYYMMDD-HHMM-xxxxx`: the time in UTC, then 5 digits of the hash
(decision 25). `make release` (`tools/release.py`) makes the same here, in `dist/`, with an `m` on the end if the tree has changes.

The release's page has a link to play it in jsbeeb. That reads the disc from the branch `discs`, which only CI writes to
(`tools/discs_branch.sh`): `robotz.ssd` there is the latest, and each release has one by its name (decision 32). It shares no history
with `main`, and is never merged. Discs stay there for good, even if the release is deleted.

It takes about 20 seconds, and its zips are the same as those made here, byte for byte. The first release, on 2026-12-26, was only
a test: Tom's removing it, but its tag, `robotz-20261226-1742-63ac3`, stays. The repository's public, so its logs, artifacts and
releases can be seen by anybody.

From nothing, the checks took 9 minutes on those 4 CPUs, most of it building Hatari and making the games they play.
