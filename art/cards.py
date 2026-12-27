"""The pictures on the achievement cards, as small pixel art that the website enlarges with hard edges.

    cd art && uv run --python 3.13 --with bpy==5.3.1 --with pillow --with numpy python cards.py

The players are cut out of their own avatar pictures. The dog and the things beside them are cube
scenes like everything else here, made small at the end.
"""

import math
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

import boy
import studio
from studio import Sculpt

ART = Path(__file__).resolve().parent.parent / "frontend" / "public" / "art"
INK = (20, 16, 32)
COLORS = 40


def cut(picture):
    """Removes the paper behind a face, then every mark that isn't part of the player."""
    pixels = np.asarray(picture.convert("RGB")).astype(int)
    high, wide = pixels.shape[:2]
    paper = np.median(np.concatenate([pixels[:6].reshape(-1, 3), pixels[:120, :6].reshape(-1, 3)]), 0)
    near = np.abs(pixels - paper).sum(2) < 66
    behind = np.zeros((high, wide), bool)
    edge = [(y, x) for x in range(wide) for y in (0, high - 1)] + [(y, x) for y in range(high) for x in (0, wide - 1)]
    fill(near, behind, edge)
    solid = ~behind
    best = np.zeros_like(solid)
    left = solid.copy()
    while left.any():
        piece = np.zeros_like(solid)
        fill(left, piece, [tuple(np.argwhere(left)[0])])
        left &= ~piece
        if piece.sum() > best.sum():
            best = piece
    mask = Image.fromarray((best * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))  # the paper's glow
    mask.paste(Image.fromarray((best[-3:] * 255).astype(np.uint8)), (0, high - 3))
    cutout = picture.convert("RGBA")
    cutout.putalpha(mask)
    return cutout


def fill(open_, found, start):
    high, wide = open_.shape
    todo = deque(spot for spot in start if open_[spot])
    for spot in todo:
        found[spot] = True
    while todo:
        y, x = todo.popleft()
        for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= a < high and 0 <= b < wide and open_[a, b] and not found[a, b]:
                found[a, b] = True
                todo.append((a, b))


def pixels(picture, wide, cut_low=False):
    """Few pixels, few colours, hard edges and a dark outline. `cut_low` leaves the bottom open."""
    picture = picture.crop(picture.getbbox())
    tall = round(picture.height * wide / picture.width)
    # Colours must not mix with the empty part, so they are averaged by how solid each pixel is.
    small = np.asarray(picture.convert("RGBa").resize((wide, tall), Image.Resampling.BOX).convert("RGBA"))
    solid = small[..., 3] > 120
    flat = Image.fromarray(small[..., :3]).quantize(COLORS, dither=Image.Dither.NONE).convert("RGB")
    flat = np.asarray(ImageEnhance.Contrast(flat).enhance(1.06))
    board = np.zeros((tall + 2, wide + 2, 4), np.uint8)
    inside = np.zeros((tall + 2, wide + 2), bool)
    inside[1:-1, 1:-1] = solid
    board[1:-1, 1:-1][solid] = np.dstack([flat, np.full((tall, wide), 255, np.uint8)])[solid]
    beside = np.zeros_like(inside)
    for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        beside |= np.roll(inside, step, axis)
    board[beside & ~inside] = (*INK, 255)
    return Image.fromarray(board[: -1 if cut_low else None])


def shot(draw, wide, turn=0.0, lift=8):
    studio.clear()
    draw()
    studio.sun((0.3, 1.0, -0.5), "#fff1dc", 2.2, 10)
    studio.daybreak(warm=3.6, rim=2.0)
    return pixels(ImageEnhance.Color(studio.shoot(640, 640, (0, 0, 0), 12, lift, 24, turn=turn)).enhance(1.25), wide)


def dumbbell():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(-3.4, 0, -1.7), (3.4, 0, 1.7)], [0.42, 0.42], "#cfd8ea", me)
    for side in (-1, 1):
        for far, size, color in ((2.3, 2.1, "#e8383d"), (3.3, 1.7, "#b7222c"), (4.1, 1.1, "#ffcf3a")):
            x, z = side * far, side * far / 2
            s.tube([(x - 0.42, 0, z - 0.21), (x + 0.42, 0, z + 0.21)], [size, size], color, me)
    s.carve(0.16)


def shoe():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(-3.2, 0, -1.4), (0, 0, -1.6), (3.3, 0, -1.6)], [1.15, 1.2, 1.15], "#e8383d", me)
    s.tube([(-2.7, 0, -1), (-2.5, 0, 1.6)], [1.35, 1.25], "#e8383d", me)
    s.tube([(-2.2, 0, 0.6), (0.4, 0, -0.5), (2.2, 0, -1.1)], [1.25, 1.2, 1.0], "#ff5a4d", me)
    s.slab((0, 0, -2.7), (8.8, 2.7, 0.8), "#fff6e6", me, round_=0.3)
    s.slab((0, 0, -3.2), (8.8, 2.7, 0.35), "#33304f", me, round_=0.1)
    for n in range(4):
        s.slab((-0.9 + n * 0.75, -1.05, 0.62 - n * 0.36), (0.32, 0.9, 0.9), "#fff6e6", me, turn=(0, 30, 0), round_=0.05)
    s.tube([(-2.6, 0, 1.9), (-2.6, 0, 2.3)], [1.25, 1.25], "#fff6e6", me)
    s.carve(0.16)


def drop():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.ball((0, 0, -1.2), 2.9, "#2f9bf0", me)
    s.tube([(0, 0, 0.2), (0, 0, 2.0), (0.1, 0, 4.7)], [2.55, 1.6, 0.0], "#2f9bf0", me)
    s.tube([(-1.5, -2.1, -0.2), (-1.8, -1.95, -1.4), (-1.2, -2.0, -2.5)], [0.34, 0.42, 0.3], "#d9f6ff", me)
    for x, z, r in ((3.9, 1.8, 0.75), (-3.7, 2.6, 0.55), (3.6, -3.4, 0.5)):
        s.ball((x, 0, z), r, "#7fd4ff", me)
    s.carve(0.16)


def moon():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    points = [(math.cos(a) * 3.0, 0, math.sin(a) * 3.0) for a in (math.radians(d) for d in range(60, 301, 20))]
    size = [math.sin(math.pi * n / (len(points) - 1)) * 1.45 + 0.12 for n in range(len(points))]
    s.tube(points, size, "#ffe08a", me)
    for x, z, big in ((1.4, -0.7, 0.8), (2.9, 1.1, 1.1)):  # two sleepy letters
        for dz in (-1, 1):
            s.slab((x, 0, z + dz * big), (2 * big, 0.5, 0.42), "#ffffff", me, round_=0)
        s.tube([(x - 0.75 * big, 0, z - 0.8 * big), (x + 0.75 * big, 0, z + 0.8 * big)], [0.24, 0.24], "#ffffff", me)
    s.carve(0.15)


def flame():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.ball((0, 0, -1.9), (2.7, 1.8, 2.3), "#f2451f", me)
    s.tube([(-0.6, 0, -1), (0.9, 0, 1.6), (-0.3, 0, 4.8)], [2.3, 1.5, 0.0], "#f2451f", me)
    s.tube([(-1.9, 0, -1), (-2.6, 0, 0.8), (-2.0, 0, 2.5)], [1.2, 0.8, 0.0], "#f2451f", me)
    s.tube([(1.9, 0, -1), (2.9, 0, 0.4), (2.6, 0, 1.9)], [1.1, 0.7, 0.0], "#f2451f", me)
    s.ball((0, -1.0, -2.2), (1.9, 1.3, 1.7), "#ff9d1f", me)
    s.tube([(0, -1.0, -1.4), (0.5, -1.0, 0.5), (0, -0.9, 2.3)], [1.6, 1.0, 0.0], "#ff9d1f", me)
    s.ball((0, -1.9, -2.6), (1.1, 0.9, 1.1), "#fff0a0", me)
    s.tube([(0, -1.9, -2.2), (0, -1.8, 0)], [0.9, 0.0], "#fff0a0", me)
    s.carve(0.16)


def trophy():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    gold, deep = "#ffc93a", "#e8951a"
    s.slab((0, 0, -4), (4.6, 2.6, 1), "#33304f", me)
    s.slab((0, 0, -3.2), (3.2, 2, 0.7), deep, me)
    s.tube([(0, 0, -3), (0, 0, -1.2)], [0.55, 0.6], gold, me)
    s.tube([(0, 0, -1.4), (0, 0, 0.2), (0, 0, 3.4)], [0.8, 2.3, 2.75], gold, me)
    s.tube([(0, 0, 3.2), (0, 0, 3.7)], [2.95, 2.95], "#ffe681", me)
    for side in (-1, 1):
        s.tube([(side * 2.4, 0, 2.8), (side * 4.5, 0, 2.6), (side * 4.1, 0, 0.4), (side * 1.8, 0, -0.2)], [0.4] * 4, deep, me)
    for around in range(5):
        a = math.radians(90 + around * 72)
        s.tube([(0, -2.75, 1.6), (math.cos(a) * 1.25, -2.65, 1.6 + math.sin(a) * 1.25)], [0.6, 0.1], "#fffbe0", me)
    s.carve(0.16)


def dog():
    boy.dog((0, 0, -4), turn=150, scale=1.75)


if __name__ == "__main__":
    for avatar in ("headband", "headphones"):
        for mood in ("happy", "fierce", "ready"):
            pixels(cut(Image.open(ART / f"{avatar}-{mood}.webp")), 140, cut_low=True).save(ART / f"card-{avatar}-{mood}.webp", lossless=True)
        whole = Image.open(ART / f"avatar-{avatar}.webp").convert("RGBA")
        whole = whole.crop(whole.getbbox())
        bust = whole.crop((0, 0, whole.width, round(whole.height * 0.43)))
        pixels(bust, 135, cut_low=True).save(ART / f"card-{avatar}-proud.webp", lossless=True)
    for draw, wide in ((dumbbell, 70), (shoe, 70), (drop, 52), (moon, 60), (flame, 50), (trophy, 62), (dog, 46)):
        shot(draw, wide).save(ART / f"card-{draw.__name__}.webp", lossless=True)
        print(draw.__name__, flush=True)
