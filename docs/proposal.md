# Robotz on the BBC Micro: the proposal

A Model B with 32K of sideways RAM, the whole of the ST's 320 x 200 picture, at the ST's own speed. Numbers marked
*estimate* are arithmetic; the rest were measured on 2026-12-26, and the command that measures them is given.

## 1. The machine (decision 6, agreed)

The screen is 16,000 bytes, `&4180`-`&7FFF`. As built, with everything in:

| Sideways RAM | Bytes | |
|---|---|---|
| **Bank 1**: sprites and their masks | 11,984 | 32 poses for the player: sideways, each has 4 steps. The masks are whole bytes, for speed |
| Tiles, and tables | 4,400 | |
| Free | 0 | |
| **Bank 2**: the rules, status bar, titles and high scores | 11,136 | 6.2K of that is the titles' pictures, packed, and letters |
| **Free** | **1,664** | and 3,584 more that only the loading uses, but for 180 or so that have the version |

| Main RAM, `&0E00`-`&417F` | Bytes | |
|---|---|---|
| Code: levels, sprites, interrupts, the main loop, and the sounds | 5,900 | the sounds are here for the interrupt |
| 42 level maps, the 7 kinds of robot, the status bar, all packed | 6,300 | |
| **Free** | **547** | and 384 more, likewise |

**Loading** (decision 28): `!BOOT` is 3K, and has the first title page in it, so that's up a third of a second after it starts.
The rest comes in below the screen while the disc system's still using `&0E00`-`&18FF`: ART, CODE and LOW are packed, and go
through a 9,984-byte buffer into the two banks, and MAIN goes straight to where it runs. LOW is the lowest 2.9K of main RAM's code,
which waits in the second bank until the disc's done with. If memory's short, LOW's place there (`LowOrg`) and the
loader's under the screen (`LoaderOrg`) are the first to look at, in `src/constants.6502`.

## 2. The display, and speed (decisions 7 and 8, agreed)

The ST redraws every sprite on a hidden screen. There's no room for a second one here, and no need: robots walk one at a
time, so little changes in a pass. Each thing that moved is put together off the screen, from its tiles and all that's over
it, then copied up in one go. Nothing is ever seen half erased.

**It holds, at 50 a second, for everything**: `make check` and `make busiest`, on a Model B and a Master in jsbeeb. After
every pass the screen's bytes are compared with what they should be, and then every pixel of the field as the beam showed it.

| | Cycles of drawing in a pass: mean | Most |
|---|---|---|
| The ST's own play, recorded on 5 levels, 1,320 passes | 4,400-5,600 | 26,536 |
| 120 made-up scenes with more in them than any level has, 18,000 passes | up to 17,700 | 27,841 |
| A frame | | 39,936 |

So the game's rules, sound and interrupts have 12,000 cycles in the worst pass, and over 30,000 in most.

Drawing starts when the beam leaves the field, and has 15,360 cycles until it's back at the top. What moves goes first, and
is never put off. **What doesn't move can be**: a waiting robot's or generator's next picture, or an explosion's, or one
that comes or goes, is left for the next pass if the beam would catch it, a shot is over it, or 28,000 cycles are up. After 8
passes it's drawn whatever the time. In the ST's own play the longest was put off 6 passes, an eighth of a second, and in
the made-up scenes 17. Those scenes also had 2 fields where something showed a field late, and 4 explosions that were over
before they were drawn; the ST's play had neither.

## 3. The palette (decision 9, agreed)

![Every option beside the ST's](img/palettes.png)

`build/viewer.ssd` shows G, F and H on a BBC: SHIFT+BREAK, then any key for the next. Each has levels 1, 2, 3 and 7, one
for each colour of robot on the ST. The status bar has its own four colours, as on the ST.

| | Field | For | Against |
|---|---|---|---|
| E | black, blue, red, cyan | Tom's idea. Generators are always red, and the player's face is too; one palette for every level | No white, no green; the floor's shadows go; the near-black robots are sparse |
| F | as E | Tom likes it. The shadows stay, so the walls stand up | Half the floor's pixels are blue, alternately: the busiest pattern there is |
| **G** | as E | As F, but a quarter of the floor is blue: calmer and darker, and sprites stand out more | The shadows are fainter than F's |
| H | as E | As F, but three quarters is blue: the strongest shadows and the crispest tiles | The near-black robots, dark blue here, sink into it |
| A | black, blue, white + one | Sprites stand out; each kind of robot has its colour | Generators change colour with the level: Tom isn't sure about that |
| B | as A | The shadows stay | As A, and a busy floor |
| C | black, blue, cyan, white | | Every robot looks alike, and generators aren't red |
| D | black, red, cyan, white | Generators are always red | Doesn't look right (Tom); the walls glare |

**Tom chose G.** E to H share a palette and every sprite, and differ only in the tiles, so changing between them later
costs nothing. In G the tiles' pale edges are solid blue, since black ones vanish; in G and H a dot that would touch a line
of its own colour is left out, which keeps the lines clean.

In all four, robots still differ by level with no change of palette. Each of the 7 kinds has pictures of its own, so each is
converted its own way: cyan for the ST's grey, cyan shading to blue for its green, red, and dark blue for its near-black.

## 4. Sound (decisions 10 and 21)

The ST has 28.9K of samples at 4.8 kHz. Playing them here would take a bank and *estimate* a fifth of the processor. Instead
each of the 10 is fitted to the sound chip, a fiftieth of a second at a time, by `tools/sounds.py`: 1,575 bytes. They
sound good on a Master (Tom), and haven't been heard beside the ST's yet. This records each of the ST's and then ours:
`.venv/bin/python tools/sounds.py build/sounds.wav`.

## 5. The rest (decisions 11, 12, 18, 19, 23 and 27 to 29)

- **Controls**: the ST's is a joystick, 8 ways and fire. Keys Z, X, : and /, RETURN to fire; an analogue joystick too. ESCAPE
  gives up, and P pauses. A high score's name is typed. V shows the
  version, on the titles.
- **Nothing's loaded** once it runs: the levels, title, credits and high score pictures are all in memory.
- **As the original**: 42 levels, then round again; its rules, timings and scores, and its cheat.

## 6. The order of work

One layer at a time, each on the screen and checked before the next.

| | Layer | Done when |
|---|---|---|
| 0 | Tools, the original's data, checks | **done**: `make check` |
| 1 | Any level on the screen, both palettes, from sideways RAM | **done**: all 42 match the converted pictures byte for byte |
| 2 | Sprites: one, then the busiest pass there is | **done**: no flicker, no tearing, 50 a second (section 2) |
| 3 | The player: keys, walking, walls | **done**: the same state as the ST's after every pass (`make allrules`) |
| 4 | Robots, shots, generators, exits | **done**, likewise |
| 5 | Title, status bar, high scores, game over | **done**: `make check-front` |
| 6 | Sound | **done**: `make check-sound`, and it sounds good to Tom, though not yet beside the ST's |
| 7 | Real machines, release | a Master 128 plays it well, and its titles and high scores look good there (Tom, 2026-12-26); a Model B's to try |

Layers 3 and 4 are checked against the original itself: the same keys and random numbers given to both, and their
variables compared every pass.

## 7. What isn't known

- Whether the sprites are as steady on a real Model B: that's only been checked in jsbeeb.
- Whether any of this builds on Linux: nothing has been run there yet (`docs/building.md`).
