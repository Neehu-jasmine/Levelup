"""The cherry-blossom island, the dog and the campfire of “Meet the developers” on the main page."""

import numpy as np
from PIL import Image

from boy import dog
from studio import rgb
from voxel import Scene, island, smooth_hills
from worlds import GREENS, stream, tree, tufts

PINKS = ["#ffd3ea", "#ff9fd0", "#f272b6", "#c94c97"]


def blossom_isle():
    """A cherry tree in flower on a wide island with a stream."""
    s = Scene(31)
    tops = island(s, 34, 5, 34, GREENS, "#75604c", ("#6b5a86", "#574a78", "#8b7396"), vines=0.35, long=20, hill=smooth_hills(31, 2))
    tree(s, -5, 5, 2, 20, 15, PINKS, "#5d3b4a")
    stream(s, tops, [(8, 6), (12, 38)], 3)
    tufts(s, tops, 190, ["#ffffff", "#ffb3dc", "#fff3a8"])
    return s


def pup():
    dog((0, 0, 0), 205, 1)


FRAMES = 12


def flame(width=30, height=40, dot=4):
    """A campfire in twelve frames, side by side. The noise climbs by one whole tile, so the loop has no seam."""
    pick = np.random.default_rng(5)
    tile = pick.random((FRAMES, 8))
    y, x = np.mgrid[0:height, 0:width]
    up, side = 1 - y / (height - 1), (x - (width - 1) / 2) / (width / 2)
    frames = []
    for n in range(FRAMES):
        sway = np.sin(2 * np.pi * (n / FRAMES - up)) * 0.16 * up
        row, column = (up * 9 - n) % FRAMES, (side + sway + 1) * 3.4
        i, j = row.astype(int), column.astype(int)
        u, v = column - j, row - i
        corner = lambda a, b: tile[(i + a) % FRAMES, (j + b) % 8]
        rough = (corner(0, 0) * (1 - u) + corner(0, 1) * u) * (1 - v) + (corner(1, 0) * (1 - u) + corner(1, 1) * u) * v
        body = 1 - np.abs(side + sway) / (0.95 * np.sqrt(np.clip(1 - up, 0, 1)) * (0.55 + 0.45 * np.minimum(up * 4 + 0.5, 1)) + 1e-3)
        heat = body * (1.15 - up * 0.75) - (rough - 0.25) * (0.35 + up * 1.1)
        picture = np.zeros((height, width, 4), np.uint8)
        for level, color in ((0.02, "#d8382c"), (0.16, "#f2661f"), (0.32, "#ff9d2e"), (0.5, "#ffd34d"), (0.7, "#fff6cf")):
            picture[heat > level] = (*rgb(color), 255)
        frames.append(picture)
    strip = Image.fromarray(np.concatenate(frames, 1))
    return strip.resize((strip.width * dot, strip.height * dot), Image.Resampling.NEAREST)
