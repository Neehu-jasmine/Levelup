"""The small pictures on the daily quests, and the scroll on their achievement cards.

    cd art && uv run --python 3.13 --with bpy==5.3.1 --with pillow --with numpy python quests.py

Water, walking, workouts and sleep use the pictures that cards.py makes.
"""

import math
import sys

import studio
from cards import ART, shot
from studio import Sculpt

INK = "#33304f"


def stretching():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.slab((0, 0, -4), (9, 3.4, 0.7), "#7a55d6", me)
    s.tube([(-0.4, 0, -2.6), (0, 0, 0.6)], [1.15, 1.05], "#ff6a4d", me)
    s.ball((0.7, 0, 2.6), 1.25, "#f2b58a", me)
    s.ball((0.6, 0.1, 3.3), (1.35, 1.35, 0.9), "#3a2418", me)
    for side in (-1, 1):
        s.tube([(side * 0.8, 0, 0.6), (side * 2.6, 0, 2.6), (side * 1.4 + 0.8, 0, 4.7)], [0.5, 0.45, 0.4], "#f2b58a", me)
        s.tube([(side * 0.6, 0, -2.6), (side * 3.9, -0.4, -3.1)], [0.75, 0.6], "#2f3f86", me)
        s.ball((side * 4.3, -0.5, -2.8), 0.7, "#ffffff", me)
    s.carve(0.15)


def meditation():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    for turn, color, tall in ((-62, "#e05a9c", 4.2), (62, "#e05a9c", 4.2), (-32, "#ff86b8", 5.2), (32, "#ff86b8", 5.2), (0, "#ffc0d8", 6)):
        a = math.radians(turn)
        tip = (math.sin(a) * tall, 0, math.cos(a) * tall - 2.6)
        mid = (math.sin(a) * tall * 0.5, 0, math.cos(a) * tall * 0.5 - 2.6)
        s.tube([(0, 0, -2.6), mid, tip], [0.6, 1.45, 0.0], color, me)
    s.ball((0, 0, -3), (3.6, 2, 0.8), "#4fae5a", me)
    s.ball((0, -1.3, -1.7), 0.8, "#ffd23f", me)
    s.carve(0.16)


def star():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    for around in range(5):
        a = math.radians(90 + around * 72)
        s.tube([(0, 0, 0), (math.cos(a) * 4.6, 0, math.sin(a) * 4.6)], [2.1, 0.35], "#ffc93a", me)
    s.ball((-0.7, -1.7, 0.8), 0.7, "#fff6c8", me)
    s.carve(0.16)


def book():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    for side in (-1, 1):
        s.slab((side * 2.3, 0.4, -0.2), (4.6, 0.5, 6.4), "#2f6fd6", me, turn=(0, 0, side * -14), round_=0.1)
        s.slab((side * 2.1, -0.2, 0), (4.1, 0.6, 5.7), "#fff6e0", me, turn=(0, 0, side * -14), round_=0.1)
        for n in range(3):
            s.slab((side * 2.1, -0.65, 1.5 - n * 1.4), (2.6, 0.3, 0.4), "#b9a88a", me, turn=(0, 0, side * -14), round_=0)
    s.slab((0.9, -0.8, -1.4), (0.7, 0.3, 5), "#e8383d", me, round_=0)
    s.carve(0.16)


def food():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.ball((-1.1, 0, -0.8), (2.4, 2.2, 2.9), "#e8383d", me)
    s.ball((1.1, 0, -0.8), (2.4, 2.2, 2.9), "#e8383d", me)
    s.tube([(0, 0, 1.4), (0.3, 0, 3.4)], [0.35, 0.3], "#6b3f1f", me)
    s.tube([(0.4, 0, 2.6), (1.7, 0, 3.5), (3.2, 0, 3.6)], [0.3, 0.95, 0.0], "#5cc24a", me)
    s.ball((-1.9, -1.8, 0.6), (0.6, 0.4, 0.9), "#ffd0c0", me)
    s.carve(0.16)


def sun():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.ball((0, 0, 0), 2.4, "#ffc93a", me)
    for around in range(8):
        a = math.radians(around * 45)
        s.tube([(math.cos(a) * 3.2, 0, math.sin(a) * 3.2), (math.cos(a) * 4.7, 0, math.sin(a) * 4.7)], [0.55, 0.45], "#ff9d1f", me)
    s.ball((-0.8, -1.9, 0.8), 0.6, "#fff6c8", me)
    s.carve(0.16)


def brush():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(-3.8, 0, -3.8), (2.6, 0, 2.6)], [0.75, 0.75], "#2fb6a6", me)
    s.tube([(2.2, 0, 2.2), (4.2, 0, 4.2)], [0.85, 0.85], "#e8fffb", me)
    for n in range(3):
        s.tube([(2.2 + n * 0.8, 0, 2.2 + n * 0.8), (0.7 + n * 0.8, 0, 3.7 + n * 0.8)], [0.5, 0.45], "#ffffff" if n != 1 else "#6fd3ff", me)
    s.carve(0.15)


def music():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    for x in (-2.4, 2.4):
        s.ball((x - 0.7, 0, -3), (1.5, 1.1, 1.15), "#b784ff", me)
        s.tube([(x + 0.4, 0, -2.8), (x + 0.4, 0, 3)], [0.42, 0.42], "#b784ff", me)
    s.tube([(-2, 0, 2.9), (2.8, 0, 3.7)], [0.75, 0.75], "#8a55e0", me)
    s.carve(0.15)


def heart():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    for side in (-1, 1):
        s.ball((side * 1.8, 0, 1.4), 2.2, "#ff4d6d", me)
        s.tube([(side * 1.7, 0, 0.8), (0, 0, -3.9)], [2.2, 0.2], "#ff4d6d", me)
    s.ball((-2.1, -1.8, 2), (0.7, 0.5, 0.7), "#ffd6de", me)
    s.carve(0.16)


def leaf():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(-2.6, 0, -2.4), (0.2, 0, 0.3), (3.8, 0, 3.9)], [0.9, 2.7, 0.0], "#5cc24a", me)
    s.tube([(-4.3, 0, -4.1), (-2, -0.9, -1.8), (2.1, -1.9, 2.2)], [0.4, 0.4, 0.25], "#2f7f3a", me)
    s.carve(0.16)


def phone():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.slab((0, 0, 0), (4.6, 1, 8.2), INK, me, round_=0.4)
    s.slab((0, -0.5, 0.3), (3.7, 0.4, 6.2), "#5ce1ff", me, round_=0)
    s.tube([(-3.8, -1.2, -3.8), (3.8, -1.2, 3.8)], [0.5, 0.5], "#ff4d5e", me)
    s.carve(0.15)


def broom():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(3.8, 0, 4.4), (-1.2, 0, -0.9)], [0.45, 0.45], "#a5672f", me)
    s.tube([(-0.7, 0, -0.4), (-1.6, 0, -1.4)], [0.95, 1.2], "#e8383d", me)
    s.tube([(-1.5, 0, -1.3), (-3.6, 0, -3.8)], [1.2, 2.2], "#ffcf5a", me)
    s.carve(0.15)


def coin():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.tube([(0, 0.5, 0), (0, -0.5, 0)], [4, 4], "#e8951a", me)
    s.tube([(0, -0.5, 0), (0, -0.8, 0)], [3.2, 3.2], "#ffd23f", me)
    s.slab((0, -1.2, 0), (0.9, 0.5, 3.8), "#a35b00", me, round_=0)
    s.carve(0.16)


def scroll():
    s, me = Sculpt(), studio.group((0, 0, 0), 0)
    s.slab((0, 0, 0), (5.6, 0.8, 7), "#fdeccf", me, round_=0.1)
    for z in (-3.8, 3.8):
        s.tube([(-3.4, 0, z), (3.4, 0, z)], [0.95, 0.95], "#e9c98e", me)
        for x in (-3.7, 3.7):
            s.tube([(x - 0.4, 0, z), (x + 0.4, 0, z)], [0.65, 0.65], "#8a3b1c", me)
    for n in range(3):
        z = 1.8 - n * 1.8
        s.slab((-1.7, -0.6, z), (0.9, 0.4, 0.9), "#2f9b4a", me, round_=0)
        s.slab((0.7, -0.6, z), (2.6, 0.4, 0.5), "#8c7350", me, round_=0)
    s.carve(0.16)


QUESTS = (stretching, meditation, star, book, food, sun, brush, music, heart, leaf, phone, broom, coin)

if __name__ == "__main__":
    wanted = sys.argv[1:]
    for draw in (*QUESTS, scroll):
        name = draw.__name__
        if wanted and name not in wanted:
            continue
        wide, kind = (58, "card") if draw is scroll else (48, "quest")
        shot(draw, wide).save(ART / f"{kind}-{name}.webp", lossless=True)
        print(name, flush=True)
