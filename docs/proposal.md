# Robotz on the BBC Micro: the proposal

A Model B with 16K of sideways RAM, the whole of the ST's 320 x 200 picture, at the ST's own speed. Numbers marked
*estimate* are arithmetic; the rest were measured on 2026-12-26, and the command that measures them is given.

## 1. The machine (decision 6, agreed)

The screen is 16,000 bytes, `&4180`-`&7FFF`. As built, with the sprites done and the game's rules still to come:

| Sideways RAM, one bank | Bytes | |
|---|---|---|
| Player and explosion, generators | 5,992 | 32 poses for the player, not the 14 this said: sideways, each has 4 steps |
| Their masks | 5,992 | whole bytes, for speed |
| Tiles | 3,136 | |
| Tables | 1,200 | |
| **Free** | **64** | |

| Main RAM, `&0E00`-`&417F` | Bytes | |
|---|---|---|
| Code: levels, sprites, interrupts | 3,600 | |
| A stand-in for the game (`src/demo.6502`) | 1,000 | goes when the rules are ported |
| 42 level maps, the 7 kinds of robot, the status bar, all packed | 6,300 | |
| **Free** | **2,200** | |

So 3.2K is left for the rules, sound and the rest, which will want more: *estimate* 6K. The rest can come from a second
bank, which decision 6 allows, or from this one by packing the masks 2 to a byte, which would slow the sprites. **Not
needed yet**: the rules (layers 3 and 4) come first, and will show how much.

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

## 4. Sound (decision 10)

The ST has 28.9K of samples at 4.8 kHz. Playing them here would take a second bank and *estimate* a fifth of the
processor. Instead each of the 10 becomes an effect on the sound chip, matched to a recording of the ST's and judged by
ear from a test disc.

## 5. The rest (decisions 11 and 12)

- **Controls**: the ST's is a joystick, 8 ways and fire. Keys Z, X, : and /, RETURN to fire; an analogue joystick too.
- **From disc**: the title, credits and high score pictures, when they're shown. Every level is in memory.
- **As the original**: 42 levels, then round again; its rules, timings and scores, and its cheat.

## 6. The order of work

One layer at a time, each on the screen and checked before the next.

| | Layer | Done when |
|---|---|---|
| 0 | Tools, the original's data, checks | **done**: `make check` |
| 1 | Any level on the screen, both palettes, from sideways RAM | **done**: all 42 match the converted pictures byte for byte |
| 2 | Sprites: one, then the busiest pass there is | **done**: no flicker, no tearing, 50 a second (section 2) |
| 3 | The player: keys, walking, walls | the same keys give the same path as the ST |
| 4 | Robots, shots, generators, exits | the same state as the ST's, pass by pass |
| 5 | Title, status bar, high scores, game over | |
| 6 | Sound | |
| 7 | Real machines, release | |

Layers 3 and 4 are checked against the original itself: the same keys and random numbers given to both, and their
variables compared every pass.

## 7. What isn't known

- Whether the rules and sound fit in 12,000 cycles, and in the memory left.
- Whether the sprites are as steady on a real machine: that's only been checked in jsbeeb.
- How it looks on a real monitor: blue on black especially, so the viewer is worth trying on one.
- Whether any of this builds on Linux: nothing has been run there yet (`docs/building.md`).
