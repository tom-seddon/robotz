"""What this build's called, by its commit: YYYYMMDD-HHMM-xxxxx. The disc has it in, and the release's named by it.

Usage: version.py FILE       writes it there, if that's not what it says already (so that make has nothing to do)

The time's the commit's, in UTC, then 5 digits of its hash, and "m" if the tree has changes.
"""
import os
import subprocess
import sys
from pathlib import Path

Root = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(['git', *args], cwd=Root, env={**os.environ, 'TZ': 'UTC'}, check=True, capture_output=True,
                          text=True).stdout.strip()


def when():
    """The commit's time: year, month, day, hour, minute, second, as digits."""
    return git('log', '-1', '--format=%cd', '--date=format-local:%Y %m %d %H %M %S').split()


def version():
    time = when()
    changed = 'm' if git('status', '--porcelain') else ''
    return f'{"".join(time[:3])}-{"".join(time[3:5])}-{git("rev-parse", "--short=5", "HEAD")}{changed}'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    file = Path(sys.argv[1])
    try:
        now = version()
    except (OSError, subprocess.CalledProcessError):
        now = 'unknown'                                 # (not from a git checkout)
    if not file.exists() or file.read_text() != now + '\n':
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(now + '\n')
