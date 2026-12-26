"""Make the game's data from the original's, in palette option G: build/game/*.bin, and data.6502 with their tables.

Usage: export.py ZX02 DIR          (ZX02: the packer's path)

Pictures are MODE 1 bytes, each with a mask as long (1s where the background shows). There are two layouts:
- movers' (player, explosion, a robot walking): a column of 4 pixels at a time, its 16 lines and 2 clear ones, with 2
  clear lines before the first column. So a column can be drawn with up to 2 lines of background above and below.
- cells' (tiles, robots waiting, generators): as the screen has them, 4 columns of 8 lines, then the 4 below.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import palettes
import sounds
import stgfx

Chosen = next(o for o in palettes.Options if o.name == 'G')
Pad = 2
# The player's poses: 4 steps up and 4 down, picked by y, then 4 steps for each of 6 ways with a sideways part, by x
Upright = 8
PlayerPoses = Upright + 4 * (stgfx.PlayerPoses - Upright)
PlayerPics = 2 * PlayerPoses                                # pictures' numbers, from 1: each pose, then moved 2 pixels
ExplosionPic = 1 + PlayerPics
WalkPic = ExplosionPic + stgfx.Explosions
IdlePic = WalkPic + 1                                       # from here on they're cells'
GeneratorPic = IdlePic + max(stgfx.RobotIdles)
Pics = GeneratorPic + stgfx.Generators                      # one past the last
Walkable = {0, *range(40, 54)}                              # the ST's tiles for floor


def tile_order(original):
    """The ST's numbers of the tiles that are used: the floor's first."""
    used = {int(t) for level in range(stgfx.Levels) for t in original.level_map(level).ravel()}
    return sorted(used & Walkable) + sorted(used - Walkable)


def pack(packer, data):
    with tempfile.TemporaryDirectory() as where:
        plain, out = Path(where) / 'plain', Path(where) / 'packed'
        plain.write_bytes(data)
        subprocess.run([packer, plain, out], check=True, capture_output=True)
        return out.read_bytes()


def mode1(pixels):
    """[lines, columns]: a byte for each 4 of the logical colours given."""
    p = pixels.reshape(pixels.shape[0], -1, 4).astype(int)
    return ((p >> 1) * [128, 64, 32, 16] + (p & 1) * [8, 4, 2, 1]).sum(2).astype(np.uint8)


def art(original, address, table, shift=0, along=0):
    """A sprite's logical colours and where it's solid, 16 lines by a multiple of 4 pixels."""
    sprite = original.sprite(address)[:, along:along + 16]
    colours, solid = palettes.dither(sprite, table), sprite > 0
    width = 16 + (4 if shift else 0)
    out = np.zeros((2, 16, width), np.uint8)
    out[0, :, shift:shift + 16], out[1, :, shift:shift + 16] = np.where(solid, colours, 0), solid
    return out


StepBytes = 16
RobotSteps = 402                                            # where a kind of robot's lists are, in the gap before its masks


def step_list(original, before, after, kind):
    """The bytes that differ from one cell's picture to another: the upper 4 columns' places, &FF, the lower's, &FF.

    Its last 2 bytes are the rectangle they're in: first and last line, first and last column, a digit each.
    """
    was, now = (np.frombuffer(b''.join(laid_out(original, p, kind)), np.uint8).reshape(2, 64) for p in (before, after))
    places = [int(i) for i in np.nonzero((was != now).any(0))[0]]
    out = [i for i in places if i < 32] + [255] + [i for i in places if i >= 32] + [255]
    lines = [i % 8 + 8 * (i // 32) for i in places] or [0]
    columns = [i // 8 % 4 for i in places] or [0]
    assert len(out) <= StepBytes - 2
    return bytes(out).ljust(StepBytes - 2, b'\xFF') + bytes([min(lines) * 16 + max(lines), min(columns) * 16 + max(columns)])


def pose_address(pose):
    """The ST's picture of a pose, and how far along it that starts: the sideways ones' steps are 4 pixels apart."""
    if pose < Upright:
        return stgfx.Player + pose * 0x800, 0
    way, step = divmod(pose - Upright, 4)
    return stgfx.Player + (Upright + way) * 0x800 + step * 0x200, step * 4


def pose_art(original, pose, shift):
    address, along = pose_address(pose)
    return art(original, address, Chosen.player, shift, along)


def picture_art(original, pic, kind):
    """Picture number `pic`'s art, on a level with this kind of robot."""
    generator, robot = Chosen.table('generator', kind), Chosen.table('robot', kind)
    if pic < ExplosionPic:
        pose, shifted = divmod(pic - 1, 2)
        return pose_art(original, pose, 2 * shifted)
    if pic < WalkPic:
        return art(original, stgfx.Explosion + (pic - ExplosionPic) * 0x400, generator)
    if pic == WalkPic:
        return art(original, stgfx.Robots + kind * 0x400, robot)
    if pic < GeneratorPic:
        frame = (pic - IdlePic) % stgfx.RobotIdles[kind]
        return art(original, stgfx.RobotIdle + 0x100 * (sum(stgfx.RobotIdles[:kind]) + frame), robot)
    return art(original, stgfx.Generator + (pic - GeneratorPic) * 0x100, generator)


def mover_layout(pixels, clear):
    columns = np.full((pixels.shape[1] // 4, 16 + Pad), clear, np.uint8)
    columns[:, :16] = mode1(pixels).T
    return bytes([clear] * Pad) + columns.tobytes()


def cell_layout(pixels):
    b = mode1(pixels)
    return b[:8].T.tobytes() + b[8:].T.tobytes()


def laid_out(original, pic, kind):
    """A picture's bytes, and its mask's."""
    colours, solid = picture_art(original, pic, kind)
    clear = (1 - solid) * 3
    if pic < IdlePic:
        return mover_layout(colours, 0), mover_layout(clear, 0xFF)
    return cell_layout(colours), cell_layout(clear)


def check_shifts(original):
    """The ST keeps each picture at every place across it's drawn at. Each of ours should be all of those it's for."""
    def same(address, along, other, at):
        assert np.array_equal(original.sprite(address)[:, along:along + 16], original.sprite(other)[:, at:at + 16]), \
            f"the ST's picture at &{other:X} isn't the one at &{address:X}, moved"
    for pose in range(PlayerPoses):
        address, along = pose_address(pose)
        for f in range(1, 8 if pose < Upright else 2):
            same(address, along, address + f * 0x100, along + 2 * f)
    for first, count in ((stgfx.Robots, stgfx.RobotTypes), (stgfx.Explosion, stgfx.Explosions)):
        for i in range(4 * count):
            same(first + i // 4 * 0x400, 0, first + i * 0x100, i % 4 * 4)


def digit(original, font, n):
    """A digit in the status bar's last row: the ST puts the first font a line higher, but its top line's clear."""
    art = original.picture(stgfx.StatusDigits + font * 0x280 + n * 64, 16, 8)
    row = np.zeros((8, 16), np.uint8)
    row[2:] = art[1:7] if font == 0 else art[:6]
    return mode1(palettes.dither(row, palettes.StatusInks)).T.tobytes()


def front_table():
    """The titles' palette is black, blue, red and white: the ST's purples from blue to white, its oranges in red."""
    ramps = {1: (2, 2, 0), 2: (0, 1, 8), 4: (0, 2, 12), 5: (0, 2, 10), 6: (0, 2, 8), 7: (0, 2, 4), 8: (0, 1, 4), 9: (0, 1, 8),
             10: (1, 1, 0), 11: (1, 3, 4), 12: (1, 3, 8), 13: (1, 3, 12), 14: (3, 3, 0), 15: (3, 3, 0)}
    order = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    table = np.zeros((16, 4, 4), np.uint8)
    for colour, (low, high, sixteenths) in ramps.items():
        table[colour] = np.where(order < sixteenths, high, low)
    return table


def front(original, packer, where):
    """The titles' pictures, packed as the screen has them, and the high scores' letters."""
    def screen(picture, above=0):
        lines = np.zeros((-(-(above + len(picture)) // 8) * 8, 320), int)
        lines[above:above + len(picture)] = picture
        y, x = np.indices(lines.shape)
        return mode1(table[lines, y & 3, x & 3]).reshape(-1, 8, 80).transpose(0, 2, 1).tobytes()
    table = front_table()
    title = original.picture(stgfx.Title, 320, 200)
    credits = np.vstack([original.picture(stgfx.Credits, 320, 150), title[182:184]])    # to the end of a character row
    for name, picture, above in (('title', title, 0), ('credits', credits, 0),
                                 ('head', original.picture(stgfx.ScoresHead, 320, 18), 0),
                                 ('foot', original.picture(stgfx.ScoresFoot, 320, 36), 4)):
        (where / f'{name}.bin').write_bytes(pack(packer, screen(picture, above)))
    glyphs = np.stack([original.picture(stgfx.ScoresFonts[0] + 96 * i, 16, 12) for i in range(37)]) > 0
    (where / 'glyphs.bin').write_bytes(np.packbits(glyphs, axis=2).tobytes())
    y, x = np.indices((12, 4))
    fonts = np.array([[6, 5, 4, 3, 3, 2, 2, 3, 4, 5, 6, 6], [9, 10, 11, 12, 13, 14, 14, 13, 12, 11, 10, 9]])
    table[[2, 3, 4, 5]] = 2                                 # solid, to be read: only the faintest lines are dithered
    table[[8, 9, 10]] = 1
    table[[12, 13]] = 3
    (where / 'inks.bin').write_bytes(b''.join(mode1(table[f[y], y & 3, x]).tobytes() for f in fonts))


def equs(name, values, word='EQUB'):
    values = [str(int(v)) for v in values]
    lines = [f'    {word} ' + ', '.join(values[i:i + 20]) for i in range(0, len(values), 20)]
    return [f'.{name}', *lines]


def main():
    packer, where = sys.argv[1], Path(sys.argv[2])
    where.mkdir(parents=True, exist_ok=True)
    original = stgfx.Original()
    check_shifts(original)
    order = tile_order(original)
    number = {tile: i for i, tile in enumerate(order)}

    tiles = b''.join(cell_layout(palettes.background(original.tile(t), Chosen.level)) for t in order)
    tiles += bytes(64)                                      # and an exit, once it's open
    (where / 'tiles.bin').write_bytes(tiles)
    (where / 'digits.bin').write_bytes(b''.join(digit(original, font, n) for font in range(3) for n in range(10)))
    status = palettes.dither(original.picture(stgfx.StatusBar, 320, 8), palettes.StatusInks)
    (where / 'status.bin').write_bytes(pack(packer, mode1(status).T.tobytes()))

    front(original, packer, where)

    # what's always in memory: the player, explosion and generators, then their masks a whole number of pages later
    kept = [p for p in range(1, Pics) if p < WalkPic or p >= GeneratorPic]
    offsets, art_bytes, masks = {}, b'', b''
    for pic in kept:
        picture, mask = laid_out(original, pic, 0)
        offsets[pic] = len(art_bytes)
        art_bytes, masks = art_bytes + picture, masks + mask
    (where / 'sprites.bin').write_bytes(art_bytes)
    (where / 'spritemasks.bin').write_bytes(masks)

    # one kind of robot at a time is unpacked: its pictures, then their masks 2 pages after
    robots, robot_offsets = [], {}
    for kind in range(stgfx.RobotTypes):
        a, m = b'', b''
        for pic in range(WalkPic, GeneratorPic):
            robot_offsets[pic] = len(a)
            picture, mask = laid_out(original, pic, kind)
            a, m = a + picture, m + mask
        frames = stgfx.RobotIdles[kind]
        assert len(a) <= RobotSteps
        a = a.ljust(RobotSteps, b'\0')
        for i in range(max(stgfx.RobotIdles)):              # each frame to the next, and the last to the first
            a += step_list(original, IdlePic + i % frames, IdlePic + (i + 1) % frames, kind)
        assert len(a) <= 512
        robots.append(pack(packer, a.ljust(512, b'\0') + m))
        robot_bytes = 512 + len(m)
    (where / 'robots.bin').write_bytes(b''.join(robots))
    maps = [pack(packer, bytes(number[int(t)] for t in original.level_map(l).ravel())) for l in range(stgfx.Levels)]
    (where / 'maps.bin').write_bytes(b''.join(maps))

    def starts(parts):
        return [sum(map(len, parts[:i])) for i in range(len(parts))]

    facts = [original.level_data(l) for l in range(stgfx.Levels)]
    columns = [5 if p < ExplosionPic and p % 2 == 0 else 4 for p in range(1, Pics)]
    fixed = '{' + ', '.join(str(offsets.get(p, 0)) for p in range(1, Pics)) + '}'
    robot = '{' + ', '.join(str(robot_offsets.get(p, 0)) for p in range(1, Pics)) + '}'
    isrobot = '{' + ', '.join(str(int(p in robot_offsets)) for p in range(1, Pics)) + '}'
    constants = [f'{k} = {v}' for k, v in dict(
        Levels=stgfx.Levels, Floors=sum(t in Walkable for t in order), PlayerPicsEnd=ExplosionPic,
        BlankTile=len(order), ExplosionPic=ExplosionPic, WalkPic=WalkPic, IdlePic=IdlePic, GeneratorPic=GeneratorPic, Pics=Pics,
        SpriteBytes=len(art_bytes), RobotBytes=robot_bytes, StepBytes=StepBytes, RobotSteps=RobotSteps).items()]
    (where / 'constants.6502').write_text('\n'.join(
        ['\\\\ Made by tools/export.py.', '', *constants, f'PicOffset = {fixed}', f'RobotOffset = {robot}',
         f'PicIsRobot = {isrobot}']) + '\n')
    lines = ['\\\\ Made by tools/export.py: the tables, in the bank.', '']
    lines += equs('PicCols', [0] + columns)
    lines += equs('MapStart', starts(maps), 'EQUW') + equs('RobotStart', starts(robots), 'EQUW')
    lines += equs('LevelType', [f['type'] for f in facts])
    lines += equs('IdleFrames', stgfx.RobotIdles)
    lines += equs('GeneratorSteps', b''.join(step_list(original, p, p + 1, 0) for p in range(GeneratorPic, Pics - 1)))
    (where / 'tables.6502').write_text('\n'.join(lines) + '\n')
    lines = ['\\\\ Made by tools/export.py: the rules\' tables, in the code\'s bank.', '']
    for name in ('robots', 'movedelay', 'shotdelay', 'hits', 'generators', 'generatorhits'):
        lines += equs('Level' + name.capitalize(), [f[name] for f in facts])
    for i, name in enumerate(('StartColumn', 'StartRow', 'StartWay')):
        lines += equs(name, [original.word(stgfx.PlayerStarts + l * 6 + 2 * i) for l in range(stgfx.Levels)])
    for i in range(2):
        at = [stgfx.Exits + l * 8 + 4 * i for l in range(stgfx.Levels)]
        lines += equs(f'LevelExit{i + 1}', [original.word(a) + 20 * original.word(a + 2) for a in at])
    (where / 'ruletables.6502').write_text('\n'.join(lines) + '\n')

    fitted = sounds.table()
    (where / 'sounds.bin').write_bytes(bytes(b for rows in fitted for row in rows for b in row))
    at = np.cumsum([0] + [5 * len(rows) for rows in fitted])[:-1]
    lines = equs('SoundLength', stgfx.SoundLengths)
    for name, part in ('SoundLo', 'LO'), ('SoundHi', 'HI'):
        lines += [f'.{name}', f'    EQUB {part}(Sounds + {{{", ".join(str(a) for a in at)}}})']
    lines += ['.Sounds', '    INCBIN "sounds.bin"']
    (where / 'sounds.6502').write_text('\n'.join(lines) + '\n')
    print(f'tiles {len(tiles)}, sprites {len(art_bytes)} and masks, maps {sum(map(len, maps))} packed, '
          f'robots {sum(map(len, robots))} packed, {robot_bytes} each unpacked')


if __name__ == '__main__':
    main()
