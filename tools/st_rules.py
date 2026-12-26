"""Play the ST original's own rules, on an emulated 68000 (Unicorn), and note its state after every pass.

Usage: st_rules.py OUT            the games tools/rules_check.mjs plays on the BBC: OUT is JSON
       st_rules.py HATARI         check this against the real thing: the same games in Hatari, on TOS 1.04

This runs the game's code from build/st/image.bin, from the start of a level: only drawing, the sound chip and TOS are
replaced. TOS 1.04's random numbers are too (seed * 3141592621 + 1, and the answer's bits 8-31), from a given seed. A bot
holds the joystick, so that games last, levels are finished and every rule's met.
"""
import json
import random
import sys
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_HOOK_INTR, UC_MODE_BIG_ENDIAN, Uc
from unicorn.m68k_const import (UC_CPU_M68K_M68000, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC, UC_M68K_REG_SR)

import scenes
import st
import stgfx

Return = b'\x4E\x75'
# drawing, all of it: clear, copy, tiles, sprites on and off, digits, the bar, an exit. &10CCE is after the map's made
Drawing = (0x10C46, 0x10CCE, 0x10D76, 0x10D90, 0x10E24, 0x10EAC, 0x11A4E, 0x11A54, 0x12662, 0x12738)
PlaySound, NewLevel, Title = 0x129A6, 0x1091C, 0x101D8
PassVsync, BonusVsync, DeadVsync = 0x109DA, 0x12714, 0x10A7E
Ticks = PassVsync, BonusVsync, DeadVsync                    # where time passes for a sound: starting a level takes none, here
Joystick, Key = 0x12C61, None
Level, Lives, Score, Time, Cheat = 0x15FBC, 0x15FC4, 0x15FBA, 0x15FD8, 0x15FC6
Dying, Finished, SoundOn, Sound = 0x12CF8, 0x12CFE, 0x12A00, 0x12C4C
Cells, Table, Owners = 0x130A4, 0x12DA0, 0x12D28
TosSeed = 0xEB0                                             # TOS 1.04's, for its random numbers
Vars, VarsEnd = SoundOn, 0x16100                           # all that a pass changes is between


class Game:
    """One game, from the start of `level` (from 0). step(stick) plays a pass; state() is what it left."""

    def __init__(self, level, seed, lives=4, key=lambda: 0):
        cpu = self.cpu = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        cpu.ctl_set_cpu_model(UC_CPU_M68K_M68000)
        cpu.mem_map(0, 0x100000)
        cpu.mem_map(0xFF0000, 0x10000)
        cpu.mem_write(stgfx.Text, stgfx.Image.read_bytes())
        for address in (*Drawing, PlaySound):
            cpu.mem_write(address, Return)
        self.seed, self.sounds, self.playing, self.over, self.bonus, self.key = seed, [], 0, False, 0, key
        self.put(Level, level, 4), self.put(Lives, lives), self.put(Score, 0)
        self.put(SoundOn, 0)
        cpu.hook_add(UC_HOOK_INTR, self.trap)
        cpu.hook_add(UC_HOOK_CODE, self.sound, begin=PlaySound, end=PlaySound)
        cpu.hook_add(UC_HOOK_CODE, self.title, begin=Title, end=Title)
        cpu.reg_write(UC_M68K_REG_SR, 0x2300)
        cpu.reg_write(UC_M68K_REG_A7, 0xF8000)
        self.pc = NewLevel
        self.run()

    def get(self, address, size=2):
        return int.from_bytes(self.cpu.mem_read(address, size), 'big')

    def put(self, address, value, size=2):
        self.cpu.mem_write(address, value.to_bytes(size, 'big'))

    def run(self):
        self.stopped = False
        self.cpu.emu_start(self.pc, 0xFFFFFE)
        assert self.stopped, f'stopped at {self.cpu.reg_read(UC_M68K_REG_PC):x}'

    def stop(self, pc):
        self.pc, self.stopped = pc, True
        self.cpu.emu_stop()

    def trap(self, cpu, number, _):
        pc = cpu.reg_read(UC_M68K_REG_PC)               # still the trap's
        cpu.reg_write(UC_M68K_REG_PC, pc + 2)
        function = self.get(cpu.reg_read(UC_M68K_REG_A7))
        if (number, function) == (46, 17):
            self.seed = (self.seed * 3141592621 + 1) & 0xFFFFFFFF
            cpu.reg_write(UC_M68K_REG_D0, self.seed >> 8)
        elif (number, function) == (46, 37):
            if self.playing and pc in Ticks:
                self.playing -= 1
                self.put(SoundOn, 0xFFFF if self.playing else 0)
            if pc == PassVsync:
                self.stop(pc + 2)
            self.bonus += pc == BonusVsync
        elif (number, function) == (33, 6):
            cpu.reg_write(UC_M68K_REG_D0, self.key())
        else:
            sys.exit(f'st_rules: trap {number}, function {function} at {pc:x}')

    def sound(self, *_):
        n = self.get(Sound, 4)
        self.sounds.append(n)
        self.playing = stgfx.SoundLengths[n]
        self.put(SoundOn, 0xFFFF)

    def title(self, *_):
        self.over = True
        self.stop(Title)

    def save(self):
        return (self.cpu.context_save(), bytes(self.cpu.mem_read(Vars, VarsEnd - Vars)), self.pc, self.seed, self.sounds,
                self.playing, self.over, self.bonus)

    def restore(self, saved):
        self.cpu.context_restore(saved[0])
        self.cpu.mem_write(Vars, saved[1])
        _, _, self.pc, self.seed, self.sounds, self.playing, self.over, self.bonus = saved

    def step(self, stick):
        self.sounds = []
        self.cpu.mem_write(Joystick, bytes([stick]))
        self.run()

    def sprite(self, i):
        e = bytes(self.cpu.mem_read(Table + 24 * i, 24))
        return [int.from_bytes(e[0x16:0x18], 'big') != 0, int.from_bytes(e[8:10], 'big'), int.from_bytes(e[10:12], 'big'),
                int.from_bytes(e[:4], 'big')]

    def state(self):
        """What the port should have too, as numbers: rules_check.mjs has the same, in the same order (Names)."""
        words = lambda address, count: [self.get(address + 2 * i) for i in range(count)]
        out = [self.get(Level, 4), self.get(Lives), self.get(Score), self.get(Time), self.get(Dying), self.seed & 0xFFF,
               self.get(0x12CF6), self.bonus, sum(1 << n for n in self.sounds)]
        out += words(0x12D00, 7) + list(self.cpu.mem_read(0x12C78, 7)) + words(0x12D58, 3)
        for i in (0, *range(1, 8), 19, 20, 21, 22):
            on, x, y, picture = self.sprite(i)
            out += [x, y, scenes.picture(picture, x) if on else 0]
        for i in range(8):
            on, x, y, _ = self.sprite(11 + i)
            out += [int(on), x, y, *words(Owners + 4 * i, 2)] if on else [0] * 5
        return out + list(self.cpu.mem_read(Cells, 240))


Names = (['level', 'lives', 'score', 'time', 'dying', 'seed', 'inflight', 'bonus', 'sounds']
         + [f'stun {i}' for i in range(7)] + [f'hits {i}' for i in range(7)] + [f'generator hits {i}' for i in range(3)]
         + [f'object {i} {n}' for i in range(12) for n in ('x', 'y', 'picture')]
         + [f'shot {i} {n}' for i in range(8) for n in ('on', 'x', 'y', 'owner', 'way')]
         + [f'cell {i % 20},{i // 20}' for i in range(240)])


class Bot:
    """Holds the joystick. It tries each thing it could do, plays on a little to see how that ends, and does the best."""

    Hold, After = 4, 46                                     # passes it holds a move for, and then stands firing

    def __init__(self, seed, silly):
        self.rng, self.silly, self.act, self.left = random.Random(seed), silly, 0, 0
        self.been, self.score = Counter(), 0                # how long it's been in each cell, since it last scored

    def distances(self, game):
        """How far each cell is from one worth being in: with something in line to shoot, or an exit."""
        cells = game.cpu.mem_read(Cells, 240)
        exits = [i for i, c in enumerate(cells) if c == 0xFE]
        things = [game.sprite(i) for i in (19, 20, 21)]
        targets = [g[2] // 16 * 20 + g[1] // 16 for g in things if g[0]]
        targets = targets or [(r[2] + 8) // 16 * 20 + (r[1] + 8) // 16 for r in map(game.sprite, range(1, 8)) if r[0]]
        far = {}
        for t in exits or targets:
            far[t] = 0 if exits else 2
            for step in () if exits else (-20, 20, -1, 1):
                n, away = t + step, 0
                while cells[n] == 0:
                    away += 1
                    far[n] = min(far.get(n, 99), 0 if away > 1 else 1)
                    n += step
        queue = deque(sorted(far, key=far.get))
        while queue:
            n = queue.popleft()
            for step in (-20, 20, -1, 1):
                if 0 <= n + step < 240 and cells[n + step] in (0, 0xFF) and far.get(n + step, 999) > far[n] + 1:
                    far[n + step] = far[n] + 1
                    queue.append(n + step)
        return far

    def stick(self, game):
        if self.left:
            self.left -= 1
            return self.act
        if self.rng.random() < self.silly:
            self.act, self.left = self.rng.choice((0, 1, 2, 4, 8, 5, 6, 9, 10)) | self.rng.choice((0, 0x80)), self.rng.randrange(20)
            return self.act
        far, saved, best = self.distances(game), game.save(), None
        level, score = game.get(Level, 4), game.get(Score)
        if score != self.score:
            self.been, self.score = Counter(), score
        self.been[(game.sprite(0)[2] + 8) // 16 * 20 + (game.sprite(0)[1] + 6) // 16] += 1
        for way in (0, 1, 2, 4, 8, 5, 6, 9, 10):
            for fire in (0x80, 0):
                for i in range(self.Hold + self.After):
                    game.step(way | fire if i < self.Hold else 0x80)
                    if i == self.Hold - 1:
                        _, x, y, _ = game.sprite(0)
                    if game.get(Dying) or game.over or game.get(Level, 4) != level:
                        break
                worth = self.rng.random()
                if game.get(Level, 4) != level:
                    worth += 5000
                elif game.get(Dying) or game.over:
                    worth -= 5000 - 10 * i
                else:
                    here = (y + 8) // 16 * 20 + (x + 6) // 16
                    off = min(16 * far.get(n, 40) + abs(x - n % 20 * 16 - 1) + abs(y - n // 20 * 16)
                              for n in (here, here - 20, here + 20, here - 1, here + 1))
                    worth += 30 * (game.get(Score) - score) - off - 2 * self.been[here]
                game.restore(saved)
                if best is None or worth > best:
                    best, self.act = worth, way | fire
        self.left = self.Hold - 1
        return self.act


def play(job):
    level, seed, passes, silly, eased = job
    game, bot = Game(level, seed), Bot(seed, silly)
    if eased == 1:                                          # two hits and its generators are gone, on its first level
        for i in range(3):
            game.put(0x12D58 + 2 * i, 2)
    if eased == 2:                                          # no robots are left to kill: the exit opens
        game.put(0x15AC2, 0)
    states, sticks = [game.state()], []
    for _ in range(passes):
        stick = bot.stick(game)
        sticks.append(stick)
        game.step(stick)
        if game.over:
            break
        states.append(game.state())
        if eased == 2 and states[-1][0] != level:
            break
    # each pass's: what's changed since the last, as place, value, place, value
    changes = [[n for i, (a, b) in enumerate(zip(was, now)) if a != b for n in (i, b)] for was, now in zip(states, states[1:])]
    return {'level': level, 'seed': seed, 'eased': eased, 'sticks': sticks, 'over': game.over, 'first': states[0],
            'changes': changes}, tally(states, game.over)


def tally(states, over):
    at = {n: i for i, n in enumerate(Names)}
    pairs = list(zip(states, states[1:]))
    return Counter({'passes': len(states), 'levels finished': sum(b[0] != a[0] for a, b in pairs),
                    'lives lost': sum(b[1] < a[1] for a, b in pairs), 'games over': int(over),
                    'exits opened': sum(b[at['sounds']] >> 9 & 1 for b in states),
                    'generators gone': sum(a[at[f'object {i} picture']] > 0 == b[at[f'object {i} picture']] for a, b in pairs
                                           for i in (8, 9, 10)),
                    'robots stunned': sum(b[at[f'stun {i}']] == 250 for b in states for i in range(7))})


def jobs():
    """Every level: played well with its generators weakened; as it is, with some carelessness; and only to leave it."""
    return [(level, 1000 + level * 77 + n, (1000, 400, 700)[n], (0, .02, 0)[n], (1, 0, 2)[n])
            for n in range(3) for level in range(stgfx.Levels)]


def in_hatari(job, at):
    """Play a level in Hatari, carry on from its memory here with the same joystick, and count the passes that differ."""
    level, seed = job
    start = st.Started + 100
    first, passes = start + 120, 400
    begin = {st.Started + 10: [f'w b ${st.Joystick + at:x} $80'], st.Started + 16: [f'w b ${st.Joystick + at:x} 0'],
             start: [f'w w ${Level + 2 + at:x} {(level - 1) % stgfx.Levels}', f'w w ${Finished + at:x} 1', f'w w ${Lives + at:x} 4',
                     f'w w ${Score + at:x} 0', f'w l ${TosSeed:x} {seed}']}
    keep = lambda i: [st.save(f'v{i}', SoundOn + at, VarsEnd - SoundOn), st.save(f's{i}', TosSeed, 4)]

    def load(game, run, i):
        """Its memory, with what's an address moved to where ours is: the sprites' pictures, and whose turn it is to walk."""
        data = bytearray(run[f'v{i}'])
        for a in (*(Table + 24 * n + k for n in range(23) for k in (0, 4)), 0x12C88, 0x15ACA, 0x15ACE):
            data[a - SoundOn:a - SoundOn + 4] = (int.from_bytes(data[a - SoundOn:a - SoundOn + 4], 'big') - at).to_bytes(4, 'big')
        for a, b in ((0x12C60, 0x12FC8), (Cells, Cells + 240), (0x15A7C, 0x15A84), (0x15ABC, 0x15AD2), (0x15E60, 0x15E62),
                     (Score, 0x15FDA)):                     # the variables, but no tables of addresses
            game.cpu.mem_write(a, bytes(data[a - SoundOn:b - SoundOn]))
        game.seed = int.from_bytes(run[f's{i}'], 'big')

    game, bot, sticks = Game(level, seed), Bot(seed, .02), []
    load(game, st.play({**begin, first: keep(0)}, first + 5), 0)
    for _ in range(passes):
        sticks.append(bot.stick(game))
        game.step(sticks[-1])
    theirs = st.play({**begin, **{first + i: keep(i) + [f'w b ${st.Joystick + at:x} {s}'] for i, s in enumerate(sticks)}},
                     first + passes + 5)
    # A pass there can take more than a frame, and a new level does: so play each here with the stick it had, and look for
    # what that leaves in the frames after.
    skip = Names.index('bonus'), Names.index('sounds')
    same = lambda state: [v for i, v in enumerate(state) if i not in skip]
    seen = []
    for i in range(passes):
        load(game, theirs, i)
        try:
            seen.append(same(game.state()))
        except AssertionError:                              # a picture that's no picture: halfway through a pass
            seen.append(None)
    load(game, theirs, 0)
    i = count = slow = 0
    while i < passes - 45:
        game.step(sticks[i])
        want = same(game.state())
        found = next((j for j in range(i + 1, min(i + 45, passes)) if seen[j] == want), None)
        if found is None:
            return level + 1, count, False, slow
        count, slow, i = count + 1, slow + (found > i + 1), found
    return level + 1, count, True, slow


def hatari():
    at = st.text_address() - stgfx.Text
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda job: in_hatari(job, at), [(l, 5000 + l) for l in (0, 12, 27, 38)]))
    for level, passes, good, slow in results:
        print(f'{"ok   " if good else "WRONG"} the ST\'s rules on our 68000 against Hatari, level {level}: {passes} passes the same'
              f'{"" if good else ", and then not"}; {slow} took it more than a frame')
    sys.exit(not all(r[2] for r in results))


def main():
    if sys.argv[1] == 'HATARI':
        hatari()
    with ProcessPoolExecutor() as pool:
        games, tallies = zip(*pool.map(play, jobs(), chunksize=1))
    text = json.dumps({'names': Names, 'games': games}, separators=(',', ':'))
    open(sys.argv[1], 'w').write(text)
    print(f'{len(games)} games:', ', '.join(f'{n} {what}' for what, n in sum(tallies, Counter()).items()))


if __name__ == '__main__':
    main()
