"""Cuts the four training buddies' heads out of the character sheet for figure/heads.json.

    python art/heads.py path/to/sheet.png

The bodies are drawn in code (frontend/figure/sprite.ts) so they can do every exercise.
"""

import json
import string
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

CELL = 3  # sheet pixels in one pixel of a head
COLORS = 30
INK = (13, 13, 24)
LETTERS = string.ascii_lowercase + string.ascii_uppercase
# The box round each head on the sheet, the parts of it that belong to the body, and where the chin
# meets the neck, all in sheet pixels. `scarf` keeps only the light cloth below the chin.
HEADS = {
    "kai": {
        "box": (138, 132, 354, 288),
        "cut": [(188, 263, 258, 290), (240, 276, 354, 290)],
        "neck": (293, 272),
    },
    "hana": {
        "box": (471, 141, 690, 315),
        "cut": [(576, 283, 690, 316), (549, 285, 580, 316)],
        "neck": (636, 280),
    },
    "aira": {"box": (834, 165, 1002, 339), "cut": [], "neck": (948, 288), "scarf": True},
    "ryo": {
        "box": (1161, 156, 1338, 309),
        "cut": [(1161, 280, 1216, 318), (1305, 300, 1338, 318)],
        "neck": (1258, 282),
    },
}


def touching(there: np.ndarray, start: tuple) -> np.ndarray:
    """Everything joined to one cell, which leaves the specks round a head behind."""
    there = there.copy()
    there[0], there[-1], there[:, 0], there[:, -1] = (
        False,
        False,
        False,
        False,
    )  # np.roll wraps round
    seen = np.zeros(there.shape, bool)
    seen[start] = True
    while True:
        wider = seen.copy()
        for axis in (0, 1):
            for step in (1, -1):
                wider |= np.roll(seen, step, axis)
        wider &= there
        if (wider == seen).all():
            return seen
        seen = wider


def few_colors(colors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Picks colours far apart first, so a small bright part such as a headband keeps its own."""
    colors = colors.astype(float)
    centers = [np.median(colors, axis=0)]
    while len(centers) < COLORS:
        far = np.min([((colors - center) ** 2).sum(1) for center in centers], axis=0)
        centers.append(colors[far.argmax()])
    for _ in range(12):
        nearest = ((colors[:, None] - np.array(centers)) ** 2).sum(2).argmin(1)
        centers = [
            np.median(colors[nearest == n], axis=0) if (nearest == n).any() else center
            for n, center in enumerate(centers)
        ]
    return np.array(centers).round().astype(int), nearest


def outside(picture: np.ndarray) -> np.ndarray:
    """The dark teal paper and the white sticker line: everything reachable from the edge."""
    light = picture.min(axis=2) > 165
    red, green, blue = (picture[..., i].astype(int) for i in range(3))
    paper = (green - red > 9) & (blue - red > 9) & (green < 75)
    open_ = light | paper
    seen = np.zeros(open_.shape, bool)
    high, wide = open_.shape
    queue = deque(
        (y, x)
        for y in range(high)
        for x in range(wide)
        if (y in (0, high - 1) or x in (0, wide - 1)) and paper[y, x]
    )
    for at in queue:
        seen[at] = True
    while queue:
        y, x = queue.popleft()
        for y2, x2 in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= y2 < high and 0 <= x2 < wide and open_[y2, x2] and not seen[y2, x2]:
                seen[y2, x2] = True
                queue.append((y2, x2))
    return seen


def head(sheet: np.ndarray, box: tuple, cut: list, neck: tuple, scarf: bool = False) -> dict:
    left, top, right, bottom = box
    margin = 12
    area = sheet[top - margin : bottom + margin, left - margin : right + margin]
    gone = outside(area)[margin:-margin, margin:-margin]
    picture = area[margin:-margin, margin:-margin].copy()
    body = np.zeros(gone.shape, bool)
    for x1, y1, x2, y2 in cut:
        body[max(0, y1 - top) : y2 - top, max(0, x1 - left) : x2 - left] = True
    rows, columns = picture.shape[0] // CELL, picture.shape[1] // CELL
    small = np.zeros((rows, columns, 3), np.uint8)
    there = np.zeros((rows, columns), bool)
    for y in range(rows):
        for x in range(columns):
            tile = np.s_[y * CELL : (y + 1) * CELL, x * CELL : (x + 1) * CELL]
            keep = ~gone[tile]
            if keep.sum() * 2 > CELL * CELL:
                there[y, x] = True
                small[y, x] = np.median(picture[tile][keep], axis=0)
    cut_off = body[1::CELL, 1::CELL][:rows, :columns]
    line = np.zeros(there.shape, bool)  # where the head was joined to the body
    for axis in (0, 1):
        for step in (1, -1):
            line |= np.roll(there & cut_off, step, axis)
    there &= ~cut_off
    small[line & there] = INK
    chin = (neck[1] - top) // CELL
    if scarf:
        cloth = touching(there & (small.min(axis=2) > 105), (chin + 3, (neck[0] - left) // CELL))
        edge = np.zeros(there.shape, bool)
        for axis in (0, 1):
            for step in (1, -1):
                edge |= np.roll(cloth, step, axis)
        edge[: chin + 1] = False
        there[chin + 1 :] = (cloth | edge)[chin + 1 :]
        small[edge & ~cloth] = INK
    there = touching(there, (chin - 4, (neck[0] - left) // CELL))
    colors, nearest = few_colors(small[there])
    letters = np.full((rows, columns), " ")
    letters[there] = [LETTERS[n] for n in nearest]
    return {
        "colors": [f"#{red:02x}{green:02x}{blue:02x}" for red, green, blue in colors],
        "neck": [round((neck[0] - left) / CELL), round((neck[1] - top) / CELL)],
        "rows": ["".join(row) for row in letters],
    }


if __name__ == "__main__":
    sheet = np.array(Image.open(sys.argv[1]).convert("RGB"))
    heads = {name: head(sheet, **where) for name, where in HEADS.items()}
    path = Path(__file__).parent.parent / "frontend/figure/heads.json"
    path.write_text(json.dumps(heads, indent=1) + "\n")
