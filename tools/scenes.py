"""Make the scenes tools/sprite_check.mjs plays on the BBC, and what it needs to draw what each pass should leave.

Usage: scenes.py ST DIR            real play, recorded from the ST in Hatari: DIR/st.json
       scenes.py EXPECT DIR        made-up scenes, every level's screen, and every picture: DIR/scenes.json, screens.bin, pictures.json
       scenes.py BUSIEST DIR N     instead of those, N of the busiest (SCENES=DIR node tools/sprite_check.mjs)

A pass is 12 objects [x in 2 pixels, y, picture] in the order they're drawn, and 8 shots [on, x in 2 pixels, y]. The
screens and pictures are made here from the ST's, with nothing of the 6502's.
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import export
import palettes
import st
import st_unpack
import stgfx

Table, Entry, Entries = 0x12DA0, 24, 23
Recorded = ((27, 1), (27, 2), (36, 3), (41, 4), (12, 5), (10, 6))      # levels from 0, and seeds for the joystick
Passes = 220
LevelNumber, Finished, Dying, Lives = 0x15FBC, 0x12CFE, 0x12CF8, 0x15FC4


def record(level, seed, at):
    """Play a level at random, firing: the sprite table after every pass."""
    rng, fire = random.Random(seed), st.Started + 10
    start = fire + 90
    events = {fire: [f'w b ${st.Joystick + at:x} $80'], fire + 6: [f'w b ${st.Joystick + at:x} 0'],
              start: [f'w w ${LevelNumber + 2 + at:x} {level - 1}', f'w w ${Finished + at:x} 1',
                      f'w w ${Lives + at:x} 9']}
    first = start + 130                    # the robots start 150 passes in
    stick = 0
    for i in range(Passes):
        if i % 8 == 0:
            stick = rng.choice((1, 2, 4, 8, 5, 6, 9, 10)) | rng.choice((0, 0x80))
        events[first + i] = [st.save(f't{i}', Table + at, Entry * Entries), f'w b ${st.Joystick + at:x} {stick}']
    run = st.play(events, first + Passes + 5)
    return {'name': f'ST level {level + 1}, seed {seed}', 'level': level,
            'passes': [convert(run[f't{i}'], at) for i in range(Passes)]}


def picture(address, x):
    """Our number for the ST's picture at `address`, drawn at x."""
    if stgfx.Player <= address < stgfx.Robots:
        pose = (address - stgfx.Player) // 0x800
        if pose >= export.Upright:
            pose = export.Upright + 4 * (pose - export.Upright) + (x & 15) // 4
        return 1 + 2 * pose
    if stgfx.Robots <= address < stgfx.RobotIdle:
        return export.WalkPic
    if stgfx.RobotIdle <= address < stgfx.Explosion:
        frame, kind = (address - stgfx.RobotIdle) // 0x100, 0
        while frame >= stgfx.RobotIdles[kind]:
            frame, kind = frame - stgfx.RobotIdles[kind], kind + 1
        return export.IdlePic + frame
    if stgfx.Explosion <= address < stgfx.Shot:
        return export.ExplosionPic + (address - stgfx.Explosion) // 0x400
    assert stgfx.Generator <= address < stgfx.Generator + 0x600, hex(address)
    return export.GeneratorPic + (address - stgfx.Generator) // 0x100


def convert(table, at):
    def entry(i):
        e = table[i * Entry:(i + 1) * Entry]
        long, word = (lambda o: int.from_bytes(e[o:o + 4], 'big')), (lambda o: int.from_bytes(e[o:o + 2], 'big'))
        return long(0) - at, word(8), word(10), word(0x16) == 0xFFFF

    def placed(i):
        address, x, y, on = entry(i)
        return [x // 2, y, picture(address, x)] if on else [0, 0, 0]

    objects = [placed(i) for i in (0, *range(1, 8), 19, 20, 21, 22)]
    assert not any(entry(i)[3] for i in (8, 9, 10)), 'more than 7 robots'
    for x, y, pic in objects:
        assert pic < export.IdlePic or (x % 8 == 0 and y % 16 == 0), f'picture {pic} off a tile: {x * 2}, {y}'
    return [objects, [[int(e[3]), e[1] // 2, e[2]] for e in map(entry, range(11, 19))]]


def cell(rng, taken):
    while True:
        c = rng.randrange(1, 19), rng.randrange(1, 10)
        if c not in taken:
            taken.add(c)
            return [c[0] * 8, c[1] * 16]


def busiest(level, seed, passes):
    """The most the ST's rules allow at once: 6 robots waiting and one walking, 3 generators, 8 shots and an explosion.

    What stands still changes as often as it does there. The player goes where its four corners (&11D76) are clear of
    them, so its picture can still be over the edges of theirs; a shot on one is gone. Every 25 passes the robot or generator
    nearest the player goes, with an explosion there, and it's back 40 passes later; between those, one's somewhere else.
    """
    rng, original = random.Random(seed), stgfx.Original()
    sequence = [original.word(0x12D60 + 2 * i) // 0x100 for i in range(25)]
    walk = rng.choice((24, 136))        # the walking robot's line, near the top or the bottom
    taken = {(c, r) for c in range(20) for r in (0, 10, 11, walk // 16, walk // 16 + 1)}
    taken |= {(c, r) for c in (0, 19) for r in range(12)}
    corners = ((3, 3), (10, 3), (3, 13), (10, 13))

    def clear(x, y, points=corners):
        return all(((x + i) // 16, (y + j) // 16) not in taken for i, j in points)

    def anywhere(points):
        while True:
            x, y = rng.randrange(16, 288), rng.randrange(16, 144)
            if clear(x, y, points):
                return x, y

    bang = anywhere(((0, 0), (15, 0), (0, 15), (15, 15)))
    robots = [cell(rng, taken) for _ in range(6)]
    generators = [cell(rng, taken) for _ in range(3)]
    cells = {(c // 8, r // 16) for c, r in robots + generators}
    x, y = anywhere(corners)
    shots = [[rng.randrange(16, 140), rng.randrange(32, 150), rng.choice((-1, 0, 1)), rng.choice((-2, 2))] for _ in range(8)]
    out, robot, step, way, away, victim = [], 20, 1, (1, 1), [0] * 9, None
    for i in range(passes):
        for _ in range(50):
            if clear(x + way[0], y + way[1]):
                x, y = x + way[0], y + way[1]
                break
            way = rng.choice((-1, 0, 1)), rng.choice((-1, 0, 1))
        robot += step
        step = -step if not 10 < robot < 130 else step
        for s in shots:
            s[0], s[1] = 16 + (s[0] + s[2] - 16) % 124, 32 + (s[1] + s[3] - 32) % 118
        pose = 0 if way[1] < 0 else 4
        pose = pose + (y & 15) // 4 if not way[0] else export.Upright + 4 * (way[0] < 0) + (x & 15) // 4
        objects = [[x // 2, y, 1 + 2 * pose], [robot, walk, export.WalkPic]]
        objects += [[*r, export.IdlePic + i // 4 % 4] for r in robots]
        objects += [[*g, export.GeneratorPic + sequence[i % 25]] for g in generators]
        if i % 25 == 12:
            here = min(range(9), key=lambda n: abs(objects[2 + n][0] * 2 - x) + abs(objects[2 + n][1] - y))
            away[here], victim = i + 40, objects[2 + here][:2]
        for n in range(9):
            if away[n] > i:
                objects[2 + n] = [0, 0, 0]
        burst = i % 25 - 12
        if 0 <= burst < 12:
            objects += [[*victim, export.ExplosionPic + burst // 3]]
        else:
            objects += [[bang[0] // 2, bang[1], export.ExplosionPic + burst % 13 // 3]] if burst % 13 < 12 else [[0, 0, 0]]
        def on(s):
            hit = (s[0] // 8, s[1] // 16) in cells
            return int(not hit and not (0 <= s[0] - robot < 8 and 0 <= s[1] - walk < 16))
        out.append([objects, [[on(s), s[0], s[1]] for s in shots]])
    return {'name': f'busiest {seed}', 'level': level, 'passes': out}


def storm(level, seed, passes, explosion):
    """Everything there can be, all of it changing every pass: more than the game can ask for."""
    rng, taken = random.Random(seed), set()
    robots, generators = [cell(rng, taken) for _ in range(7)], [cell(rng, taken) for _ in range(3)]
    player, way = [80, 90], [1, 1]
    shots = [[rng.randrange(16, 140), rng.randrange(32, 150), rng.choice((-1, 1)), rng.choice((-2, 0, 2))] for _ in range(8)]
    out, robot, step = [], [20.0, 40], 1
    for i in range(passes):
        for a, (low, high) in enumerate(((10, 140), (20, 150))):
            player[a] += way[a]
            if not low < player[a] < high:
                way[a] = -way[a]
        robot[0] += step
        if not 10 < robot[0] < 130:
            step = -step
        for s in shots:
            s[0] = 16 + (s[0] + s[2] - 16) % 124
            s[1] = 32 + (s[1] + s[3] - 32) % 118
        objects = [[player[0], player[1], 1 + 2 * (i // 2 % export.PlayerPoses)], [int(robot[0]), robot[1], export.WalkPic]]
        objects += [[*r, export.IdlePic + i % 4] for r in robots[:6]]
        objects += [[*g, export.GeneratorPic + i % 6] for g in generators]
        objects += [[100, 101, export.ExplosionPic + i % 4] if explosion else [0, 0, 0]]
        out.append([objects, [[1, s[0], s[1]] for s in shots]])
    return {'name': f'storm {seed}' + (', explosion' if explosion else ''), 'level': level, 'passes': out}


def jumble(level, seed, passes):
    """Anything anywhere, overlapping, coming, going, jumping."""
    rng, out = random.Random(seed), []
    objects = [[0, 0, 0] for _ in range(12)]
    shots = [[0, 0, 0] for _ in range(8)]
    where = [rng.randrange(8, 100), rng.randrange(16, 120)]
    for _ in range(passes):
        if rng.random() < .1:
            where = [rng.randrange(8, 100), rng.randrange(16, 120)]
        near = lambda: [min(140, where[0] + rng.randrange(30)), min(176, where[1] + rng.randrange(40))]
        for i, o in enumerate(objects):
            roll = rng.random()
            mover = i == 0 or i == 11 or (i < 8 and rng.random() < .4)
            if roll < .1:
                objects[i] = [0, 0, 0]
            elif mover and roll < .6 and 0 < o[2] < export.IdlePic:
                o = [min(140, max(0, o[0] + rng.randrange(-1, 2))), min(176, max(0, o[1] + rng.randrange(-2, 3))), o[2]]
                objects[i] = o
            elif roll < .8:
                x, y = near()
                if i == 0:
                    pic = 1 + 2 * rng.randrange(export.PlayerPoses)
                elif i == 11:
                    pic = export.ExplosionPic + rng.randrange(4)
                elif i < 8:
                    pic = export.WalkPic if mover else export.IdlePic + rng.randrange(4)
                else:
                    pic = export.GeneratorPic + rng.randrange(6)
                if pic >= export.IdlePic:       # on a tile, which it never shares with another
                    x, y = x // 8 * 8, y // 16 * 16
                    if any(o[2] >= export.IdlePic and o[:2] == [x, y] for j, o in enumerate(objects) if j != i):
                        x = y = pic = 0
                objects[i] = [x, y, pic]
        for i in range(8):
            if rng.random() < .7:
                x, y = near()
                shots[i] = [int(rng.random() < .8), x, y]
        out.append([[list(o) for o in objects], [list(s) for s in shots]])
    return {'name': f'jumble {seed}', 'level': level, 'passes': out}


def pictures(original):
    """Every picture on a level of each kind: 16 rows of 0 to 3, or -1 where it's clear."""
    def rows(pic, kind):
        colours, solid = export.picture_art(original, pic, kind)
        return np.where(solid > 0, colours.astype(int), -1).tolist()
    return [[None] + [rows(p, kind) for p in range(1, export.Pics)] for kind in range(len(stgfx.RobotIdles))]


def screen_bytes(field):
    return export.mode1(field).reshape(24, 8, 80).transpose(0, 2, 1).tobytes()


def main():
    where = Path(sys.argv[2])
    if sys.argv[1] == 'ST':
        at = st.text_address() - st_unpack.Text
        with ThreadPoolExecutor(6) as pool:
            scenes = list(pool.map(lambda job: record(*job, at), Recorded))
        (where / 'st.json').write_text(json.dumps(scenes))
    else:
        original = stgfx.Original()
        if sys.argv[1] == 'BUSIEST':
            where.mkdir(parents=True, exist_ok=True)
            scenes = [busiest(seed % stgfx.Levels, seed, 150) for seed in range(1, int(sys.argv[3]) + 1)]
        else:
            scenes = json.loads((where / 'st.json').read_text())
            scenes += [busiest(27, 1, 200), busiest(36, 2, 200), busiest(41, 3, 200), storm(41, 2, 60, True)]
            scenes += [jumble(l, l, 120) for l in (0, 6, 30)]
        fields = [palettes.background(original.level_picture(level), export.Chosen.level).astype(np.uint8)
                  for level in range(stgfx.Levels)]
        (where / 'screens.bin').write_bytes(b''.join(map(screen_bytes, fields)))
        (where / 'pictures.json').write_text(json.dumps(
            {'kinds': [original.level_data(level)['type'] for level in range(stgfx.Levels)],
             'pictures': pictures(original), 'explosion': export.ExplosionPic}))
        (where / 'scenes.json').write_text(json.dumps(scenes))
        for s in scenes:
            print(f'{s["name"]}: {len(s["passes"])} passes, at most '
                  f'{max(sum(o[2] > 0 for o in p[0]) for p in s["passes"])} objects and '
                  f'{max(sum(x[0] for x in p[1]) for p in s["passes"])} shots')


if __name__ == '__main__':
    main()
