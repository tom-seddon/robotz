"""Check what we take from the original against the original, running on TOS 1.04 in Hatari.

- the unpacked program is the one in the ST's memory, once the game is up
- each level's picture, as tools/stgfx.py decodes it, is the one the game draws
- level 1 runs at a pass a frame (the bonus timer falls by 1 a pass)
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import st
import st_unpack
import stgfx

Fire, Release = st.Started + 10, st.Started + 16
LevelNumber, Timer = 0x15FBC, 0x15FD8
Background = 0x44108                 # the level's picture, without sprites (320 x 192)
faults = 0


def check(good, message):
    global faults
    faults += not good
    print(('ok    ' if good else 'WRONG ') + message)


def main():
    text = st.text_address()
    at = text - st_unpack.Text       # what to add to a docs address
    image = st_unpack.unpack(text)
    start = [f'w b ${st.Joystick + at:x} $80']
    stop = [f'w b ${st.Joystick + at:x} 0']

    # The title's up: the graphics, maps and sounds are untouched, and so is the code but for vectors it saves in itself
    events = {st.Started: [st.save('title', text, st_unpack.Length)]}
    events[Fire], events[Release] = start, stop
    first = Release + 80             # level 1's under way, and nothing has shot the player yet
    events[first] = [st.save('timer0', Timer + at, 2), st.save('level0', Background + at, 320 * 192 // 2)]
    events[first + 100] = [st.save('timer1', Timer + at, 2)]

    # The runs at once: this one, and the other levels in 3 shares
    with ThreadPoolExecutor() as pool:
        shares = [pool.submit(draw_levels, range(1 + share, stgfx.Levels, 3), at, start, stop) for share in range(3)]
        run = st.play(events, first + 105)
        for share in shares:
            run |= share.result()

    now, was = np.frombuffer(run['title'], np.uint8), np.frombuffer(image, np.uint8)
    different = np.nonzero(now != was)[0] + st_unpack.Text
    code = different[different < 0x12C44]
    graphics = different[different >= 0x168B6]
    check(len(graphics) == 0, f'unpacked graphics and sound: {len(graphics)} bytes differ from the ST\'s')
    print('      code bytes the running game has changed:', ' '.join(f'{a:x}' for a in code) or 'none')
    passes = int.from_bytes(run['timer0'], 'big') - int.from_bytes(run['timer1'], 'big')
    check(passes == 100, f'level 1: {passes} passes in 100 frames')

    original = stgfx.Original()
    wrong = []
    for level in range(stgfx.Levels):
        shown = stgfx.planar(run[f'level{level}'], 0, 320, 192)
        if not np.array_equal(shown, original.level_picture(level)):
            wrong.append((level + 1, int((shown != original.level_picture(level)).sum())))
    check(not wrong, f'levels decoded as the ST draws them: {stgfx.Levels - len(wrong)} of {stgfx.Levels}'
          + (f' (level, pixels wrong: {wrong})' if wrong else ''))
    sys.exit(faults > 0)


def draw_levels(levels, at, start, stop):
    """Have the game draw each level into its background buffer.

    Set the number of the level before, then the flag that says the player has reached the exit. Robots wait 150
    passes at a level's start, so none ends it first.
    """
    Finished = 0x12CFE
    events, frame = {Fire: start, Release: stop}, Release + 80
    for level in levels:
        events[frame] = [f'w w ${LevelNumber + 2 + at:x} {level - 1}', f'w w ${Finished + at:x} 1']
        events[frame + 60] = [st.save(f'level{level}', Background + at, 320 * 192 // 2),
                              st.save(f'number{level}', LevelNumber + 2 + at, 2)]
        frame += 70
    run = st.play(events, frame + 5)
    for level in levels:
        number = int.from_bytes(run[f'number{level}'], 'big')
        assert number == level, f'asked for level {level + 1}, got {number + 1}'
    return run


if __name__ == '__main__':
    main()
