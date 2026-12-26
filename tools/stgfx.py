"""The ST original's graphics and levels, decoded from the unpacked program (tools/st_unpack.py's build/st/image.bin).

Pictures are NumPy arrays of colour numbers, 0-15, [y, x]. A sprite's colour 0 is transparent (the ST makes its masks
from that at start-up, &10C46); its black is colour 10. Addresses: docs/st-original.md.
"""
import struct
from pathlib import Path

import numpy as np

Text = 0x10100
Image = Path('build/st/image.bin')
Levels = 42
Columns, Rows = 20, 12               # a level's tiles, 16 x 16 each
Tiles, MaxTiles = 0x168B6, 60
Maps = 0x13284
LevelData = 0x15AD2                  # 7 words a level
PlayerStarts = 0x15D1E               # 3 words a level: column, row, direction
Player, PlayerPoses = 0x186B6, 14    # 8 frames a pose, 2 pixels apart
Robots, RobotTypes = 0x1F6B6, 7      # 4 frames a type, 4 pixels apart
RobotIdle, RobotIdles = 0x212B6, (5, 5, 5, 4, 4, 4, 5)   # one frame each, on a 16-pixel boundary
Explosion, Explosions = 0x232B6, 4   # 4 frames each, 4 pixels apart
Shot = 0x242B6                       # 8 frames of 2 lines, 2 pixels apart
Generator, Generators = 0x243B6, 6
StatusBar = 0x26CF6
Title, Credits, ScoresFoot, ScoresHead = 0x271F6, 0x2EEF6, 0x34CB6, 0x36336     # 320 wide: 200, 150, 36 and 18 lines
ScoresFonts = 0x249B6, 0x25796       # A to Z, 0 to 9 and a space, 16 x 12
StatusDigits = 0x26576               # 3 fonts of 10, 16 x 8
Exits = 0x15E62                      # 4 words a level: column and row, twice
SoundBytes = (2259, 1126, 1051, 8417, 3189, 1816, 1180, 3325, 1241, 5336)   # from &36E76, 4,800 a second
SoundLengths = [-(-n * 50 // 4800) for n in SoundBytes]     # in passes
TitlePalette, FieldPalette, StatusPalette = 0x13016, 0x13036, 0x13056


class Original:
    def __init__(self, image=Image):
        self.data = Path(image).read_bytes()

    def word(self, address):
        return struct.unpack_from('>H', self.data, address - Text)[0]

    def bytes(self, address, length):
        return self.data[address - Text:address - Text + length]

    def palette(self, address):
        """16 colours as RGB, 0-255."""
        words = [self.word(address + 2 * i) for i in range(16)]
        return np.array([[((w >> s) & 7) * 255 // 7 for s in (8, 4, 0)] for w in words], np.uint8)

    def picture(self, address, width, height, stride=None):
        return planar(self.data, address - Text, width, height, stride)

    def tile(self, number):
        row, column = divmod(number, 20)
        return self.picture(Tiles + row * 0xA00 + column * 8, 16, 16, 160)

    def level_map(self, level):
        return np.frombuffer(self.bytes(Maps + level * Columns * Rows, Columns * Rows), np.uint8).reshape(Rows, Columns).astype(int)

    def level_picture(self, level):
        return np.block([[self.tile(t) for t in row] for row in self.level_map(level)])

    def level_data(self, level):
        names = ('robots', 'type', 'movedelay', 'shotdelay', 'hits', 'generators', 'generatorhits')
        return dict(zip(names, (self.word(LevelData + level * 14 + 2 * i) for i in range(7))))

    def sprite(self, address):
        return self.picture(address, 32, 16)


def planar(data, offset, width, height, stride=None):
    """Decode the ST's low resolution: 4 plane words for each 16 pixels."""
    stride = stride or width // 2
    lines = np.stack([np.frombuffer(data, '>u2', width // 4, offset + y * stride) for y in range(height)])
    planes = lines.reshape(height, width // 16, 4)
    bits = (planes[..., None] >> np.arange(15, -1, -1)) & 1
    return (bits * np.array([1, 2, 4, 8])[None, None, :, None]).sum(2).reshape(height, width).astype(np.uint8)
