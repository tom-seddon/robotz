"""Fit the ST's ten sound samples to the BBC's sound chip, a fiftieth of a second at a time.

export.py uses table(). As a program: sounds.py OUT.wav    each of the ST's, and then ours, to listen to

Each frame is two tones and noise, or, where it's nearer (the chip's tones stop at 122 Hz), a tone and the chip's buzz: its
"periodic noise", a pulse at a fifteenth of the third tone's pitch. What's compared is the power at each pitch, by ear's
measure: compressed, so that the quiet parts count.
"""
import sys
import wave

import numpy as np

import stgfx

Rate, Clock = 4800, 125000                                  # the ST's samples; and the chip's, over a tone's period
Frame, Window, Size = 96, 192, 1024
Full = 105                                                  # a square wave this high is the chip's loudest: the loudest sample's
NoiseRates = 7812.5, 3906.25, 1953.125                      # white noise's three
Bands = np.unique(np.geomspace(40, 2400, 49).round())       # what's compared: 7 or so to the octave
Silent = 15


def samples():
    data, at = stgfx.Image.read_bytes(), 0x36E76 - stgfx.Text
    out = []
    for count in stgfx.SoundBytes:
        out.append(np.frombuffer(data[at:at + count], np.uint8).astype(float) - 128)
        at += count
    return out


Pitches = np.fft.rfftfreq(Size, 1 / Rate)
Edges = np.concatenate([[30], np.sqrt(Bands[1:] * Bands[:-1]), [2400]])
Which = np.digitize(Pitches, Edges) - 1


def banded(power):
    out = np.zeros((*power.shape[:-1], len(Bands)))
    for b in range(len(Bands)):
        chosen = power[..., Which == b]
        out[..., b] = chosen.sum(-1) if chosen.shape[-1] else 0
    return out


def spectrum(wave_):
    w = np.hanning(Window)
    return banded(np.abs(np.fft.rfft(wave_ * w, Size)) ** 2)


def harmonics(pitch, levels):
    """The bands of a wave 1 high (RMS) with harmonics at these amplitudes: averaged over its phase."""
    t = np.arange(Window) / Rate
    total = np.zeros(len(Bands))
    for k, level in levels:
        if k * pitch < Rate / 2:
            total += level ** 2 * (spectrum(np.cos(2 * np.pi * k * pitch * t)) + spectrum(np.sin(2 * np.pi * k * pitch * t)))
    return total


Periods = np.unique((Clock / np.geomspace(123, 2300, 90)).round().astype(int))
Tones = np.array([harmonics(Clock / n, [(k, 2 / np.pi * np.sqrt(2) / k) for k in range(1, 40, 2)]) for n in Periods])
Buzzes = np.unique((Clock / 15 / np.geomspace(33, 400, 60)).round().astype(int))
# a pulse, 1 in 15, of the same height as the tones: +-1 with the mean taken off
Buzz = np.array([harmonics(Clock / 15 / n, [(k, 4 / np.pi / k * abs(np.sin(np.pi * k / 15)) / np.sqrt(2)) for k in range(1, 80)])
                 for n in Buzzes])
_noise = np.array([spectrum(np.random.default_rng(i).standard_normal(Window)) for i in range(400)]).mean(0)
_centres = np.array([Bands.astype(float)])[0]
Noises = np.array([_noise * np.sinc(_centres / r) ** 2 * (Rate / r) for r in NoiseRates])

Ear = .3                                                    # power to this, for how loud it seems


def fit_frame(target, buzzing, last):
    """The best of tone + tone or buzz + noise: (error, period 1, level 1, period 2, level 2, noise, its level)."""
    seconds = (Buzz, Buzzes) if buzzing else (Tones, Periods)
    goal, levels = target ** Ear, (Full * 10 ** (-np.arange(16) / 10)) ** 2
    levels[Silent] = 0
    peak = target.sum()
    use = [i for i in range(16) if levels[i] < 8 * max(peak, 1) or i == Silent]
    loud = levels[use]

    def best(base, shapes, periods, was):
        """[shape, level] -> the least error, a small charge for a jump in pitch"""
        made = base + shapes[:, None] * loud[None, :, None]
        wrong = ((made ** Ear - goal) ** 2).sum(-1)
        if was:
            wrong = wrong * (1 + .06 * np.minimum(np.abs(np.log2(periods / was)), 1))[:, None]
        i, j = np.unravel_index(wrong.argmin(), wrong.shape)
        return wrong[i, j], periods[i], use[j], shapes[i] * loud[j]

    parts = [np.zeros(len(Bands))] * 3
    chosen = [None] * 3
    kinds = [(Tones, Periods, last[0]), (*seconds, last[1]), (Noises, np.arange(4, 7), None)]
    if buzzing:
        kinds[2] = None
    error = None
    for start in range(3):
        for i in ((0, 1, 2) if not start else (1, 0, 2)):   # each in turn, given the others, till it settles
            if kinds[i]:
                rest = sum(p for j, p in enumerate(parts) if j != i)
                error, period, level, parts[i] = best(rest, *kinds[i])
                chosen[i] = int(period), level
    return error, chosen[0], chosen[1], chosen[2] or (3, chosen[1][1])


def fit(sample):
    frames = -(-len(sample) // Frame)
    padded = np.concatenate([np.zeros(Frame // 2), sample, np.zeros(Window)])
    targets = [spectrum(padded[i * Frame:i * Frame + Window]) for i in range(frames)]
    best = None
    for buzzing in False, True:
        total, out, last = 0, [], (None, None)
        for target in targets:
            error, one, two, noise = fit_frame(target, buzzing, last)
            last = one[0] if one[1] < Silent else last[0], two[0] if two[1] < Silent else last[1]
            total += error
            out.append((*one, *two, *noise))
        if best is None or total < best[0]:
            best = total, buzzing, out
    return best[1], best[2], best[0] / sum(((t ** Ear) ** 2).sum() for t in targets)


def table():
    """Every sound's frames, 5 bytes each: tone and level, twice, and the noise's level and kind."""
    out = []
    for sample in samples():
        buzzing, frames, _ = fit(sample)
        rows = []
        for n1, v1, n2, v2, kind, vn in frames:
            if buzzing:
                v2, vn = Silent, v2
            rows.append((n1 & 15 | v1 << 4, n1 >> 4, n2 & 15 | v2 << 4, n2 >> 4, vn | kind << 4))
        out.append(rows)
    return out


def chip(rows, rate=48000):
    """What the chip does with a sound's rows, as samples."""
    step, out, phases, shift, noise = rate // 50, [], [0., 0., 0.], 0x4000, 0.
    level = lambda v: 0 if v == Silent else 10 ** (-v / 10)
    for a, b, c, d, e in rows:
        n = [a & 15 | b << 4, c & 15 | d << 4]
        kind = e >> 4
        speed = Clock / n[1] if kind == 3 else NoiseRates[kind - 4]
        waves = np.zeros(step)
        for i in 0, 1:
            t = phases[i] + np.arange(step) * Clock / n[i] / rate
            waves += level((a, c)[i] >> 4) * np.where(t % 1 < .5, 1, -1)
            phases[i] = t[-1] + Clock / n[i] / rate
        bits = np.empty(step)
        for j in range(step):
            noise += speed / rate
            while noise >= 1:
                noise -= 1
                new = shift & 1 if kind == 3 else (shift ^ shift >> 1) & 1
                shift = shift >> 1 | new << 14
            bits[j] = shift & 1
        out.append(waves + level(e & 15) * (2 * bits - (2 / 15 if kind == 3 else 1)))
    return np.concatenate(out)


def main():
    rate, parts = 48000, []
    for i, (sample, rows) in enumerate(zip(samples(), table())):
        parts += [np.repeat(sample / Full, rate // Rate), np.zeros(rate // 4), chip(rows), np.zeros(rate // 2)]
        print(i, 'buzz ' if rows[0][4] >> 4 == 3 else 'noise', f'{len(rows)} frames, {fit(sample)[2]:.0%} out;',
              ' '.join(f'{Clock / (r[0] & 15 | r[1] << 4):.0f}/{r[0] >> 4}+{Clock / (r[2] & 15 | r[3] << 4) / (15 if r[4] >> 4 == 3 else 1):.0f}/{r[2] >> 4}+n{r[4] >> 4}/{r[4] & 15}' for r in rows[::max(1, len(rows) // 6)]))
    data = (np.clip(np.concatenate(parts) / 3, -1, 1) * 32000).astype('<i2')
    with wave.open(sys.argv[1], 'wb') as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(rate), f.writeframes(data.tobytes())


if __name__ == '__main__':
    main()
