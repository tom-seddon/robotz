"""How fast the original runs: each level's passes a second, on TOS 1.04 in Hatari, with the player standing still.

A pass moves everything once, and waits for the next vsync: 50 a second at best. The bonus timer counts them. Each level
is timed for 6 seconds from when the robots start (150 passes in), or up to the player's death: its slowest second, and
the average.
"""
from concurrent.futures import ThreadPoolExecutor

import st
import st_unpack
import stgfx

LevelNumber, Finished, Timer, Dying = 0x15FBC, 0x12CFE, 0x15FD8, 0x12CF8
Fire, Settle, Step, Steps, Workers = st.Started + 10, 155, 10, 30, 10


def time_level(level, at):
    """One level, in a run of its own, so no death on another spoils it."""
    start = Fire + 90
    events = {Fire: [f'w b ${st.Joystick + at:x} $80'], Fire + 6: [f'w b ${st.Joystick + at:x} 0'],
              start: [f'w w ${LevelNumber + 2 + at:x} {(level or stgfx.Levels) - 1}', f'w w ${Finished + at:x} 1']}
    for i in range(Steps + 1):
        events[start + Settle + i * Step] = [st.save(f't{i}', Timer + at, 2), st.save(f'd{i}', Dying + at, 2),
                                             st.save(f'n{i}', LevelNumber + 2 + at, 2)]
    run = {k: int.from_bytes(v, 'big') for k, v in st.play(events, start + Settle + Steps * Step + 5).items()}
    assert run['n0'] == level, f'asked for level {level + 1}, got {run["n0"] + 1}'
    timers = []
    for i in range(Steps + 1):
        if run[f'd{i}']:
            break
        timers.append(run[f't{i}'])
    return timers


def main():
    at, original = st.text_address() - st_unpack.Text, stgfx.Original()
    with ThreadPoolExecutor(Workers) as pool:
        levels = list(pool.map(lambda level: time_level(level, at), range(stgfx.Levels)))
    print('level robots generators  slowest second  average')
    for level, timers in enumerate(levels):
        facts, seconds = original.level_data(level), [(a - b) * 50 // (5 * Step) for a, b in zip(timers, timers[5:])]
        print(f'{level + 1:5} {facts["robots"]:6} {facts["generators"]:10} {min(seconds) if seconds else "dead by then":>15}'
              f' {(timers[0] - timers[-1]) * 50 / Step / max(1, len(timers) - 1):8.1f}  over {len(timers) * Step} frames')


if __name__ == '__main__':
    main()
