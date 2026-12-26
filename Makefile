# Robotz for the BBC Micro. docs/building.md says what this needs, on Linux and macOS.
#
#   make             the game, build/robotz.ssd, and the palette viewer, build/viewer.ssd
#   make release     the game's disc in a zip, named by its commit: dist/robotz-YYYYMMDD-HHMM-xxxxx.zip
#   make tools       everything the build and the checks run: Baron, Hatari, the Python packages, jsbeeb
#   make check       every check: check-st (the original, in Hatari) and check-beeb (the discs, in jsbeeb)
#   make allrules    all 126 of the ST's games compared with ours, where check has 42: for work on the rules
#   make busiest     120 made-up scenes with all there can be at once: longer than check's 3, for work on the sprites
#   make expected    note what the discs, and what the checks use, came out as: docs/expected*.sha256
#   make clean       remove build/ but Baron and Hatari; make distclean removes those, .venv and node_modules too
#
# GNU make 3.81 (macOS's own) or later. Settings, on the command line, in the environment, or in local.mk (yours
# alone: git ignores it):
#
#   PYTHON3   Python 3.12 or later. python3 is, on a recent Linux; on macOS name one: /opt/local/bin/python3.14
#   BARON, HATARI   others to run instead of building the submodules'

-include local.mk
PYTHON3 ?= python3

UNAME := $(shell uname -s)
PY = .venv/bin/python
VENV = .venv/installed
NPM = node_modules/installed
IMAGE = build/st/image.bin

.PHONY: all release tools baron hatari venv npm viewer sheets inventory speed check check-st check-beeb check-viewer check-sprites check-rules check-front check-sound check-boot allrules busiest expected clean distclean always
.DELETE_ON_ERROR:

all: build/robotz.ssd viewer

# The tools. Baron and Hatari are submodules built here, so their versions are the commits this tree names.

tools: baron hatari venv npm

define submodule
@[ -f $(1) ] || { echo "$(1) is missing: git submodule update --init --recursive" >&2; exit 1; }
endef

ifeq ($(BARON),)
BARON = build/baron/src/baron
$(BARON): always
	$(call submodule,submodules/baron/extern/richc/CMakeLists.txt)
	@[ -f build/baron/build.ninja ] || cmake -S submodules/baron -B build/baron -G Ninja -DCMAKE_BUILD_TYPE=Release
	@cmake --build build/baron
endif
baron: $(BARON)

# Not the macOS app, which can't start without a desktop session (over SSH, or in CI); and for this machine's
# processor alone, as MacPorts' and Homebrew's SDL2 are. Neither setting does anything on Linux.
HATARIFLAGS = -DCMAKE_BUILD_TYPE=Release -DENABLE_OSX_BUNDLE=0
ifeq ($(UNAME),Darwin)
HATARIFLAGS += -DCMAKE_OSX_ARCHITECTURES=$(shell uname -m)
endif
ifeq ($(HATARI),)
HATARI = build/hatari/src/hatari
$(HATARI): always
	$(call submodule,submodules/hatari/CMakeLists.txt)
	@[ -f build/hatari/build.ninja ] || cmake -S submodules/hatari -B build/hatari -G Ninja $(HATARIFLAGS)
	@cmake --build build/hatari --target hatari
endif
hatari: $(HATARI)
export HATARI

venv: $(VENV)
$(VENV): requirements.txt
	@$(PYTHON3) -c 'import sys; v = sys.version.split()[0]; sys.exit(0 if sys.version_info >= (3, 12) else "This needs Python 3.12 or later, and $(PYTHON3) is " + v + ". Name another: make PYTHON3=/path/to/python3.14, or put PYTHON3 = that in local.mk")'
	$(PYTHON3) -m venv .venv
	.venv/bin/pip install --quiet --disable-pip-version-check -r requirements.txt
	@touch $@

# Exactly what package-lock.json says (npm ci), for the checks and for .mcp.json's server alike
npm: $(NPM)
$(NPM): package.json package-lock.json
	npm ci --no-audit --no-fund --engine-strict
	@touch $@

# The original, unpacked

$(IMAGE): tools/st_unpack.py orig/robotz/ROBOTZ.TOS | $(VENV)
	$(PY) tools/st_unpack.py $@

# The game. export.py turns the ST's data into the BBC's, all of it, whenever any of it could have changed.

GAME = build/game
$(GAME)/constants.6502: tools/export.py tools/titles.py tools/sounds.py tools/stgfx.py tools/palettes.py $(IMAGE) build/zx02 | $(VENV)
	$(PY) tools/export.py build/zx02 $(GAME)
# The disc says which commit it's from, so there's another that doesn't, build/plain.ssd, to compare with other machines'.
build/version.txt: always | $(VENV)
	@$(PY) tools/version.py $@
build/plain.ssd: $(wildcard src/*.6502) docs/disk_readme.txt $(GAME)/constants.6502 $(BARON)
	$(BARON) --opt 2 --title ROBOTZ -D 'Version="00000000-0000-00000"' -o $@ src/boot.6502 src/robotz.6502
build/robotz.ssd: $(wildcard src/*.6502) docs/disk_readme.txt $(GAME)/constants.6502 build/version.txt $(BARON)
	$(BARON) -v --opt 2 --title ROBOTZ -D "Version=\"$$(cat build/version.txt)\"" --symbols build/robotz.json -o $@ src/boot.6502 src/robotz.6502 > build/robotz.lst
	@grep -a '^Art:' build/robotz.lst

# Its disc in a zip, for giving out, named by the commit. GitHub's build runs this too.
release: build/robotz.ssd | $(VENV)
	@$(PY) tools/release.py dist

# The palette options (docs/proposal.md): a disc to see them on a BBC, and pictures of them

viewer: build/viewer.ssd
build/viewer/files.6502: tools/palettes.py tools/stgfx.py $(IMAGE) | $(VENV)
	$(PY) tools/palettes.py viewer build/viewer
build/viewer.ssd: src/viewer.6502 build/viewer/files.6502 $(BARON)
	$(BARON) -v --opt 2 --title ROBOTZ --symbols build/viewer.json -o $@ src/viewer.6502 > build/viewer.lst
sheets: tools/palettes.py tools/stgfx.py $(IMAGE) | $(VENV)
	$(PY) tools/palettes.py sheets docs/img

# What the data costs, and how fast the original runs (docs/proposal.md's numbers)

ZX02SRC = submodules/beeb-port-kit/template/tools/zx02src/src
build/zx02: $(wildcard $(ZX02SRC)/*.[ch])
	$(call submodule,$(ZX02SRC)/zx02.c)
	@mkdir -p build
	$(CC) -O2 -o $@ $(addprefix $(ZX02SRC)/,compress.c optimize.c memory.c zx02.c)
inventory: $(IMAGE) build/zx02 | $(VENV)
	$(PY) tools/inventory.py build/zx02
speed: $(IMAGE) $(HATARI) | $(VENV)
	$(PY) tools/st_speed.py

# The checks

check: check-st check-beeb
check-st: $(IMAGE) $(HATARI) | $(VENV)
	$(PY) tools/st_check.py
check-beeb: check-viewer check-sprites check-rules check-front check-sound check-boot
check-viewer: build/viewer.ssd | $(NPM)
	node tools/viewer_check.mjs
check-sprites: build/robotz.ssd $(GAME)/scenes.json | $(NPM)
	node tools/sprite_check.mjs
check-rules: build/robotz.ssd $(GAME)/rules.json | $(NPM)
	node tools/rules_check.mjs
check-front: build/robotz.ssd $(GAME)/front.json | $(NPM)
	node tools/front_check.mjs
check-boot: build/robotz.ssd $(GAME)/front.json | $(NPM)
	node tools/boot_check.mjs
check-sound: build/robotz.ssd | $(NPM)
	node tools/sound_check.mjs
allrules: build/robotz.ssd $(GAME)/rules.json $(HATARI) | $(NPM)
	ALL=1 node tools/rules_check.mjs
	$(PY) tools/st_rules.py HATARI
busiest: build/robotz.ssd $(GAME)/constants.6502 tools/scenes.py | $(NPM)
	$(PY) tools/scenes.py BUSIEST build/busiest 120 > /dev/null
	SCENES=build/busiest node tools/sprite_check.mjs

# The games it plays, on the ST's own rules
$(GAME)/rules.json: tools/st_rules.py tools/scenes.py tools/stgfx.py $(GAME)/constants.6502 $(IMAGE) | $(VENV)
	$(PY) tools/st_rules.py $@
$(GAME)/front.json: tools/st_front.py tools/st_rules.py tools/export.py tools/titles.py tools/stgfx.py $(GAME)/constants.6502 $(IMAGE) | $(VENV)
	$(PY) tools/st_front.py $@

# The scenes it plays: recorded from the ST in Hatari, and made up
$(GAME)/st.json: tools/scenes.py tools/st.py $(GAME)/constants.6502 $(IMAGE) $(HATARI) | $(VENV)
	$(PY) tools/scenes.py ST $(GAME)
$(GAME)/scenes.json: $(GAME)/st.json
	$(PY) tools/scenes.py EXPECT $(GAME) > /dev/null

# What came out, to compare on another machine: make all build/plain.ssd, then shasum -a 256 -c docs/expected.sha256
expected: all build/plain.ssd $(GAME)/scenes.json $(GAME)/rules.json $(GAME)/front.json
	shasum -a 256 $(IMAGE) $(GAME)/*.6502 $(GAME)/[!s]*.bin $(GAME)/s[!c]*.bin build/plain.ssd build/viewer.ssd > docs/expected.sha256
	shasum -a 256 $(GAME)/*.json $(GAME)/screens.bin > docs/expected-checks.sha256

clean:
	rm -rf build/st build/game build/busiest build/viewer build/viewer.* build/robotz.* build/plain.ssd build/version.txt
distclean:
	rm -rf build .venv node_modules
