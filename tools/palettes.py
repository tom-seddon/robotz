"""Palette options for the BBC version: each converts the original's levels and sprites to MODE 1, 4 colours at once.

Usage: palettes.py sheets DIR      DIR/palettes.png, every option beside the ST's, and DIR/palette-X.png, larger
       palettes.py viewer DIR      the screens and tables for src/viewer.6502's disc

An option maps each of the ST's 16 colours to an "ink": one logical colour, or a pattern of two. The field's 192
lines and the status bar's 8 each have a palette of their own, as on the ST. Logical colour 3 of the field's can
change with the level's kind of robot; or, as each kind has pictures of its own, each can have its own inks.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import stgfx

Black, Red, Green, Yellow, Blue, Magenta, Cyan, White = range(8)
Rgb = np.array([[255 * (c >> i & 1) for i in range(3)] for c in range(8)], np.uint8)
FieldLines, Lines = 192, 200
Scenes = (0, 1, 2, 6)                # levels, from 0: one for each colour of robot (grey, green, red, near-black)
Viewed = {'G': Scenes, 'F': Scenes, 'H': Scenes}       # the viewer's: 12 are all a disc has room for

# The field's colours on the ST (&13036):
#  0 clear or black   1 500 red      2 300 red      3 200 red      4 532 skin     5 234 blue     6 123 blue    7 012 navy
#  8 032 green        9 021 green   10 000 black   11 011 shadow  12 122 floor   13 233 pale    14 455 light  15 777 white


def inks(text):
    """'0 3 3/0 1/0/0/0 ...': a colour's logical number, two for a checkerboard, or four for a quarter one, the rest another.

    The table's [colour, line & 1, column & 3]. The second line is the first moved along: by 1 for two, by 2 for four.
    """
    table = []
    for ink in text.split():
        line = [int(i) for i in ink.split('/')]
        along = len(line) // 2
        table.append([(line * 4)[:4], (line[along:] + line[:along]) * (4 // len(line))])
    assert len(table) == 16, text
    return np.array(table)


class Option:
    def __init__(self, name, title, field, robots, level, sprite, player=None, kinds=None):
        self.name, self.title = name, title
        self.field, self.robots = field, robots     # physical colours; logical 3's by kind of robot, if it changes
        self.level, self.sprite = inks(level), inks(sprite)
        self.player = inks(player or sprite)
        self.kinds = [inks(k) for k in kinds] if kinds else [self.sprite] * stgfx.RobotTypes

    def table(self, what, kind):
        return {'player': self.player, 'robot': self.kinds[kind], 'generator': self.sprite}[what]

    def palette(self, kind):
        return self.field[:3] + ((self.robots[kind],) if self.robots else self.field[3:])


# E and F's robots, black, blue, red, cyan: the ST's grey, green, red and near-black
#             0 1 2 3   4 5 6   7   8 9   10 11 12 13 14 15
GreyRobot = ' 0 2 2 2/0 3 3 3   3/0 3 3/0  0  0  3  3  3  3'
GreenRobot = '0 2 2 2/0 3 3 3   3/0 3 1    0  0  3  3  3  3'
RedRobot = '  0 2 2 2/0 3 3 3   3/0 3 3/0  0  0  3  3  3  3'
DarkRobot = ' 0 2 2 2/0 3 1 1   1   3 3/0  0  1  3  3  3  3'
FixedRobots = (GreyRobot, GreenRobot, RedRobot, GreyRobot, GreenRobot, RedRobot, DarkRobot)
FixedPlayer = '0 2 2 2  2 3 1   1   1 1    0  0  3  3  3  3'

#                  0 1 2   3 4 5   6   7   8 9   10 11  12  13  14 15
Options = [
    Option('A', 'black, blue, white + a colour for each kind of robot; plain floor',
           (Black, Blue, White), (Cyan, Green, Red, Cyan, Green, Red, Magenta),
           level='      0 3 3 3/0 2 1   1   1/0 3 3/0  0  0   0   1   2  2',
           sprite='     0 3 3 3/0 3 3   3   3/0 3 3/0  0  0   3   3   2  2',
           player='     0 3 3 3/0 2 1   1   1   1 1    0  0   1   1   2  2'),
    Option('B', 'as A, the floor a blue checkerboard with black shadows',
           (Black, Blue, White), (Cyan, Green, Red, Cyan, Green, Red, Magenta),
           level='      0 3 3 3/0 2 1   1   0   3 3/0  0  0 1/0   0   2  2',
           sprite='     0 3 3 3/0 3 3   3   3/0 3 3/0  0  0   3   3   2  2',
           player='     0 3 3 3/0 2 1   1   1   1 1    0  0   1   1   2  2'),
    Option('C', 'black, blue, cyan, white: nearest the ST\'s look, robots all alike',
           (Black, Blue, Cyan, White), None,
           level='      0 2 2 1   3 2   1   1/0 2 1    0  0 1/0   0   3  3',
           sprite='     0 2 2 1   3 2   2   1   2 1    0  0   2   2   3  3',
           player='     0 2 2 1   3 2   1   1   2 1    0  0   1   2   3  3'),
    Option('D', 'black, red, cyan, white: one palette throughout; plain floor',
           (Black, Red, Cyan, White), None,
           level='      0 1 1 1/0 3 2   2 2/0   2 2/0  0  0   0 2/0   3  3',
           sprite='     0 1 1 1/0 3 2   2 2/0   2 2/0  0  0   2   2   3  3'),
    Option('E', 'black, blue, red, cyan: one palette throughout, generators always red; plain floor',
           (Black, Blue, Red, Cyan), None,
           level='      0 2 2 2/0 3 1   1   1/0 3 3/0  0  0   0   1   3  3',
           sprite=RedRobot, player=FixedPlayer, kinds=FixedRobots),
    Option('F', 'as E, the floor a blue checkerboard with black shadows',
           (Black, Blue, Red, Cyan), None,
           level='      0 2 2 2/0 3 3/1 1   0   3 3/0  0  0 1/0   0   3  3',
           sprite=RedRobot, player=FixedPlayer, kinds=FixedRobots),
    Option('G', 'as F, but only a quarter of the floor blue, and its tiles edged in blue',
           (Black, Blue, Red, Cyan), None,
           level='0 2 2 2/0 3 3/1 1 0 3 3/0 0 0 0/1/0/0 1 3 3',
           sprite=RedRobot, player=FixedPlayer, kinds=FixedRobots),
    Option('H', 'as F, but three quarters of the floor blue',
           (Black, Blue, Red, Cyan), None,
           level='0 2 2 2/0 3 3/1 1 0 3 3/0 0 0 1/0/1/1 0 3 3',
           sprite=RedRobot, player=FixedPlayer, kinds=FixedRobots),
]
Status = (Black, Red, Yellow, White)
#                  0 1 2 3 4 5 6 7   8 9   10 11 12 13 14   15   (&13056: reds 1-3 and 9, greys 4-8, oranges 10-13)
StatusInks = inks('0 1 1 1 3 3 3 3   0 1   2  2  2  2 3    3')


def dither(picture, table, across=0, down=0):
    y, x = np.indices(picture.shape)
    return table[picture, (y + down) & 1, (x + across) & 3]


def background(picture, table):
    """A level's or a tile's picture in logical colours, with each quarter pattern's dots kept off the lines.

    A dot next to something else of its own colour looks like a fault in it, so it takes the pattern's main colour. Each
    tile is done alone, as the game keeps them.
    """
    made = dither(picture, table)
    height, width = picture.shape
    for colour, ink in enumerate(table):
        counts = np.bincount(ink.ravel(), minlength=4)
        if sorted(counts)[-2:] != [2, 6]:
            continue
        dot, main = np.flatnonzero(counts == 2)[0], np.flatnonzero(counts == 6)[0]
        for y in range(0, height, 16):
            for x in range(0, width, 16):
                was, now = picture[y:y + 16, x:x + 16], made[y:y + 16, x:x + 16]
                lines = np.pad((now == dot) & (was != colour), 1)
                near = np.any([np.roll(lines, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0)[1:-1, 1:-1]
                now[(was == colour) & near] = main
    return made


def sprite_poses(original, level):
    """What to draw: (sprite picture, x, y, what it is). Robots and generators stand on free cells."""
    facts, cells = original.level_data(level), original.level_map(level)
    column, row, _ = (original.word(stgfx.PlayerStarts + level * 6 + 2 * i) for i in range(3))
    yield original.sprite(stgfx.Player + 4 * 0x800), column * 16, row * 16, 'player'
    floor = [(r, c) for r in range(2, 10) for c in range(2, 18)
             if 40 <= cells[r, c] <= 53 and abs(r - row) + abs(c - column) > 2]
    step = max(1, len(floor) // (facts['robots'] + facts['generators'] + 1))
    idle = stgfx.RobotIdle + 0x100 * sum(stgfx.RobotIdles[:facts['type']])
    for i in range(facts['robots'] + facts['generators']):
        r, c = floor[(i + 1) * step - 1]
        robot = i < facts['robots']
        address = idle + 0x100 * (i % 4) if robot else stgfx.Generator + 0x500
        yield original.sprite(address), c * 16, r * 16, 'robot' if robot else 'generator'


def status_picture(original, level):
    """The status bar with its numbers in, as the ST's &12530 puts them there."""
    bar = original.picture(stgfx.StatusBar, 320, 8)
    for text, font, column, line in (('4', 0x25EF6, 2, 1), (f'{level + 1:02}', 0x26176, 5, 2), ('3000', 0x263F6, 9, 2),
                                     ('00000', 0x25EF6, 15, 1)):
        for i, digit in enumerate(text):
            glyph = original.picture(font + (ord(digit) - 0x16) * 0x40, 16, 7)
            x = (column + i) * 16
            bar[line:line + 7, x:x + 16] = glyph[:8 - line]
    return bar


def st_screen(original, level):
    """The scene in the ST's own colours, RGB."""
    field = original.level_picture(level)
    for sprite, x, y, _ in sprite_poses(original, level):
        under = field[y:y + 16, x:x + 32]
        under[sprite > 0] = sprite[sprite > 0]
    return np.vstack([original.palette(stgfx.FieldPalette)[field],
                      original.palette(stgfx.StatusPalette)[status_picture(original, level)]])


def beeb_screen(original, option, level):
    """The scene in logical colours, 320 x 200. A sprite's checkerboard moves with it."""
    screen, kind = background(original.level_picture(level), option.level), original.level_data(level)['type']
    for sprite, x, y, what in sprite_poses(original, level):
        under = screen[y:y + 16, x:x + 32]
        drawn = dither(sprite, option.table(what, kind))
        under[sprite > 0] = drawn[sprite > 0]
    return np.vstack([screen, dither(status_picture(original, level), StatusInks)]).astype(np.uint8)


def beeb_rgb(original, option, level):
    screen, kind = beeb_screen(original, option, level), original.level_data(level)['type']
    return np.vstack([Rgb[np.array(option.palette(kind))[screen[:FieldLines]]],
                      Rgb[np.array(Status)[screen[FieldLines:]]]])


def mode1(screen):
    """The screen's bytes in MODE 1's order: 8 lines a character, 4 pixels a byte."""
    pixels = screen.reshape(Lines // 8, 8, 80, 4).transpose(0, 2, 1, 3).reshape(-1, 4)
    return ((pixels >> 1) * np.array([128, 64, 32, 16]) + (pixels & 1) * np.array([8, 4, 2, 1])).sum(1).astype(np.uint8)


def sheets(where):
    original, gap, head = stgfx.Original(), 6, 16
    where.mkdir(parents=True, exist_ok=True)
    rows = [("the Atari ST's", [st_screen(original, l) for l in Scenes])]
    rows += [(f'{o.name}: {o.title}', [beeb_rgb(original, o, l) for l in Scenes]) for o in Options]
    sheet = Image.new('RGB', (len(Scenes) * (320 + gap), len(rows) * (Lines + head)), (64, 64, 64))
    draw = ImageDraw.Draw(sheet)
    for j, (title, pictures) in enumerate(rows):
        draw.text((2, j * (Lines + head) + 2), title, (255, 255, 255))
        for i, picture in enumerate(pictures):
            sheet.paste(Image.fromarray(picture), (i * (320 + gap), j * (Lines + head) + head))
        both = Image.new('RGB', (1290, 810), (64, 64, 64))
        for i, picture in enumerate(pictures):
            both.paste(Image.fromarray(picture).resize((640, 400), Image.NEAREST), (i % 2 * 650, i // 2 * 410))
        both.save(where / f'palette-{title[0].lower() if j else "st"}.png')
    sheet.save(where / 'palettes.png')


def palette_bytes(colours):
    """What to write to the Video ULA's palette, &FE21, for 4 physical colours in MODE 1."""
    return [i << 4 | colours[(i >> 2 & 2) | (i >> 1 & 1)] ^ 7 for i in range(16)]


def viewer(where):
    original = stgfx.Original()
    where.mkdir(parents=True, exist_ok=True)
    names, palettes = [], []
    for option in sorted((o for o in Options if o.name in Viewed), key=lambda o: list(Viewed).index(o.name)):
        for level in Viewed[option.name]:
            names.append(f'{option.name}{level + 1}')
            palettes.append(option.palette(original.level_data(level)['type']))
            (where / f'{names[-1]}.bin').write_bytes(mode1(beeb_screen(original, option, level)).tobytes())

    def equb(values):
        return '    EQUB ' + ', '.join(f'&{v:02X}' for v in values)

    made = '\\\\ Made by tools/palettes.py for src/viewer.6502'
    (where / 'tables.6502').write_text('\n'.join(
        [made, '', f'Screens = {len(names)}', '', '.ScreenNames', *(f'    EQUS "{n}"' for n in names), '',
         '.FieldPalettes', *(equb(palette_bytes(p)) for p in palettes), '',
         '.StatusPalette', equb(palette_bytes(Status))]) + '\n')
    (where / 'files.6502').write_text('\n'.join(
        [made, ''] + [f'SECTION Screen{n}, org = &4180, load = &FFFF4180, filename = "{n}"\n'
                      f'    INCBIN "{n}.bin"\nENDSECTION' for n in names]) + '\n')
    # what tools/viewer_check.mjs compares with
    (where / 'screens.json').write_text(json.dumps(
        [{'name': n, 'field': p, 'status': Status} for n, p in zip(names, palettes)]) + '\n')


if __name__ == '__main__':
    {'sheets': sheets, 'viewer': viewer}[sys.argv[1]](Path(sys.argv[2]))
