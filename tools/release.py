"""Zip the game's disc for giving out, named by its commit: OUT/robotz-YYYYMMDD-HHMM-xxxxx.zip, with the disc in it as .ssd.

Usage: release.py OUT        (after make: `make release` does both, and so does GitHub's build)

tools/version.py has what the name means, and the disc shows it too (V, on the titles). What's in the zip has the commit's
time, so the same commit makes the same zip. Prints the name, and each file's SHA-256.
"""
import hashlib
import sys
import zipfile
from pathlib import Path

import version

Root = Path(__file__).resolve().parent.parent


def main(out):
    name = f'robotz-{version.version()}'
    if (Root / 'build/version.txt').read_text().strip() != version.version():
        sys.exit('The disc was built from something else: make it again')
    files = {f'{name}.ssd': (Root / 'build/robotz.ssd').read_bytes()}       # (what's in it: a README's to come)

    out.mkdir(parents=True, exist_ok=True)
    zipped = out / f'{name}.zip'
    with zipfile.ZipFile(zipped, 'w') as z:
        for file, data in files.items():
            entry = zipfile.ZipInfo(file, tuple(map(int, version.when())))
            entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(entry, data)
    print(name)
    for file, data in {**files, zipped.name: zipped.read_bytes()}.items():
        print(f'{hashlib.sha256(data).hexdigest()}  {file}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
