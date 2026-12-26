# Decisions

The only copy. **PROPOSED** ones wait for Tom, and nothing is built on them. **TAKEN** ones were decided while Tom was away, and
are for Tom to confirm or change. `docs/proposal.md` has the reasons.

| # | Date | Status | Decision |
|---|---|---|---|
| 1 | 2026-12-26 | AGREED | The original runs on TOS 1.04 by default, from `orig/`: what people saw at the time (Tom) |
| 2 | 2026-12-26 | AGREED | Hatari is a submodule, built from source (Tom) |
| 3 | 2026-12-26 | AGREED | jsbeeb is the latest as of today, 3.6.0, pinned by the lockfile: ship what you test (Tom) |
| 4 | 2026-12-26 | AGREED | The path to Python is a setting, `PYTHON3` (Tom) |
| 5 | 2026-12-26 | AGREED | It builds on Linux as well as macOS, for GitHub's CI in the end (Tom) |
| 6 | 2026-12-26 | AGREED | The target is a Model B with 32K of sideways RAM (16K at first; the second bank once the rules and sound need it); a Master runs the same disc (Tom) |
| 7 | 2026-12-26 | AGREED | The whole 320 x 200 picture, MODE 1, one screen, no flicker (Tom) |
| 8 | 2026-12-26 | AGREED | 50 passes a second, as the ST. **The player and shots always move at 50 Hz.** If the rest can't, tell Tom, then in this order: generators bounce at 25 Hz; robots move at 25 Hz, which may be a step too far (Tom) |
| 9 | 2026-12-26 | AGREED | Palette option G: the field is black, blue, red and cyan on every level, so generators are always red; the floor keeps its shadows and is a quarter blue. The status bar is black, red, yellow, white (Tom) |
| 10 | 2026-12-26 | AGREED | The ST's samples become sound chip effects. The first draft is matched to them by pitch and length, for Tom's ears to judge (Tom). It sounds good on a Master (Tom), not yet compared with the ST's |
| 11 | 2026-12-26 | AGREED | Keys Z, X, :, / and RETURN, and an analogue joystick (Tom) |
| 12 | 2026-12-26 | AGREED | The title, credits and high score pictures are in the second bank: nothing's loaded once the game runs. Their colours: 19 (Tom) |
| 13 | 2026-12-26 | AGREED | What doesn't move may show its next picture a few passes late when a pass is full, so that what moves never is. It takes the place of 25 Hz for generators or robots, which decision 8 allows and which isn't needed |
| 14 | 2026-12-26 | AGREED | Shots are drawn over everything. The ST draws generators and explosions over them, for the pass or so that they touch |
| 15 | 2026-12-26 | AGREED | The rules are exactly the ST's: its faults, its cheat, and high scores that go at switch-off. But level 42 runs at 50 passes a second, where the ST slows to about 44 (Tom) |
| 16 | 2026-12-26 | TAKEN | Two opposite keys at once count as neither. The ST's joystick can't do it, and its code would draw rubbish |
| 17 | 2026-12-26 | TAKEN | The joystick plays only if its button started the game, so an unplugged one can't walk the player about. The keys always play |
| 18 | 2026-12-26 | AGREED | ESCAPE gives up, as is usual on the BBC, and as on the ST the score's lost. The ST's own keys, Q to give up and SHIFT+Q to leave for the desktop, aren't there (Tom). SPACE starts a game too, as well as RETURN (TAKEN) |
| 19 | 2026-12-26 | AGREED | The titles are in black, blue, red and white: the ST's purples run from blue to white, its oranges are red. Cyan for white was tried, and looked flat. Lines and lettering are solid, as dithered they looked busy; the logo changes colour by whole lines; but the robot is dithered, as three plain tones were tried and didn't look right on a real Master (Tom). PROJECT, its badge and the border are blue with a white edge, and PRESENTS is white (Tom, from mock-ups): the red border competed with the logo, and PROJECT's double outlines ran together. The high scores' letters are red with blue lines near the top, and the best score's white with red ones (Tom, from mock-ups: white with blue was too strong a contrast, and mostly blue too dim) |
| 20 | 2026-12-26 | TAKEN | The game doesn't stop for the frame or two that the ST needs for some passes, as when the score changes |
| 21 | 2026-12-26 | TAKEN | Each sound is fitted by a program, not by ear: two tones and noise, or a tone and the chip's low buzz. Sounds 7 and 8 have the buzz (8 is never played) |
| 22 | 2026-12-26 | TAKEN | A sound plays on while a level loads (a fifth of a second), as the ST's do |
| 23 | 2026-12-26 | AGREED | A high score's name is typed, where the ST has it picked with the joystick: up to three letters, DELETE, and RETURN to end it, which is still wanted after the third (Tom). A flashing underline shows where the next goes. SPACE is a character, as on the ST; RETURN does nothing until there's one; and a key held from the game doesn't count until it's let go (TAKEN) |
| 24 | 2026-12-26 | AGREED | GitHub's CI only builds the discs, and only on Linux. The checks are run here before a push, not there: it's the free tier, and they'd be most of the work (Tom) |
| 25 | 2026-12-26 | AGREED | CI's artifacts and releases are named as Super Sprint's are, `robotz-YYYYMMDD-HHMM-xxxxx`, so that builds can be told apart and sort (Tom). What makes one: 26. It's a zip, for the README that Tom's going to write, and because unzipping checks the CRC (Tom) |
| 26 | 2026-12-26 | AGREED | CI builds only at a push to `ci-build`, and always then, whatever's changed (Tom). Each makes a release |
| 27 | 2026-12-26 | AGREED | P pauses the game and silences it, and P again carries both on from where they were (Tom). The ST has no pause. ESCAPE gives up from a pause too; the P of BERT PRESLEY doesn't pause, if BERT's been typed, so the cheat stays (Tom would've dropped it if they clashed); and there's no pausing while the bonus is counted, up to 7.5 seconds at the end of a level (TAKEN) |
| 28 | 2026-12-26 | AGREED | The first title page is up while the game loads, from a loader that's as small as can be, and the game goes on from it with the ROBOTZ logo (Tom). The files are packed, as they've only a buffer under the screen to come in by (Tom's suggestion). The page is up for a second at least, as on the ST, however fast the disc; and an error goes back to MODE 7 to be read (TAKEN) |
| 29 | 2026-12-26 | AGREED | V shows the version at the bottom left of the title and high score pages: white on red, as the release's file name has it, YYYYMMDD-HHMM-xxxxx, and `m` if it's from a changed tree (Tom). It stays till the next page. It's in the OS's letters, which the loader reads while there's an OS (TAKEN) |
| 30 | 2026-12-26 | AGREED | The disc has a `README`, for `*TYPE` in MODE 7: `docs/disk_readme.txt`, which is Tom's. It's the last file, so that there's no seeking past it: the others are in the order they load (Tom) |
| 31 | 2026-12-26 | AGREED | A release's page has only its name and the hashes: nothing about the commit (Tom) |
| 32 | 2026-12-26 | AGREED | A release's page also has a link that plays that version in jsbeeb. jsbeeb can't read a release's files, so CI puts each disc on a branch of its own, `discs`, only for such links, with no history shared with `main` (Tom). Discs stay there even if the release is deleted (Tom). The link's for a Master (TAKEN) |
