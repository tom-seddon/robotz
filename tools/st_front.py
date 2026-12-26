"""Run the ST original's titles, on an emulated 68000, for tools/front_check.mjs to compare the BBC's with.

Usage: st_front.py OUT      OUT is JSON

Each run is a chain of games that ended with some score. For each, the ST's code goes from the end of the game to the start
of the next, with a stick that's made up beforehand, and its high scores are noted at every frame it waits for. Its pages
are here too, from its own pictures in the port's colours.
"""
import base64
import json
import random
import sys

import numpy as np
from unicorn import UC_HOOK_CODE
from unicorn.m68k_const import UC_M68K_REG_PC

import export
import stgfx
from st_rules import Joystick, Return, Score, Title, Game

Start = 0x108D2                                             # a new game
Waits = {0x102E6, 0x1033A, 0x103E0, 0x103E8, 0x103F0, 0x103F8, 0x10400, 0x10408, 0x104C6}
Drawn = (0x10DA6, 0x10DD4, 0x10DF0, 0x10E0C, 0x127BE)       # the titles' pictures and letters
Names, Scores, Letter, Held = 0x16024, 0x16048, 0x1601E, 0x16022
Left, Right, Fire = 4, 8, 128


class Front(Game):
    def __init__(self):
        super().__init__(0, 1)
        for address in Drawn:
            self.cpu.mem_write(address, Return)
        self.cpu.hook_add(UC_HOOK_CODE, lambda *_: self.stop(Start), begin=Start, end=Start)

    def title(self, *_):
        pass

    def trap(self, cpu, number, _):
        pc = cpu.reg_read(UC_M68K_REG_PC)
        super().trap(cpu, number, _)
        if pc in Waits:
            self.notes.append(self.table())
            n = len(self.notes) - 1
            self.used.append(self.sticks[n] if n < len(self.sticks) else Fire * (n % 4 == 3))
            cpu.mem_write(Joystick, bytes([self.used[-1]]))

    def table(self):
        names = b''.join(bytes(self.cpu.mem_read(Names + 4 * i, 3)) for i in range(8))
        return [26 if c == 32 else c - 65 for c in names] + [self.get(Scores + 2 * i) for i in range(8)] + [self.get(Letter, 4)]

    def ended(self, score, sticks):
        self.notes, self.used, self.sticks, self.pc = [], [], sticks, Title
        self.put(Score, score)
        self.run()
        changes = [[n, note] for n, note in enumerate(self.notes) if not n or note != self.notes[n - 1]]
        return dict(score=score, sticks=self.used, table=changes)


def sticks(rng, long):
    """Held for a while each, mostly to pick letters; or left alone till everything's been round."""
    if long:
        return [0] * (51 + 451 + 451 + 51 + 200)
    out = []
    for _ in range(rng.randrange(8, 24)):
        out += [rng.choice((0, Left, Left, Right, Right, Fire, Fire, Left | Fire))] * rng.randrange(1, 40)
    return out


def pages(front):
    o, table = stgfx.Original(), export.front_table()
    y, x = np.indices((200, 320))
    show = lambda p: base64.b64encode(export.mode1(table[p, y & 3, x & 3]).tobytes()).decode()
    title = o.picture(stgfx.Title, 320, 200).astype(int)
    credits = title.copy()
    credits[32:182] = o.picture(stgfx.Credits, 320, 150)
    return dict(title=show(title), credits=show(credits))


def main():
    runs = []
    for seed in range(6):
        rng, front = random.Random(seed), Front()
        first = front.table()
        ends = [(0, 1)] if not seed else []
        ends += [(rng.choice((0, 150, 151, 200, 301, 449, 500, 501, 999, 12345, 65535, rng.randrange(700))), 0) for _ in range(7)]
        runs.append(dict(first=first, ends=[front.ended(score, sticks(rng, long)) for score, long in ends]))
    with open(sys.argv[1], 'w') as f:
        json.dump(dict(runs=runs, pages=pages(front)), f)
    ends = [e for r in runs for e in r['ends']]
    print(f'{len(ends)} games ended, {sum(len(e["sticks"]) for e in ends)} frames of titles, '
          f'{sum(e["table"][0][1][:24].count(26) > 0 for e in ends)} with a name to enter')


if __name__ == '__main__':
    main()
