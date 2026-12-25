"""The three floating worlds and the clouds, in cubes. All shapes are original."""

import math

from voxel import Scene, island


def tree(s: Scene, x, y, height, size, leaves, trunk="#5a3628"):
    s.box(x, y, 1, 2, 2, height, trunk)
    s.blob(x + 1, y + 1, height + size * 0.6, size, size, size * 0.8, leaves)


def lantern(s: Scene, x, y, height=6):
    s.box(x, y, 1, 1, 1, height, "#3a2434")
    s.box(x - 1, y - 1, height + 1, 3, 3, 3, "#ffc15e", glow=True)
    s.box(x - 1, y - 1, height + 4, 3, 3, 1, "#8e2a1e")


def swept_roof(s: Scene, cx, cy, z, half, color, trim):
    """A tiled roof whose corners lift."""
    for k in range(half):
        reach = half - k
        for i in range(-reach, reach + 1):
            for j in range(-reach, reach + 1):
                if max(abs(i), abs(j)) < reach - 1:
                    continue
                corner = min(abs(i), abs(j)) / max(1, reach)
                lift = round(corner**4 * 3) if k < 3 else 0
                s.put(cx + i, cy + j, z + k // 2 + lift, trim if k == 0 else color, grain=0.1)


def village() -> Scene:
    s = Scene(7)
    island(s, 30, 40, ["#e09a3e", "#d08433", "#b96a2c"], "#7a4630", ("#8a4b3c", "#4e2c47"), 0.35)
    for k in range(-8, 28):  # path from the gate to the hall
        for i in range(-3, 3):
            if s.random.random() < 0.9 and (2 + i, k, 0) in s.cubes:
                s.put(2 + i, k, 0, "#e8cfa0")
    # The hall, three roofs high.
    z = 1
    for half, tall in ((9, 7), (7, 6), (5, 5)):
        s.box(-half - 4 + 1, -half - 8 + 1, z, half * 2 - 1, half * 2 - 1, tall, "#f3e2c0")
        for a in range(-half + 1, half, 3):
            s.box(a - 4, half - 9, z, 1, 1, tall, "#8e2a1e")
            s.box(half - 5, a - 8, z, 1, 1, tall, "#8e2a1e")
        for a in range(-half + 3, half - 2, 4):
            s.box(a - 4, half - 9, z + 2, 2, 1, 3, "#ffcf6b", glow=True)
            s.box(half - 5, a - 8, z + 2, 1, 2, 3, "#ffcf6b", glow=True)
        swept_roof(s, -4, -8, z + tall, half + 4, "#34507f", "#22345c")
        z += tall + 4
    s.box(-4, -8, z, 1, 1, 7, "#ffd46b")
    # The gate.
    for x in (-6, 9):
        s.box(x, 21, 1, 3, 3, 19, "#d8432b")
        s.box(x - 1, 20, 1, 5, 5, 2, "#35223a")
    s.box(-7, 22, 14, 20, 2, 2, "#d8432b")
    s.box(-10, 21, 19, 26, 4, 2, "#e4553a")
    for k, x in enumerate((-12, -11, 16, 17)):
        s.box(x, 21, 20 + (k in (0, 3)), 1, 4, 2, "#35223a")
    s.box(-10, 21, 21, 26, 4, 1, "#35223a")
    s.box(1, 23, 15, 4, 2, 5, "#ffd46b")
    for x, y, h, size in ((-22, 2, 7, 6), (17, -16, 8, 7), (-17, 15, 5, 5), (22, 3, 5, 5)):
        tree(s, x, y, h, size, ["#ffb44a", "#f07a35", "#cf4a30", "#9a3036"])
    for x, y in ((-9, 13), (13, 13), (13, 1)):
        lantern(s, x, y)
    for x in (17, 20, 23):  # training posts
        s.box(x, 12, 1, 2, 2, 6 + x % 3, "#a8683c")
        s.box(x, 12, 4, 2, 2, 1, "#f3e2c0")
    return s


def tower(s: Scene, x, y, w, d, h, wall, lit, band=None):
    """A glass block with lights on in some of its windows."""
    s.box(x, y, 1, w, d, h, wall, grain=0.03)
    for k in range(3, h - 1, 3):
        for a in range(1, w - 1, 2):
            on = s.random.random()
            color = lit if on < 0.42 else "#7fd4ee" if on < 0.62 else "#2b4a68"
            s.box(x + a, y + d - 1, k, 1, 1, 2, color, glow=on < 0.42, grain=0.02)
        for a in range(1, d - 1, 2):
            on = s.random.random()
            color = lit if on < 0.42 else "#7fd4ee" if on < 0.62 else "#1f3750"
            s.box(x + w - 1, y + a, k, 1, 1, 2, color, glow=on < 0.42, grain=0.02)
    if band:
        s.box(x, y, h, w, d, 1, band, glow=True)
    s.box(x + 1, y + 1, h + 1, w - 2, d - 2, 1, "#6d8798")


def city() -> Scene:
    s = Scene(11)
    island(s, 29, 38, ["#6b8596", "#5d7789", "#4c6577"], "#33495c", ("#3c566b", "#1d2c44"), 0)
    for k in range(5, 24, 6):  # power lines glowing in the rock
        for i in range(-24, 25):
            for j in range(-24, 25):
                if (i, j, -k) in s.cubes and (i, j + 1, -k) not in s.cubes and s.random.random() < 0.55:
                    s.put(i, j, -k, "#ffb62e", glow=True)
    tower(s, -9, -11, 14, 14, 34, "#c8d8e2", "#ffc23d")
    tower(s, -7, -9, 10, 10, 52, "#dbe7ee", "#ffc23d", "#ffc23d")
    tower(s, -5, -7, 6, 6, 66, "#eef5f8", "#ffc23d", "#7fe3ff")
    s.box(-3, -5, 67, 2, 2, 12, "#9fb4c0")
    s.box(-3, -5, 79, 2, 2, 2, "#ff5a4a", glow=True)
    for x, y, w, d, h in (
        (-24, -9, 9, 9, 26), (-22, 5, 8, 8, 17), (9, -23, 9, 9, 30),
        (-8, -24, 9, 8, 24), (19, -10, 7, 8, 19), (-12, 12, 8, 7, 11),
    ):
        tower(s, x, y, w, d, h, s.random.choice(["#6d8ba0", "#86a3b5", "#557389"]), "#ffc23d")
    s.disc(13, 12, 1, 9, 2, "#40586b")  # landing pad
    s.disc(13, 12, 3, 9, 1, "#ffb62e", glow=True, hollow=7.9)
    s.disc(13, 12, 3, 7.6, 1, "#8ba6b7")
    s.box(12, 7, 4, 2, 10, 1, "#fff3cf", glow=True)
    s.box(8, 11, 4, 10, 2, 1, "#fff3cf", glow=True)
    return s


def round_tower(s: Scene, x, y, radius, height, stone, roof, flag=None):
    s.disc(x, y, 1, radius, height, stone, grain=0.09)
    s.disc(x, y, height - 1, radius + 1, 2, "#f0dfba")
    for k in range(5, height - 3, 7):
        s.box(x, y + int(radius), k, 1, 1, 3, "#ffd66b", glow=True)
        s.box(x + int(radius), y, k, 1, 1, 3, "#ffd66b", glow=True)
    tall = int(radius * 3.4)
    for k in range(tall):
        s.disc(x, y, height + 1 + k, (radius + 1.6) * (1 - k / tall), 1, roof, grain=0.12)
    if flag:
        s.box(x, y, height + tall, 1, 1, 6, "#4a3a35")
        s.box(x + 1, y, height + tall + 3, 5, 1, 3, flag)


def castle() -> Scene:
    s = Scene(5)
    island(s, 30, 42, ["#5c9a52", "#4a8547", "#3a6f40"], "#6a5140", ("#7d7488", "#463f63"), 0.55)
    stone, dark, wine, green = "#d9c39c", "#b99f7f", "#9a2940", "#2f7a5c"
    s.box(-14, -14, 1, 22, 20, 15, stone, grain=0.09)
    s.box(-10, -12, 16, 14, 14, 12, stone, grain=0.09)
    for a in range(-14, 8, 3):  # battlements
        s.box(a, 5, 16, 2, 1, 2, "#f0dfba")
        s.box(7, a, 16, 1, 2, 2, "#f0dfba")
    for a in range(-9, 4, 4):
        s.box(a, 1, 19, 2, 1, 5, "#ffd66b", glow=True)
        s.box(3, a - 2, 19, 1, 2, 5, "#ffd66b", glow=True)
    for k in range(9):  # great hall roof
        s.box(-11 + k, -13, 28 + k, 16 - 2 * k, 16, 1, wine, grain=0.12)
    s.box(-6, 5, 1, 7, 2, 10, dark)  # door
    s.box(-5, 6, 1, 5, 2, 8, "#5b3524")
    s.box(-3, 7, 1, 1, 1, 8, "#ffd66b", glow=True)
    round_tower(s, -15, 6, 4, 24, stone, wine)
    round_tower(s, 9, 6, 4, 20, stone, green)
    round_tower(s, 9, -14, 5, 34, stone, wine, "#ffd66b")
    round_tower(s, -15, -14, 5, 42, stone, green, "#ffd66b")
    round_tower(s, -3, -6, 3, 52, stone, wine, "#e85d5d")
    for k in range(8, 30):
        for i in range(-2, 2):
            if (-3 + i, k, 0) in s.cubes:
                s.put(-3 + i, k, 0, "#d9c39c")
    for x, y, h in ((-24, 12, 13), (-26, -3, 16), (21, 9, 15), (24, -6, 12), (17, 17, 11), (20, -20, 15), (-14, 21, 12)):
        s.box(x, y, 1, 1, 1, 3, "#5b3524")
        for k in range(h):  # pines
            s.disc(x, y, 3 + k, (1 - k / h) * 4 * (0.75 + 0.25 * (k % 3 != 2)), 1, "#2f6b4c", grain=0.16)
    return s


def cloud(seed: int, length: int) -> Scene:
    s = Scene(seed)
    colors = ["#ffe9c9", "#ffcdc4", "#e9a3cc", "#a886d6", "#7a78cc"]
    for _ in range(length // 5):
        along = s.random.uniform(-1, 1)
        size = (1 - along**2 * 0.75) * s.random.uniform(5, 9)
        offset = along * length / 2
        s.blob(offset, -offset, size * 0.35, size * 1.3, size * 1.1, size * 0.7, colors, 0.12)
    for key in [k for k in s.cubes if k[2] < -1]:
        del s.cubes[key]
    return s
