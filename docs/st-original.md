# The ST original

`orig/robotz/ROBOTZ.TOS` is a packed program. `tools/st_unpack.py` runs its unpacker on an emulated 68000 and keeps what
it makes. Addresses here are for a program loaded at `&10100`; TOS 1.04 in Hatari loads it at `&F196`.

**Checked against the running game** (`make check-st`, TOS 1.04): the unpacked graphics, maps and sound are byte for byte
what's in the ST's memory, and all 42 levels decode to the picture the ST draws.

**Use TOS 1.04, not EmuTOS**: EmuTOS slows the game (level 28 averaged 34 passes a second there, 50 here).

The rules of play are in `docs/st-rules.md`.

## How it runs

- 10.8K of hand-written 68000. No operating system but XBIOS for vsync, random numbers and the joystick's packets.
- One pass moves everything once, then waits for vsync. **50 passes a second on every level but 42**, which averages 44
  (`make speed`, the player standing still; 4 levels kill the player in under a second, at 50 till then).
- Two screens, flipped, and a third with the background alone. Each pass puts back what was under all 23 sprites, then
  draws them.
- The palette changes at line 192: the field has one, the status bar another.

## What moves in a pass

| What | How many | Step | Drawn at |
|---|---|---|---|
| Player | 1 | 1 pixel | every 2 pixels across, every line down |
| Robots | up to 7, but **one walks at a time**, a 16-pixel cell at a go | 2 pixels | every 4 pixels across |
| Shots | **the player's, 1**; with the robots', up to 8 | 2 pixels | every 2 pixels across |
| Generators | up to 3 | still: a new frame every 2 passes, up and down over 25 with a rest at the bottom | cells |
| Robots waiting | | still: a new frame every 4 passes, all together | cells |
| Explosion | 1 | still | |

A MODE 1 byte is 4 pixels, so robots, generators and explosions need no shifted copies, and the player needs 2.

The player has 32 poses: 4 steps by its line going up, 4 going down, and 4 by its place across for each of the 6 ways that
go sideways. A shot is 2 pixels square. They're drawn in the table's order, the last on top: the player, robots, shots,
generators, then the explosion. (Figures from the sprite table, recorded every pass by `tools/scenes.py`.)

## Where things are

| Address | What |
|---|---|
| `&10100`-`&12C43` | code |
| `&12CA0`.. | variables; the 23 sprites from `&12DA0`, 24 bytes each: player, 10 robots, 8 shots (`&12EA8`), 3 generators (`&12F68`), explosion |
| `&13016`, `&13036`, `&13056` | palettes: title, field, status bar |
| `&13284` | 42 levels of 20 x 12 tiles, a byte each. 40-53 can be walked on; 0 too |
| `&15AD2` | 7 words a level: robots, their kind, delay between moves, delay between shots, hits to kill, generators, hits to destroy one |
| `&15D1E` | where the player starts; `&15E62` the exit's two cells |
| `&168B6` | tiles, 20 across a 320-pixel sheet: 49 used, 46 of them different |
| `&186B6`-`&249B5` | sprites (`tools/stgfx.py` has each kind's) |
| `&249B6`-`&271F5` | fonts and the status bar |
| `&271F6`, `&2EEF6`, `&34CB6`, `&36336` | title picture, credits, high scores' two parts |
| `&36E76`-`&3DF87` | 10 sounds, 28.9K: 8-bit samples at 4.8 kHz, played on the sound chip's volumes |

**Each level has one kind of robot**, the 7 kinds in turn: grey, green, red, grey, green, red, near-black.

**The player has one shot in the air at a time.** Firing sets `&12D50`, and only that shot hitting something clears it, or
a new start. Holding fire down on levels 1 and 3 for 200 passes never put up a second. Robots share one countdown, reset to the
level's delay: 60 passes on level 1, down to 5 on level 42.

**A fault to keep in mind**: the count of shots in the air (`&12CF6`) goes down more often than up, so its limit of 6 never
applies. The 8 sprites are the real limit.
