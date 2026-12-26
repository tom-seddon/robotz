# The rest of the game: report, 2026-12-26

*As it was when Tom came back. Since then the titles have been redrawn, Q has gone, names are typed, and it's been played on a
real Master: `docs/status.md`.*

## Where it ended

The whole game's in, from the title to the high scores, with sound, on a Model B with 32K of sideways RAM. It runs at 50
passes a second throughout, with nothing slowed to 25. **It's only been run in jsbeeb: not on a real machine, b2 or b-em.**

`build/robotz.ssd` starts with SHIFT+BREAK. Z X : / walk and RETURN fires; or start the game with an analogue joystick's
button to play with that. Q or ESCAPE gives up. Typing BERT PRESLEY turns the ST's cheat on, and then L skips a level.

## What proves it

| What | Check | Result |
|---|---|---|
| The rules | `make allrules`: the ST's own code plays 126 games, 3 on each level, and the port's state is compared after every pass | the same in all of 76,579 passes; none late |
| That "ST" is right | the same command, against Hatari on TOS 1.04 | the same in all of 1,247 passes, on 4 levels |
| High scores, names, the titles' timing | `make check-front`, against the ST's own code | the same in 43 ended games, 8,264 frames |
| Joystick, giving up, the cheat, the pages | `make check-front` | right on a B and a Master |
| Sound | `make check-sound`: what reaches the chip | as fitted, 732 frames. Whether it *sounds* right is for ears |
| The picture | `make check`, as before | no flicker or tearing in any scene |
| After level 42 | the ST's code and the port, each finishing it | both go to level 1 |
| Random keys, from RAM full of rubbish | a script, not kept: 11 runs on 3 models | 230,000 frames, 360 games, no crash, none late |

`make -j3 check` has 37 checks, and all pass. The three new ones were each seen to fail when something was wrong.

## Taken while Tom was away: please confirm or change

Decisions 16 to 22 in `docs/decisions.md`. The ones to look at and listen to:

- **The titles' colours** (19): black, blue, red and white.
- **The sounds** (21): `build/sounds.wav` has each of the ST's, then ours.
- **The joystick only plays if its button started the game** (17), so an unplugged one does no harm.
- **SPACE starts a game too, and ESCAPE gives up** (18), beside RETURN and Q.

## Still open

- **A real machine**: the timing of the drawing and the palette change, the sound, and an analogue joystick.
- **Linux**: nothing's been run there. The sounds are fitted in floating point, so another processor could choose a
  slightly different one, and the disc might not be the same byte for byte. It is the same from a fresh copy here.
- **Memory**: 954 bytes of main RAM and 4,944 of the second bank are free.

## Branches

| Branch | Merged | Pushed | Published |
|---|---|---|---|
| `port` | no | no | no |
