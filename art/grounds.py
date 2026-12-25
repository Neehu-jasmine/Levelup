"""Where the fighter trains: one wide strip of ground for each universe, seen from the front."""

import math

from studio import rgb
from voxel import Scene
from worlds import BLUE, STEEL, WHITE, bamboo, gate, lantern, pine, ring, tree, tufts

HALF, DEEP = 96, 46  # the strip runs from -HALF to HALF, and y runs from the back to DEEP at the front


def strip(s: Scene, top, rock, turf=None, drop=16):
    """Flat land with a broken front edge. `top(x, y)` gives the colour of the ground."""
    pick, tones = s.random, {}
    for x in range(-HALF, HALF + 1):
        edge = DEEP + round(math.sin(x * 0.09) * 1.5 + math.sin(x * 0.31))
        for y in range(edge + 1):
            s.put(x, y, 0, top(x, y), grain=0.05)
        for z in range(-1, -drop - 1, -1):
            block = ((x + (z // 5 % 2) * 4) // 8, z // 5)
            tone = tones.setdefault(block, (pick.choice(rock), pick.uniform(0.85, 1.12), pick.randrange(-1, 1)))
            seam = (x + (z // 5 % 2) * 4) % 8 == 0 or z % 5 == 0
            color = tuple(c * tone[1] * (0.7 if seam else 1) for c in rgb(tone[0]))
            for y in (edge - 2, edge - 1, edge + tone[2]):
                s.put(x, y, z, color, grain=0.04)
        if turf:
            for k in range(pick.choice((1, 2, 2, 3, 4)) + (pick.randrange(3, 8) if pick.random() < 0.12 else 0)):
                s.put(x, edge + 1, -k, turf[min(len(turf) - 1, k // 2 + pick.randrange(2))], "leaf")
    return {(x, y): 0 for x in range(-HALF, HALF + 1) for y in range(DEEP - 2)}


def oval(x, y, wide=50, deep=17, middle=27):
    return math.hypot(x / wide, (y - middle) / deep)


def dojo_yard() -> Scene:
    s = Scene(3)
    gold = ["#f2b24a", "#e2953a", "#cf7a30", "#a85c2c", "#8a4a2c"]
    maple, crimson = ["#ffc24d", "#ff943a", "#f0602f", "#cf3a30", "#96283a"], ["#ff7a4a", "#ee4a38", "#c9303c", "#8f2340"]

    def top(x, y):
        far = oval(x, y)
        if far < 0.94:
            return "#ecd3a0" if (x * 3 + y * 5) % 11 else "#d9b97f"  # raked sand
        if far < 1.03:
            return "#8f8a99"
        return gold[min(2, int(s.random.random() * 3.2))]

    tops = strip(s, top, ("#8a5a4c", "#6b4350", "#a26e52", "#553a52"), gold)
    gate(s, 0, 5, 1, 33, 56)
    for x in (-46, 46):
        lantern(s, x, 14, 1)
    for x in (-24, 24):  # wooden training dummies
        s.box(x - 1, 9, 1, 3, 3, 24, "#c98f55")
        for z, way in ((8, 1), (14, -1), (19, 1)):
            s.box(x - 5, 9 + way, z, 11, 2, 2, "#8a5636")
        s.box(x - 2, 8, 11, 5, 5, 3, "#f0e2c4")
    for x, tall, size, leaves in ((-68, 24, 15, maple), (72, 26, 16, crimson), (-90, 18, 12, crimson), (92, 18, 12, maple)):
        tree(s, x, 10, 1, tall, size, leaves)
    bamboo(s, 54, 7, 1, 7)
    for x, y, r in ((-56, 30, 4), (60, 33, 5), (-80, 36, 4), (84, 30, 3)):
        s.blob(x, y, 1, r, r, r * 0.8, ["#b9b3c4", "#8f899d", "#6d6780"], 0.2)
    tufts(s, {spot: 0 for spot in tops if oval(*spot) > 1.05}, 520, ["#fff3dc", "#ff7a4a"], gold[:3])
    return s


def command_deck() -> Scene:
    s = Scene(5)

    def top(x, y):
        far = oval(x, y)
        if far < 0.9 and (abs(x) < 1 or y == 27):
            return "#7fa4c2"
        if x % 16 == 0 or y % 12 == 0:
            return "#6d8299"
        return "#dbe5ee" if far > 1 else "#9fb4c8"

    strip(s, top, ("#5e728c", "#465a78", "#7489a0", "#3a4968"), drop=16)
    for x in range(-HALF, HALF + 1):  # light along the lip and round the ring
        edge = DEEP + round(math.sin(x * 0.09) * 1.5 + math.sin(x * 0.31))
        for z in (-1, -2):
            s.put(x, edge + 1, z, WHITE, "metal")
        s.put(x, edge + 1, -3, BLUE, "glow")
        for y in range(DEEP - 1):
            if 0.92 < oval(x, y) < 0.98:
                s.put(x, y, 0, BLUE, "glow")
    for x in range(-34, 35):  # the wall of screens
        for z in range(1, 50):
            frame = abs(x) > 31 or z in (1, 2, 48, 49)
            if abs(x) + max(0, z - 38) * 0.9 > 34:
                continue
            s.put(x, 3, z, "#0f2f56" if not frame else STEEL, "paint" if not frame else "metal", 0.02)
    for turn in range(0, 720):  # a round map on the screens
        a = math.radians(turn / 2)
        for r, color in ((16, "#3fb8ff"), (10, "#2a86d0"), (4, "#ffb62e")):
            s.put(round(math.cos(a) * r), 4, 25 + round(math.sin(a) * r), color, "glow", 0.02)
    for x in range(-29, 30):
        if x % 2 == 0 and abs(x) > 18:
            for z in range(8, 9 + s.random.randrange(3, 26)):
                s.put(x, 4, z, "#2a86d0" if z % 3 else "#8fe0ff", "glow", 0.02)
    for x in (-48, 48):  # light pylons
        s.box(x - 3, 10, 1, 7, 7, 3, STEEL, "metal")
        s.box(x - 2, 11, 4, 5, 5, 34, WHITE, "metal")
        s.box(x - 1, 16, 7, 3, 1, 28, BLUE, "glow")
        s.box(x - 3, 10, 38, 7, 7, 2, "#ffb62e", "metal")
    for x, z, r in ((-72, 34, 12), (74, 28, 12)):  # tanks of light
        s.disc(x, 12, 1, r, 4, STEEL, "metal")
        s.disc(x, 12, 5, r - 3, z, "#2f6ea8", "glass")
        s.disc(x, 12, 5, r - 6, z, "#6fd2ff", "glow")
        s.disc(x, 12, z + 5, r, 4, WHITE, "metal")
        ring(s, x, 12, z // 2 + 4, r - 2, r - 1, 2, WHITE, "metal")
    for x in (-62, 60):  # crates
        s.box(x, 26, 1, 10, 9, 8, "#51627a", "metal")
        s.box(x, 35, 4, 10, 1, 2, "#ffb62e")
        s.box(x + 2, 27, 9, 6, 6, 5, "#c3d2df", "metal")
    for x in (-90, 90):
        s.box(x - 4, 8, 1, 9, 9, 48, "#9fb2c4", "metal")
        s.box(x - 1, 17, 6, 3, 1, 38, "#ffb62e", "glow")
    return s


def castle_court() -> Scene:
    s = Scene(9)
    greens, stones = ["#8fce5a", "#66ad4e", "#43844a", "#2c6145"], ["#b7ab9c", "#a3978c", "#c6baa8", "#948a86"]
    tones = {}

    def top(x, y):
        shift = (y // 7) % 2 * 5
        if oval(x, y, 62, 22) > 1 or s.random.random() < 0.03:
            return greens[min(2, int(s.random.random() * 3.2))]
        if (x + shift) % 10 == 0 or y % 7 == 0:
            return "#5f6a5a"
        return tones.setdefault(((x + shift) // 10, y // 7), s.random.choice(stones))

    tops = strip(s, top, ("#5b5876", "#4a4766", "#6d6884", "#3b3858"), greens)
    # A tall window arch, left standing by itself.
    for x in range(-36, 37):
        for z in range(1, 66):
            arch = math.hypot(x / 25, max(0, z - 30) / 28)
            wall = abs(x) <= 36 - max(0, z - 50) * 0.8 - (z % 5 == 0)
            if arch < 1 or not wall:
                continue
            color = "#e0cfae" if arch < 1.14 else s.random.choice(["#bfae97", "#ad9c88", "#cdbda4"]) if z % 5 and (x + z // 5 * 4) % 9 else "#85766c"
            s.box(x, 3, z, 1, 5, 1, color)
    for z in range(1, 57):
        for x in range(-24, 25):
            arch = math.hypot(x / 25, max(0, z - 30) / 28)
            if arch < 1 and (x in (-9, 9) and z < 52 or z in (30, 31)):
                s.put(x, 5, z, "#6b5a4a")
    for x in (-29, 29):  # ivy
        for _ in range(34):
            s.blob(x + s.random.randrange(-6, 7), 8, s.random.randrange(2, 54), 2, 1.4, 2, greens, 0.4, "leaf")
    for x, tall in ((-66, 46), (70, 50), (-88, 38), (90, 38)):
        pine(s, x, 9, 1, tall)
    for x in (-48, 48):  # braziers
        s.disc(x, 14, 1, 4, 3, "#8c8298")
        s.disc(x, 14, 4, 2, 11, "#6f667f")
        s.disc(x, 14, 15, 5, 3, "#4a425c")
        s.blob(x, 14, 21, 3.2, 3.2, 5, ["#ffe27a", "#ffb53a", "#ff7d2a"], 0.2, "glow")
    for x, z in ((-19, 60), (-41, 50), (40, 56), (17, 67), (-56, 66), (58, 70)):  # floating candles
        s.box(x, 12, z, 2, 2, 7, "#fff3d8")
        s.box(x, 12, z + 7, 2, 2, 3, "#ffc04a", "glow")
    for x, y in ((-60, 30), (60, 28)):  # books and a cauldron
        for k, color in enumerate(("#a32543", "#2f7a5c", "#d8a43c", "#3d4f9a")):
            s.box(x - 5 + k % 2, y, 1 + k * 3, 11 - k, 8, 3, color)
            s.box(x - 4 + k % 2, y + 8, 2 + k * 3, 9 - k, 1, 1, "#fff3d8")
    tufts(s, {spot: 0 for spot in tops if oval(*spot, 62, 22) > 1.04}, 620, ["#fff3dc", "#c9a6ff", "#ff9ac4"], greens[:3])
    return s
