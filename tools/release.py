"""Zip the game's disc for giving out, named by its commit: OUT/robotz-YYYYMMDD-HHMM-xxxxx.zip, with the disc in it as .ssd.

Usage: release.py OUT        (after make: `make release` does both, and so does GitHub's build)

The time's the commit's, in UTC, then 5 digits of its hash, and "m" if the tree has changes. What's in the zip has the
commit's time too, so the same commit makes the same zip. Prints the name, and each file's SHA-256.
"""
import hashlib
import os
import subprocess
import sys
import zipfile
from pathlib import Path

Root = Path(__file__).resolve().parent.parent


def git(*args):
    return subprocess.run(['git', *args], cwd=Root, env={**os.environ, 'TZ': 'UTC'}, check=True, capture_output=True,
                          text=True).stdout.strip()


def main(out):
    when = git('log', '-1', '--format=%cd', '--date=format-local:%Y %m %d %H %M %S').split()
    name = f'robotz-{"".join(when[:3])}-{"".join(when[3:5])}-{git("rev-parse", "--short=5", "HEAD")}'
    name += 'm' if git('status', '--porcelain') else ''
    files = {f'{name}.ssd': (Root / 'build/robotz.ssd').read_bytes()}       # (what's in it: a README's to come)

    out.mkdir(parents=True, exist_ok=True)
    zipped = out / f'{name}.zip'
    with zipfile.ZipFile(zipped, 'w') as z:
        for file, data in files.items():
            entry = zipfile.ZipInfo(file, tuple(map(int, when)))
            entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(entry, data)
    print(name)
    for file, data in {**files, zipped.name: zipped.read_bytes()}.items():
        print(f'{hashlib.sha256(data).hexdigest()}  {file}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
