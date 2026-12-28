"""Draws the rock under the campfire of “Meet the developers”, from where Roshini's picture is cut off.

    cd art && uv run --python 3.13 --with pillow --with numpy python underside.py
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HOME = Path(__file__).resolve().parent.parent / "frontend" / "public" / "developers"
HIGH = 640
WATER = ((101, 113), (134, 236))
SHADE = ((37, 33, 70), (44, 37, 80), (56, 46, 96), (62, 40, 74), (74, 49, 92))
SUN = ((106, 64, 98), (150, 86, 108), (188, 104, 110), (218, 122, 115))
HAZE = np.array((78, 58, 134))
# Each layer of blocks: left and right end, how low it hangs, and how uneven its lower edge is.
LAYERS = ((78, 1486, 80, 26), (150, 1395, 165, 34), (250, 1270, 262, 40), (360, 1130, 362, 48), (505, 985, 458, 44), (600, 850, 545, 34))

rng = np.random.default_rng(11)


def tint(colour, deep, by=7):
    """One stone: its colour, a little different from the next one, and hazier further down."""
    haze = min(.62, deep / HIGH * .75)
    mixed = np.array(colour) * (1 - haze) + HAZE * haze + rng.integers(-by, by + 1)
    return tuple(int(c) for c in mixed.clip(0, 255))


def strip(draw, left, right, bottom, colour, top=0):
    """An upright row of stones with a dark lower edge."""
    y = bottom
    while y > top:
        high = int(rng.integers(26, 62))
        draw.rectangle((left, max(top, y - high), right - 1, y), tint(colour, y))
        y -= high
    draw.rectangle((left, bottom - 4, right - 1, bottom), tint([c * .62 for c in colour], bottom, 0))


def layer(draw, start, end, low, uneven):
    x = start
    middle = (start + end) / 2
    while x < end - 20:
        wide = int(rng.integers(64, 128))
        corner = x + wide * rng.uniform(.4, .65)
        # The rock hangs lowest in the middle.
        bottom = low + int(rng.integers(-uneven, uneven)) - int(abs(x + wide / 2 - middle) / (end - start) * 60)
        while wide > 0 and x < end:
            step = min(wide, int(rng.integers(15, 30)))
            lit = x >= corner
            colour = (SUN if lit else SHADE)[rng.integers(1 if lit else 0, 4 if lit else 5)]
            strip(draw, x, min(x + step, end), bottom + (4 if x < corner < x + step else 0), colour)
            x, wide = x + step, wide - step


def main():
    camp = np.asarray(Image.open(HOME / "camp.webp").convert("RGB")).astype(int)
    row = camp[-7:-1].mean(axis=0)
    wide = len(row)
    rock = Image.new("RGBA", (wide, HIGH))
    draw = ImageDraw.Draw(rock)
    for each in reversed(LAYERS):
        layer(draw, *each)
        # The layer above throws a shadow on this one.
        shadow = Image.new("RGBA", rock.size)
        shade = ImageDraw.Draw(shadow)
        for y in range(each[2]):
            shade.line((0, y, wide, y), (26, 20, 58, min(90, (each[2] - y) * 90 // 130)))
        rock.paste(Image.alpha_composite(rock, shadow), (0, 0), rock.getchannel("A"))
        draw = ImageDraw.Draw(rock)
    # The stones that the picture cuts through go on in their own colours.
    x = 0
    while x < wide:
        end = x + 1
        while end < wide and np.abs(row[end] - row[x:end].mean(axis=0)).max() < 13 and end - x < 34:
            end += 1
        colour = row[x:end].mean(axis=0)
        if colour[2] < 150 and end - x > 2:
            strip(draw, x, end, int(rng.integers(22, 70)), colour)
            draw.rectangle((x, 0, end - 1, 14), tuple(int(c) for c in colour))
        x = end
    # The painted water falls on, and thins out into spray.
    out = np.array(rock)
    for left, right in WATER:
        water = camp[-58:-1, left:right]
        fall = np.concatenate([water[::-1] if n % 2 == 0 else water for n in range(HIGH // 57 + 1)])[:HIGH]
        clear = np.clip((HIGH * .8 - np.arange(HIGH)) / (HIGH * .45), 0, 1)[:, None, None]
        behind = out[:, left:right].astype(float)
        out[:, left:right, :3] = np.where(behind[..., 3:] > 0, fall * clear + behind[..., :3] * (1 - clear), fall)
        out[:, left:right, 3] = np.maximum(behind[..., 3], 255 * clear[..., 0])
    picture = Image.fromarray(out)
    picture.save(HOME / "underside.webp", quality=84, method=6)
    picture.resize((wide // 2, HIGH // 2), Image.LANCZOS).save(HOME / "underside-half.webp", quality=84, method=6)


main()
