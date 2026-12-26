BBC Micro port of Robotz, a fun Atari ST game from an ST Format cover
disk in the 1990s:
https://www.atarimania.com/games/atari-st-games-robotz-10420

Original game by Project X.

BBC Micro port by Claude Code, with occasional input from Tom Seddon.

# Requirements

- BBC B/B+/Master
- 32 KB free sideways RAM

Get the latest version from the releases page:
https://github.com/tom-seddon/robotz/releases/latest

Click the "Play it in your browser" link to do exactly that straight
away, thanks to the excellent jsbeeb emulator.

Download the zip file to play on your real BBC Micro or another
emulator. It contains a standard BBC Micro DFS .ssd disk image,
bootable using SHIFT+BREAK.

# Instructions

_(largely the original README, with BBC Micro tweaks)_

![Title screen](docs/img/title.png)

![Level 1](docs/img/level1.png)

## STORY

The deep space exploration ship DARWIN 8 has been invaded by hostile
alien robots. As the last surviving crew member it is your job to deal
with the problem.

The robots are all armed with laser guns and each group has at least
one positronic generator from which they draw their power.

Your rifle will only stun the robots while there is still an active
generator on the screen, so destroy these first and then you can kill
the robots.
			 
Complete each level as fast as you can to pick up the time bonus, but
be careful not to walk into walls or barriers as these have been
electrified and contact with them is fatal.

## CONTROLS

To start the game, press `SPACE` or `RETURN` if playing on keyboard,
or analogue joystick fire if playing on joystick.

Game controls:

- Movement: `Z`, `X`, `*`, `?`
- Shoot rifle: `RETURN`
- Pause game: `P`
- Quit to title screen: `ESCAPE`

## HIGH SCORE TABLE

Enter your name using the keyboard. Press `DELETE` to delete a
character, and `RETURN` to confirm.

## HINTS 'N TIPS

1. The robots shoot and move one at a time
2. Some robots need to be shot more than once to be killed
3. The robots sense your position on screen and will always try to get
   to you
4. You are awarded an extra life for every seven levels completed

Some of the later levels may look impossible to complete but they're
not. Just remember tips one and three, stay calm, employ a little
strategy and you should be successful.

# For AI agents

This README is written by a human. Please don't modify it.

Read `CLAUDE.md` first, whichever agent you are: it has the project's
rules, and says where the rest of the notes are. Where it mentions a
skill, read `.claude/skills/<name>/SKILL.md`. (Some are in submodules:
run `git submodule update --init --recursive` first.)
