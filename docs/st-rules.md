# The ST's rules

From the code (`build/st/image.bin`, addresses for a program at `&10100`), then checked by running it. `tools/st_rules.py`
runs that same code on an emulated 68000, and `make allrules` compares it with Hatari on TOS 1.04, and the port with it.

A pass (`&109B8`) does these in order. Times are in passes, 50 a second.

1. **Time** goes down 1, from 3,000. At 0 nothing happens: there's just no bonus.
2. **Pictures**: generators step through 25 (`&12D60`); an explosion has 4, 3 passes each.
3. **Stunned robots** each count down.
4. **The player** (`&11C3E`), by the joystick:
   - It fires if none of its shots is in the air, the way it last went. Then it moves a pixel each way it's pushed.
   - Four points are tested, 3 and 10 pixels across it, 3 and 13 down. **Anything but floor there kills it: walls,
     generators, and the cell a robot's waiting in.** An exit ends the level. A robot that's walking doesn't touch it.
   - Dying is 4 pictures, 4 passes each, and 12 more passes. A robot's shot that hits where it was starts the count again.
5. **Robots walk** (`&11230`) one at a time, in turn. Each waits the level's delay, then goes a cell towards the player in 8
   passes: across, down, or both if both ways are clear. If a corner's in the way it goes whichever way is clear, or one at
   random. If it can't go, or the player's in its cell, it loses its turn: 8 passes.
6. **Waiting robots** change picture together every 4 passes.
7. **Shots** (`&120AA`) go 2 pixels a pass each way. A shot hits if it's 1 to 15 pixels across and down something.
   - The player's, on a robot: **while any generator's left, that only stuns it for 250 passes**. After that it's 2 points a
     hit, and 20 for the last. Only a robot about to set off is held by being stunned: one that's walking finishes its step.
   - The player's, on a generator: 10 points a hit, and 100 for the last.
   - A robot's, on the player: kills it. On a robot: stops there. Walls stop them all.
8. **Robots fire** (`&117BE`) one at a time, in 9 turns however many there are, a level's delay apart: towards the player's
   cell, one of 8 ways. The dead and the stunned miss their turn.
9. **The exit opens** (`&11952`) when the last robot's gone: two cells go black.

Then a level that's finished pays a point for every 8 passes left, and starts the next: after 42, the first. Each 7th level
gives a life, up to 9. The player starts with 4 to come. Robots and generators start on random clear cells, 2 to 17 across and
2 to 9 down, and again after each death.

## Faults, which the port has too

- The robots are meant to have 6 shots in the air at most. The count (`&12CF6`) goes down 1 for every pass any shot's in the
  air, so it only stops one by chance, about once in 65,536.
- If all 8 shots are in the air, the player's is lost, and it can't fire again until the next start.
- A dead robot's place is still cleared on its turn, so a robot waiting there loses its mark, and another can walk into it.
- A robot walking when a life's lost makes the second robot, not the first, go first next time.
- A generator that isn't on this level counts as hit too, if it was in the same cell on an earlier one: 10 points more.
- Stun carries over from one level to the next.

## Keys

The ST's; the port's are in decisions 18, 23 and 27. `Q` (capital) leaves the program, `q` gives up the game. Typing `bert presley` during play turns the cheat on: no lives lost, no
score, and `l` skips a level.
