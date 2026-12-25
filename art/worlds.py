"""The three floating worlds, the rooftop and its player. All shapes are original."""

import math

from voxel import Scene, island, mix, rgb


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


def player() -> Scene:
    """Seen from behind, looking up at the worlds."""
    s = Scene(3)
    skin, hair, top, trim, legs = "#b9794f", "#251a33", "#ff7a3d", "#ffd15c", "#27305e"
    for x in (0, 7):
        s.box(x, 0, 0, 5, 7, 3, "#f4f1ff")
        s.box(x, 0, 0, 5, 7, 1, "#ff5d5d")
        s.box(x, 1, 3, 5, 5, 11, legs)
        s.box(x, 5, 3, 1, 1, 11, trim)
    s.box(-1, 0, 13, 14, 7, 4, legs)
    s.box(-1, 0, 16, 14, 7, 14, top)
    s.box(-1, 6, 21, 14, 1, 3, trim)
    s.box(12, 0, 21, 1, 7, 3, trim)
    s.box(13, 1, 18, 4, 5, 12, top)
    s.box(13, 1, 13, 4, 5, 6, skin)
    s.box(-6, 1, 26, 5, 5, 12, top)  # one fist in the air
    s.box(-6, 1, 38, 5, 5, 9, skin)
    s.box(-7, 0, 46, 7, 7, 6, skin)
    s.box(-7, 0, 44, 7, 7, 2, "#ff5d5d")
    s.box(3, 1, 29, 6, 5, 3, skin)
    s.box(-1, -2, 32, 14, 12, 14, hair)
    for x in range(-1, 13, 3):  # uneven ends at the neck
        s.box(x, 9, 30 + x % 2, 2, 1, 2, hair)
    s.box(-1, 10, 39, 14, 1, 2, "#ff5d5d")  # headband, its tails out in the wind
    s.box(13, -2, 39, 1, 13, 2, "#ff5d5d")
    for k in range(11):
        s.box(14 + k, 3 - k // 3, 39 + (k % 6 > 2) - k // 5, 1, 1, 2, "#ff5d5d")
        if k < 8:
            s.box(14 + k, 6, 37 - k // 2, 1, 1, 2, "#d9465a")
    for x, y, tall in ((0, 0, 3), (4, 3, 5), (8, 1, 4), (2, 6, 3), (8, 6, 4)):
        s.box(x, y, 46, 4, 4, tall, "#3d2b57")
    return s


def rooftop() -> Scene:
    """An ordinary terrace: water tank, washing, string lights and someone about to begin."""
    s = Scene(9)
    wide, deep, base = 92, 74, 62
    for i in range(wide):
        for j in range(deep):
            tile = "#c98f6d" if (i // 6 + j // 6) % 2 else "#bd8161"
            s.put(i, j, 0, tile, grain=0.05)
    for k in range(1, base):  # the two walls we can see
        for i in range(wide):
            s.put(i, deep - 1, -k, "#e2a36f" if k > 3 else "#f0c795", grain=0.04)
        for j in range(deep):
            s.put(wide - 1, j, -k, "#e2a36f" if k > 3 else "#f0c795", grain=0.04)
    for k in range(12, base - 8, 22):
        for a in range(8, wide - 12, 20):
            on = s.random.random() < 0.6
            s.box(a, deep - 1, -k - 11, 10, 1, 12, "#ffd27a" if on else "#3b4a78", glow=on, grain=0.02)
            s.box(a - 1, deep, -k - 12, 12, 2, 1, "#7d4b43")
            s.box(a + 5, deep - 1, -k - 11, 1, 1, 12, "#7d4b43")
        for a in range(8, deep - 12, 20):
            on = s.random.random() < 0.6
            s.box(wide - 1, a, -k - 11, 1, 10, 12, "#ffd27a" if on else "#2f3c66", glow=on, grain=0.02)
            s.box(wide, a - 1, -k - 12, 2, 12, 1, "#7d4b43")
    # Low wall on every side.
    s.box(0, 0, 1, wide, 3, 8, "#eec092")
    s.box(0, 0, 1, 3, deep, 8, "#eec092")
    s.box(0, deep - 3, 1, wide, 3, 5, "#eec092")
    s.box(wide - 3, 0, 1, 3, deep, 5, "#eec092")
    for x, y, w, d, z in ((0, 0, wide, 3, 9), (0, 0, 3, deep, 9), (0, deep - 3, wide, 3, 6), (wide - 3, 0, 3, deep, 6)):
        s.box(x, y, z, w, d, 1, "#fbe0b8")
    # Water tank on its stand.
    for x, y in ((8, 28), (22, 28), (8, 42), (22, 42)):
        s.box(x, y, 1, 2, 2, 9, "#8d6a63")
    s.box(6, 26, 10, 20, 20, 2, "#a98078")
    for k in range(20):
        s.disc(16, 36, 12 + k, 9 if k % 5 else 9.6, 1, "#2c2f45", grain=0.05)
    for k in range(4):
        s.disc(16, 36, 32 + k, 8 - k * 2, 1, "#3a3e58")
    # Washing line.
    for x in (36, 78):
        s.box(x, 7, 1, 2, 2, 27, "#6d5470")
    s.box(37, 8, 26, 42, 1, 1, "#e9dfff")
    x = 41
    for color, w, h in (("#ff6f61", 8, 12), ("#ffe08a", 7, 9), ("#4fc3b0", 9, 13), ("#f6f0ff", 7, 10)):
        s.box(x, 8, 26 - h, w, 1, h, color)
        s.box(x, 8, 26 - h, w, 1, 1, mix(rgb(color), (60, 40, 90), 0.35))
        x += w + 1
    # String lights along the left wall.
    for a in range(4, deep - 3, 5):
        z = 17 - round(4 * math.sin((a % 25) / 25 * math.pi))
        s.box(1, a, z, 1, 1, 2, ["#ffd15c", "#ff7f6b", "#7fe3ff", "#b6f08a"][a // 5 % 4], glow=True)
    for a in range(4, deep, 25):
        s.box(1, a, 10, 1, 1, 9, "#6d5470")
    # Plants, a tea glass, a mat and dumbbells.
    for x, y in ((7, 62), (8, 9), (84, 9)):
        s.box(x - 2, y - 2, 1, 6, 6, 5, "#c85f3f")
        s.blob(x + 1, y + 1, 9, 4.5, 4.5, 5, ["#a6e07a", "#5fae5c", "#3b7f55"])
    s.box(56, 71, 7, 2, 2, 3, "#ffb36b")
    s.box(56, 71, 10, 2, 2, 1, "#fff3cf")
    s.box(30, 52, 1, 24, 13, 1, "#5b63d6")
    s.box(32, 52, 1, 1, 13, 1, "#ffd15c")
    for x in (62, 72):
        s.box(x, 58, 1, 3, 5, 5, "#33385c")
        s.box(x + 3, 60, 3, 4, 1, 1, "#c9d0ea")
        s.box(x + 7, 58, 1, 3, 5, 5, "#33385c") if x == 62 else None
    s.box(75, 60, 3, 4, 1, 1, "#c9d0ea")
    s.box(79, 58, 1, 3, 5, 5, "#33385c")
    s.add(player(), 52, 30, 1)
    return s


def face_box(s: Scene, x, z, w, h, color, front, glow=False, out=1):
    """Something drawn on the front of a face, which looks to the lower left."""
    s.box(x, front, z, w, out, h, color, glow, grain=0.02)


def goro() -> Scene:
    s = Scene(21)
    skin, beard, hair, robe = "#c07a4c", "#40293a", "#241a30", "#33416f"
    s.box(-9, 0, 0, 42, 16, 9, robe)
    s.box(-6, 1, 9, 36, 14, 3, robe)
    s.box(7, 14, 3, 10, 3, 9, "#f0dfba")
    s.box(10, 14, 3, 4, 4, 9, "#a8623c")
    s.box(-9, 16, 6, 42, 1, 2, "#d8432b")
    s.box(6, 3, 11, 12, 10, 4, "#a8623c")
    s.box(0, 0, 14, 24, 18, 24, skin)
    for x in (-2, 24):
        s.box(x, 7, 23, 2, 4, 6, skin)
    s.box(0, 1, 14, 24, 18, 8, beard)
    s.box(-1, 5, 20, 2, 13, 6, beard)
    s.box(23, 5, 20, 2, 13, 6, beard)
    face_box(s, 7, 18, 10, 2, "#f6ead0", 19)
    face_box(s, 10, 22, 4, 5, "#d08a58", 18, out=3)
    for x in (3, 15):
        face_box(s, x, 26, 6, 3, "#fff4dc", 18)
        face_box(s, x + 2, 26, 2, 3, "#241a30", 19)
        for k in range(8):
            up = k // 3 if x > 9 else (7 - k) // 3
            face_box(s, x - 1 + k, 29 + up, 1, 2, "#241a30", 18, out=2)
    for k in range(11):
        face_box(s, 19 + (k > 5), 21 + k, 1, 1, "#8c3f34", 18, out=2)
    s.box(-2, -2, 35, 28, 21, 5, hair)
    s.box(-2, -2, 22, 28, 9, 14, hair)
    for x in range(-2, 26, 4):
        tall = s.random.randrange(3, 8)
        s.box(x, 2 + s.random.randrange(5), 40, 4, 8, tall, "#35264a" if x % 8 else hair)
        s.box(x, 18, 33, 3, 2, 3, hair)
    return s


def vanta() -> Scene:
    s = Scene(22)
    for i in range(-15, 16):
        for j in range(-15, 16):
            for k in range(-15, 16):
                far = math.sqrt(i * i + j * j + k * k)
                if 12.5 < far <= 15:
                    seam = abs(k) < 1 or i == 0
                    s.put(i, j, k + 22, "#4a6577" if seam else "#c4d6e0", grain=0.03)
    # The eye sits where the ball faces us.
    for i in range(-15, 16):
        for k in range(-15, 16):
            far = math.hypot(i, k)
            if far <= 10.5:
                front = round(math.sqrt(max(0, 15.5**2 - i * i - k * k)))
                color, glow = ("#16222e", False)
                if far <= 6.5:
                    color, glow = "#ffb62e", True
                if far <= 2.6:
                    color, glow = "#fff6d8", True
                s.box(i, 6, k + 22, 1, front - 5, 1, color, glow, grain=0.02)
    for angle in range(0, 720):  # its ring
        turn = math.radians(angle / 2)
        for reach in (20, 21, 22):
            bright = angle // 60 % 3 == 0
            s.put(reach * math.cos(turn), reach * math.sin(turn), 18, "#ffb62e" if bright else "#2f4a5e", glow=bright, grain=0.02)
    s.box(-2, -2, 37, 4, 4, 5, "#6d8798")
    s.box(-1, -1, 42, 2, 2, 3, "#ff5a4a", glow=True)
    return s


def quill() -> Scene:
    s = Scene(23)
    skin, hair, robe = "#eab48a", "#b9bccb", "#9a2940"
    s.box(-7, 0, 0, 36, 15, 9, robe)
    s.box(-4, 1, 9, 30, 13, 3, robe)
    s.box(4, 13, 6, 14, 4, 6, "#fbf3dc")
    s.box(8, 14, 1, 6, 4, 9, "#2f7a5c")
    s.box(7, 3, 11, 8, 8, 5, skin)
    s.box(0, 0, 15, 22, 16, 22, skin)
    s.box(-2, -2, 24, 26, 12, 15, hair)
    s.box(-1, -1, 35, 24, 17, 5, hair)
    s.box(-2, 8, 27, 2, 7, 9, hair)
    s.box(22, 8, 27, 2, 7, 9, hair)
    s.blob(11, 5, 45, 7, 7, 6, ["#d5d7e2", hair, "#9497ac"])
    for x in (2, 12):  # glasses and very wide eyes
        for i in range(8):
            for k in range(8):
                far = math.hypot(i - 3.5, k - 3.5)
                if far < 4.4:
                    face_box(s, x + i, 23 + k, 1, 1, "#3a2434" if far > 3.1 else "#fffaf0", 16, out=2)
        face_box(s, x + 3, 26, 2, 3, "#3a2434", 18)
        for k in range(7):
            face_box(s, x + k, 32 + (k // 3 if x < 9 else (6 - k) // 3), 1, 1, "#7f8298", 16, out=2)
    face_box(s, 10, 26, 2, 1, "#3a2434", 16, out=2)
    face_box(s, 9, 21, 4, 3, "#f2c39c", 16, out=3)
    face_box(s, 8, 16, 6, 4, "#8d2234", 16)
    face_box(s, 9, 18, 4, 1, "#fffaf0", 17)
    for k in range(17):  # a feather pen through the bun
        s.box(14 + k // 2, 5, 43 + k, 1, 1, 1, "#5b3524")
        if k > 5:
            wide = 3 if 7 < k < 15 else 2
            s.box(14 + k // 2 - wide // 2, 5, 43 + k, wide + 1, 1, 1, "#fff4d6")
    return s
