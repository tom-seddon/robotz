"""The titles in 4 colours, black, blue, red and white, with only the robot dithered.

Usage: titles.py OUT.png      each page, the ST's beside ours

Lines and lettering are solid: dithered, they look busy. PROJECT, its badge and the border are blue with a white edge. The ST
draws each of its letters as a stroke with two outlines, which run together in 4 colours, so only the stroke's kept; and the
badge is drawn afresh, as it's too small for its shading to survive. The robot's shading is dithered, as the ST's own is. The
logo goes from white to blue to red by whole lines, over more lines than the ST's does.
"""
import sys

import numpy as np

import stgfx

Black, Blue, Red, White = range(4)                          # logical colours
# The ST's: 1 bright orange, 2-3 blues, 4-7 orange to dark red, 8-15 dark purple to white
Heading = np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 3, 3, 3, 3])     # HIGH SCORE's: only purples
# The robot's: two of ours, and how many sixteenths of the second. Purples from blue to white, oranges in red
Ramps = {4: (0, 2, 12), 5: (0, 2, 10), 6: (0, 2, 8), 7: (0, 2, 4), 8: (0, 1, 4), 9: (0, 1, 8), 10: (1, 1, 0), 11: (1, 3, 4),
         12: (1, 3, 8), 13: (1, 3, 12), 14: (3, 3, 0), 15: (3, 3, 0)}
Order = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
Height = 200
LogoTop, CreditsLines = 32, 150                             # what the credits change
FootTop = 164
# The high scores' letters, by line: the best's, then the others'. The lines near the top are as the logo's are; the third
# one's in the middle stroke of an S or an E, which is lost if it's all one colour
Striped = np.array([line in (0, 2, 5) for line in range(12)])
Inks = np.array([np.where(Striped, Red, White), np.where(Striped, Blue, Red)])


def areas(picture):
    """Each area of one colour: a mask."""
    height, width = picture.shape
    seen = np.zeros(picture.shape, bool)
    for start in np.ndindex(picture.shape):
        if seen[start]:
            continue
        area, todo = np.zeros(picture.shape, bool), [start]
        seen[start] = True
        while todo:
            y, x = todo.pop()
            area[y, x] = True
            for j, i in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                at = y + j, x + i
                if 0 <= at[0] < height and 0 <= at[1] < width and not seen[at] and picture[at] == picture[start]:
                    seen[at] = True
                    todo.append(at)
        yield area


def robot(picture):
    y, x = np.indices(picture.shape)
    made = np.zeros(picture.shape, int)
    for colour, (low, high, sixteenths) in Ramps.items():
        made = np.where(picture == colour, np.where(Order[y & 3, x & 3] < sixteenths, high, low), made)
    return made


def spread(mask, corners=True):
    """The mask and what's next to it."""
    wide = np.pad(mask, 1)
    around = [(j, i) for j in (-1, 0, 1) for i in (-1, 0, 1) if corners or not (j and i)]
    return np.any([np.roll(wide, by, (0, 1)) for by in around], 0)[1:-1, 1:-1]


def edged(mask):
    """White where it's next to something else, and blue inside."""
    return np.where(mask, np.where(spread(~mask), White, Blue), Black)


def project(picture, made):
    """PROJECT and its badge, blue with a white edge. `picture` starts with the badge's top line."""
    letters = np.s_[1:31, 70:211]
    ours = picture[letters]
    inside = ~next(areas(np.pad(ours > 0, 1)))[1:-1, 1:-1]  # the letters, with their holes
    for _ in range(2):                                      # without the outer outline, and the dark line in that
        inside = ~spread(~inside, corners=False)
    dark, strokes = inside & (ours >= 7), np.zeros(ours.shape, bool)
    for area in areas(dark):
        if dark[area][0] and area.sum() > 60:
            strokes |= area
    # what's under 3 pixels wide is only the gaps in letters
    whole = np.all([np.roll(strokes, (-j, -i), (0, 1)) for j in range(2) for i in range(3)], 0)
    strokes = np.any([np.roll(whole, (j, i), (0, 1)) for j in range(2) for i in range(3)], 0)
    made[letters] = np.where(strokes, Blue, np.where(spread(strokes), White, Black))
    badge(picture, made)


def badge(picture, made):
    """The X in its circle, 35 pixels by 33 lines, at the right of the maker's name. `picture` starts with its line."""
    y, x = np.indices((33, 35)) - np.array([16, 17])[:, None, None]
    ring = np.flatnonzero(picture[16, 209:220] > 0)[0] + 209
    from_centre, from_x = np.hypot(y, x), np.minimum(abs(y - x), abs(y + x))
    shape = np.where((from_centre > 15.7) & (picture[:33, ring:ring + 35] > 0), White, Black)
    shape[from_centre < 12.2] = Blue
    shape[(from_x <= 3.4 - from_centre / 4) & (from_centre < 11.5)] = White
    made[:33, ring:ring + 35] = np.where(from_centre < 17.6, shape, made[:33, ring:ring + 35])


def logo_ink():
    """By line: white, more and more lines of blue, blue, more and more of red, and red."""
    ink, owed = np.full(Height, White), 0
    for first, last, before, after in ((74, 100, White, Blue), (114, 138, Blue, Red)):
        ink[first:] = before
        for y in range(first, last):
            owed += (y - first + 1) / (last - first + 1)
            if owed >= 1:
                ink[y], owed = after, owed - 1
        ink[last:], owed = after, 0
    return ink


def st_pages(original):
    first = original.picture(stgfx.Title, 320, Height).astype(int)
    second = first.copy()
    second[LogoTop:LogoTop + CreditsLines] = original.picture(stgfx.Credits, 320, CreditsLines)
    return first, second


def pages(original):
    """The title and the credits, 320 x 200 logical colours."""
    first, second = st_pages(original)
    y, x = np.indices(first.shape)
    top, presents = y < 39, (y >= 33) & (y < 39) & (x >= 130) & (x < 179)
    lines = top | (x < 12) | (x >= 308) | ((y >= 164) & (y < 169) & ((x < 72) | (x >= 231)))
    border = lines & (first > 0) & ~presents
    border[:33, 70:250] = False                             # PROJECT and its badge
    title = np.where(lines, edged(border), robot(first))
    title[presents & (first > 0)] = White
    project(first, title)

    # the logo's what's outlined in bright orange and isn't the first page's
    changed = second != first
    outline = changed & (second == 1)
    logo = outline.copy()
    for area in areas(outline):
        if not outline[area][0] and not area[0, 0] and changed[area].mean() > .5:
            logo |= area
    return title, np.where(logo, np.where(outline, Red, logo_ink()[:, None]), title)


def scores(original):
    """The high scores' heading, 18 lines, and foot, 36."""
    head, foot = original.picture(stgfx.ScoresHead, 320, 18), original.picture(stgfx.ScoresFoot, 320, 36)
    made = np.zeros(foot.shape, int)
    top = np.flatnonzero((foot[:, 212:] > 0).any(1))[0]
    project(foot[top:], made[top:])
    return Heading[head], made


def main():
    from PIL import Image
    original = stgfx.Original()
    colours = np.array([[0, 0, 0], [0, 0, 255], [255, 0, 0], [255, 255, 255]], np.uint8)
    st = original.palette(stgfx.TitlePalette)
    first, second = st_pages(original)
    title, credits = pages(original)
    theirs, ours = np.zeros((2, Height, 320), int)
    theirs[:18], theirs[FootTop:] = original.picture(stgfx.ScoresHead, 320, 18), original.picture(stgfx.ScoresFoot, 320, 36)
    ours[:18], ours[FootTop:] = scores(original)
    for row in range(8):
        text = 'ZITPBFDEBLIZGODJIPWUZSKW'[row * 3:row * 3 + 3] + f'{500 - 50 * row:05}'
        for i, letter in enumerate(text):
            x, y = (64 if i < 3 else 128) + 16 * i, 25 + 15 * row
            glyph = ord(letter) - 65 if i < 3 else 26 + int(letter)
            theirs[y:y + 12, x:x + 16] = original.picture(stgfx.ScoresFonts[row > 0] + 96 * glyph, 16, 12)
            solid = original.picture(stgfx.ScoresFonts[0] + 96 * glyph, 16, 12) > 0
            ours[y:y + 12, x:x + 16] = np.where(solid, Inks[int(row > 0)][:, None], 0)
    sheet = np.vstack([np.hstack([st[a], colours[b]]) for a, b in ((first, title), (second, credits), (theirs, ours))])
    Image.fromarray(sheet).resize((1920, 1800), Image.NEAREST).save(sys.argv[1])


if __name__ == '__main__':
    main()
