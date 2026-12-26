"""The titles in 4 colours, black, blue, red and white, with nothing dithered.

Usage: titles.py OUT.png      each page, the ST's beside ours

The ST's pictures are dithered themselves, so a table from its colours to ours leaves specks. Lines and lettering do go by
a table; the robot is blurred and then split into tones; the logo goes from white to blue to red by whole lines, over more
lines than the ST's does; and the badge is drawn afresh, as it's too small for its shading to survive.
"""
import sys

import numpy as np

import stgfx

Black, Blue, Red, White = range(4)                          # logical colours
# The ST's: 1 bright orange, 2-3 blues, 4-7 orange to dark red, 8-15 dark purple to white
Lines = np.array([0, 2, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1, 3, 3, 3, 3])
Purple = np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8])      # how light
Orange = np.array([0, 0, 0, 0, 3, 2.5, 1.6, .6, 0, 0, 0, 0, 0, 0, 0, 0])
Height = 200
LogoTop, CreditsLines = 32, 150                             # what the credits change
FootTop = 164
# The high scores' letters, by line: the best's, then the others'. The lines near the top are as the logo's are; the third
# one's in the middle stroke of an S or an E, which is lost if it's all one colour
Striped = np.array([line in (0, 2, 5) for line in range(12)])
Inks = np.array([np.where(Striped, Red, White), np.where(Striped, Blue, Red)])


def blur(values):
    for axis in (0, 1):
        values = (np.roll(values, 1, axis) + 2 * values + np.roll(values, -1, axis)) / 4
    return values


def areas(picture, diagonal):
    """Each area of one colour: a mask."""
    height, width = picture.shape
    around = [(j, i) for j in (-1, 0, 1) for i in (-1, 0, 1) if (j or i) and (diagonal or not (j and i))]
    seen = np.zeros(picture.shape, bool)
    for start in np.ndindex(picture.shape):
        if seen[start]:
            continue
        area, todo = np.zeros(picture.shape, bool), [start]
        seen[start] = True
        while todo:
            y, x = todo.pop()
            area[y, x] = True
            for j, i in around:
                at = y + j, x + i
                if 0 <= at[0] < height and 0 <= at[1] < width and not seen[at] and picture[at] == picture[start]:
                    seen[at] = True
                    todo.append(at)
        yield area


def robot(picture):
    """Its tones, without the specks: they take the colour round them."""
    light, warm = blur(Purple[picture].astype(float)), blur(Orange[picture])
    made = np.where((warm >= 1) & (warm > light), Red, np.where(light >= 4.6, White, np.where(light >= 1.6, Blue, Black)))
    for area in list(areas(made, True)):
        colour = made[area][0]
        if area.sum() < (8 if colour == White else 3):
            near = np.any([np.roll(area, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-1, 0, 1)], 0) & ~area
            made[area] = np.bincount(made[near]).argmax()
    return made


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
    lines = (y < 39) | (x < 12) | (x >= 308) | ((y >= 164) & (y < 169) & ((x < 72) | (x >= 231)))
    title = np.where(lines, Lines[first], robot(np.where(lines, 0, first)))
    badge(first, title)

    # the logo's what's outlined in bright orange and isn't the first page's
    changed = second != first
    outline = changed & (second == 1)
    logo = outline.copy()
    for area in areas(outline.astype(int), False):
        if not outline[area][0] and not area[0, 0] and changed[area].mean() > .5:
            logo |= area
    return title, np.where(logo, np.where(outline, Red, logo_ink()[:, None]), title)


def scores(original):
    """The high scores' heading, 18 lines, and foot, 36."""
    head, foot = original.picture(stgfx.ScoresHead, 320, 18), original.picture(stgfx.ScoresFoot, 320, 36)
    made = Lines[foot]
    top = np.flatnonzero((foot[:, 209:] > 0).any(1))[0]
    badge(foot[top:], made[top:])
    return Lines[head], made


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
