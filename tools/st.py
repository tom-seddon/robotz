"""Play the ST original in Hatari from Python: debugger commands at given frames, memory read back.

    run = play({1000: ['w b $1234 1'], 1200: [save('late', 0x1000, 0x20)]}, frames=1210)
    run['late']                      # those bytes

Frames are Hatari's VBLs from power-on, 50 a second. Runs are deterministic.
"""
import subprocess
import tempfile
from pathlib import Path

import st_unpack

Root = Path(__file__).resolve().parent.parent
RamSize = 0x100000
Started = 1800                       # by this frame TOS 1.04 has booted and the game shows its title (from 1600)
Joystick = 0x12C61                   # the interrupt handler's copy: bits 0-3 up, down, left, right; 7 fire


def save(name, address, length):
    return f'savebin @{name}.bin ${address:x} ${length:x}'


def play(events, frames, seconds=600):   # (seconds is only to end one that's stuck)
    (Root / 'build/st').mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=Root / 'build/st', prefix='play.') as where:
        # One breakpoint at a time, each script setting the next: Hatari tests every one at every instruction
        where, following = Path(where), []
        for frame, commands in sorted(events.items(), reverse=True):
            script = where / f'{frame}.ini'
            script.write_text('\n'.join(commands + following).replace('@', f'{where}/') + '\n')
            following = [f'b VBL = {frame} :once :quiet :file {script}']
        (where / 'main.ini').write_text('\n'.join(following) + '\n')
        done = subprocess.run([Root / 'tools/hatari.sh', str(seconds), '--parse', where / 'main.ini',
                               '--run-vbls', str(frames)], capture_output=True, text=True)
        if done.returncode:
            raise SystemExit(f'st.py: Hatari failed ({done.returncode}):\n{done.stdout}{done.stderr}')
        return {f.stem: f.read_bytes() for f in where.glob('*.bin')}


def text_address():
    """Where TOS loads the program's text: found by looking for the first level's map."""
    ram = play({Started: [save('ram', 0, RamSize)]}, Started + 5)['ram']
    maps = 0x13284 - st_unpack.Text
    found = ram.find(st_unpack.unpack()[maps:maps + 240])
    assert found > 0, f"the game isn't in memory at frame {Started}"
    return found - maps
