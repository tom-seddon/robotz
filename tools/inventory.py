"""What the whole game's data costs on the BBC, in bytes: converted to MODE 1, then packed by ZX02.

Usage: inventory.py ZX02           (its path: make inventory)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import palettes
import stgfx

original, option = stgfx.Original(), next(o for o in palettes.Options if o.name == 'G')


def packed(data):
    with tempfile.TemporaryDirectory() as where:
        plain, out = Path(where) / 'plain', Path(where) / 'packed'
        plain.write_bytes(bytes(data))
        subprocess.run([sys.argv[1], plain, out], check=True, capture_output=True)
        return out.stat().st_size


def cells(picture):
    """MODE 1 bytes for a picture whose width's a multiple of 4."""
    height, width = picture.shape
    p = picture.reshape(height, width // 4, 4)
    return ((p >> 1) * np.array([128, 64, 32, 16]) + (p & 1) * np.array([8, 4, 2, 1])).sum(2).astype(np.uint8)


def sprites(addresses, table, shifts=(0,)):
    """Each sprite's data, one after another: a 1-bit mask is counted apart, as half as many bytes again."""
    data, widest = [], 0
    for address in addresses:
        sprite = original.sprite(address)
        columns = np.nonzero((sprite > 0).any(0))[0]
        widest = max(widest, columns.max() + 1)
        for shift in shifts:
            wide = -(-(columns.max() + 1 + shift) // 4) * 4
            moved = np.zeros((16, max(wide, 16)), np.uint8)
            moved[:, shift:] = palettes.dither(sprite, table)[:, :moved.shape[1] - shift] * (
                sprite[:, :moved.shape[1] - shift] > 0)
            data.append(cells(moved).tobytes())
    return b''.join(data), widest


maps = [original.bytes(stgfx.Maps + i * 240, 240) for i in range(stgfx.Levels)]
used = sorted(set(b''.join(maps)))
tiles = b''.join(cells(palettes.background(original.tile(t), option.level).astype(np.uint8)).tobytes() for t in used)
unique = len({tiles[i:i + 64] for i in range(0, len(tiles), 64)})
player, wide = sprites([stgfx.Player + i * 0x800 for i in range(stgfx.PlayerPoses)], option.player, (0, 2))
robots, robotwide = sprites([stgfx.Robots + i * 0x400 for i in range(stgfx.RobotTypes)]
                            + [stgfx.RobotIdle + i * 0x100 for i in range(sum(stgfx.RobotIdles))], option.sprite)
others, otherwide = sprites([stgfx.Explosion + i * 0x400 for i in range(stgfx.Explosions)]
                            + [stgfx.Generator + i * 0x100 for i in range(stgfx.Generators)], option.sprite)
facts = original.bytes(stgfx.LevelData, stgfx.Levels * 14)

rows = [('level maps, each packed alone', sum(map(len, maps)), sum(map(packed, maps))),
        ('level maps, packed as one', sum(map(len, maps)), packed(b''.join(maps))),
        (f'tiles ({len(used)} used, {unique} different)', len(tiles), packed(tiles)),
        (f'player (14 poses at 2 shifts, {wide} pixels wide)', len(player), packed(player)),
        (f'robots (7 walking, 32 idle, {robotwide} wide)', len(robots), packed(robots)),
        (f'explosion and generator (10, {otherwide} wide)', len(others), packed(others)),
        ('levels\' numbers (7 bytes each)', stgfx.Levels * 7, packed(facts[1::2]))]
title = palettes.mode1(palettes.dither(original.picture(0x271F6, 320, 200), palettes.inks(
    '0 1 1 1 1 1 1 1/0 0 2/0 2/0 2 2 3/2 3 3')).astype(np.uint8)).tobytes()
rows.append(('title picture, roughly converted', len(title), packed(title)))
print(f'{"":52}  plain  packed')
for name, plain, small in rows:
    print(f'{name:52} {plain:6} {small:7}')
