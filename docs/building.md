# Building and checking

```
git submodule update --init --recursive
make                      # build/robotz.ssd, the game so far, and build/viewer.ssd, the palette viewer
make tools                # Baron, Hatari, the Python packages and jsbeeb: make asks for each as it's needed anyway
make -j2 check            # the original against our reading of it (Hatari), and the discs (jsbeeb): about 8 seconds
make allrules             # 126 of the ST's games compared with ours, where check has 42, and 4 with Hatari: 35 seconds
.venv/bin/python tools/titles.py build/titles.png    # the titles, the ST's beside ours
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
or start the game with an analogue joystick's button to play with that. ESCAPE gives up. For a high score,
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

The build is meant for both, and for GitHub's CI in the end. **It hasn't been run on Linux yet.** What's been checked, on
a Mac: every pinned Python package has x86-64 and ARM Linux wheels for 3.12 and 3.14, the npm lockfile has the Linux
packages, `tools/hatari.sh` runs under dash, and a fresh copy builds the same disc byte for byte.
Keep to it: POSIX sh in scripts, no BSD- or GNU-only flags, names in the case they have on disc.
