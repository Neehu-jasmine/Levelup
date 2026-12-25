"""The four pictures on the workout journey, one for each of the first days."""

import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import sky
import studio
from boy import boy, dog
from landing import LEAN, clump, ground, leaves, marigold
from studio import bricks, rgb, scatter, shade
from voxel import Scene
from worlds import GREENS, bush, tree, tufts

WIDTH, HEIGHT = 1120, 660
STONE = ["#8d93ad", "#7a809c", "#a1a6bd", "#6b7090"]
WOOD, DARK_WOOD = "#a9683c", "#74432b"


def finish(shot, colors, seed, star=None, rays=False, islet=None):
    """Puts a rendered scene in front of a painted sky."""
    back = sky.heaven(colors, seed=seed, stars=30).convert("RGBA").resize((WIDTH, round(1100 * WIDTH / 1600)))
    back = back.crop((0, back.height - HEIGHT, WIDTH, back.height))
    if star:
        x, y, size = star
        disc = sky.daystar().resize((size, size))
        back.alpha_composite(disc, (max(0, x - size // 2), max(0, y - size // 2)), (max(0, size // 2 - x), max(0, size // 2 - y)))
    if rays:
        beam = Image.new("RGB", back.size)
        pen = ImageDraw.Draw(beam)
        for n in range(16):
            a, b = n / 16 * 6.28, (n + 0.5) / 16 * 6.28
            pen.polygon([(560, 250), (560 + math.cos(a) * 1200, 250 + math.sin(a) * 1200), (560 + math.cos(b) * 1200, 250 + math.sin(b) * 1200)], fill=(120, 84, 24))
        back = ImageChops.screen(back.convert("RGB"), beam.filter(ImageFilter.GaussianBlur(3))).convert("RGBA")
    if islet:
        name, x, y, wide = islet
        land = Image.open(f"../frontend/public/art/{name}.webp").convert("RGBA")
        back.alpha_composite(land.resize((wide, land.height * wide // land.width)), (x, y))
    back.alpha_composite(shot)
    return back.convert("RGB"), {}


def awakening():
    """Day 0: the first morning, with everything still ahead."""
    studio.clear()
    pick = scatter(21)

    def height(i, j):
        return None if i > 5 or (i > 3 and j < 0) else -1 if j < 0 else 0

    ground(height, -16, 6, -3, 6, 9, 5)
    boy((0.6, 1.6, -0.15), -38)
    dog((6.0, 2.6, -0.1), -28, 0.98)
    trunk = []
    for k in range(34):
        t = k / 34
        for _ in range(4):
            trunk.append(((-13 + t * 3.4 + pick.uniform(-0.5, 0.5), 5 + pick.uniform(-0.5, 0.5), t * 11), pick.uniform(0.8, 1.2) * (1.4 - t * 0.6), shade("#6b4a52", pick.uniform(0.8, 1.2))))
    bricks(trunk)
    pinks, taken, petals = ["#ffe3f0", "#ffbcd9", "#ff94c0", "#e56aa0", "#b84a86"], set(), []
    for x, y, z, r in ((-10, 5, 13.5, 3.8), (-14.5, 5, 12.6, 3.6), (-6.4, 4, 12.4, 2.8), (-17.5, 4, 11, 2.6), (-11.6, 3, 16.4, 3.2)):
        petals += leaves((x, y, z), (r, r * 0.8, r * 0.72), 0.36, pinks, pick, taken)
    for _ in range(50):
        petals.append(((pick.uniform(-18, 6), pick.uniform(0, 6), 0.12), 0.2, pick.choice(pinks[:3])))
    bricks(petals)
    for n in range(20):
        front = n % 3 == 0
        y = -2.6 if front else pick.choice((0.4, 4))
        clump(pick.uniform(-18, -4) + y * LEAN, y, -1.5 if front else 0, pick, pick.choice(["grass", "grass", "bush", "#ffffff", "#ff9ac4"]))
    for x in (-5.4, -8.6):
        marigold(x, 0.5, -0.4, pick, "#ffb21f")
    studio.daybreak()
    shot = studio.shoot(WIDTH, HEIGHT, (-3.4, 0, 6.2), 31, 8, 72)
    return finish(shot, [(0, "#4a3f8f"), (0.4, "#c56aa8"), (0.7, "#ff9a7a"), (1, "#ffe0a0")], 31, star=(790, 400, 520), islet=("islet-1", 930, 60, 120))


def yard(s, wide=70, deep=46, greens=GREENS, path=None):
    """Flat grass from edge to edge of the picture."""
    tops = {}
    for x in range(-wide, wide + 1):
        for y in range(deep + 1):
            tops[x, y] = 0
            worn = path and path(x, y)
            s.put(x, y, 0, s.random.choice(["#d9bd86", "#c9a970", "#e3cb98"]) if worn else greens[min(3, int(s.random.random() * 3.4))])
            if worn:
                tops.pop((x, y))
        for z in range(-1, -14, -1):
            s.put(x, deep, z, shade(rgb(s.random.choice(["#6b4a3c", "#7d5744", "#5a3d36"])), 0.7 if z % 5 == 0 else 1))
        for k in range(s.random.choice((1, 2, 3, 5))):
            s.put(x, deep + 1, -k, greens[min(4, 1 + k)], "leaf")
    return tops


def picture(s, colors, seed, middle=(0, -18, 22), wide=104, turn=-16, **sky_):
    studio.clear()
    studio.cubes(s, turn=False)
    studio.sun((0.35, 1.0, -0.6), "#ffe6c0", 1.7, 6)
    studio.daybreak(warm=3.8)
    return finish(studio.shoot(WIDTH, HEIGHT, middle, wide, 12, 72, turn=turn), colors, seed, **sky_)


def ignition():
    """Day 1: a heavy bag under a wooden frame."""
    s = Scene(41)
    tops = yard(s, path=lambda x, y: math.hypot((x - 6) / 24, (y - 24) / 14) < s.random.uniform(0.85, 1.05))
    for x in (-10, 24):
        s.box(x, 20, 1, 4, 4, 46, WOOD)
        s.box(x - 2, 18, 1, 8, 8, 3, STONE[0])
    s.box(-16, 20, 44, 46, 4, 4, WOOD)
    s.box(-16, 19, 48, 46, 6, 1, DARK_WOOD)
    for k in range(9):
        s.line((-7 + k, 21, 36 + k), (-7 + k, 22, 36 + k), 2, DARK_WOOD)
        s.line((23 - k, 21, 36 + k), (23 - k, 22, 36 + k), 2, DARK_WOOD)
    for z in range(37, 44):
        s.box(8 + z % 2, 21, z, 2, 2, 1, "#c4cbdc", "metal")
    for z in range(10, 37):
        s.disc(9, 22, z, 7.4 if 11 < z < 35 else 6.4, 1, "#2a2140" if z in (11, 12, 34, 35) else "#e23a35", grain=0.04)
    bolt = ["0011", "0110", "1111", "0011", "0110", "0100"]
    for row, line in enumerate(bolt):
        for col, on in enumerate(line):
            if on == "1":
                s.box(5 + col * 2, 29, 28 - row * 2, 2, 1, 2, "#ffe27a")
    for x in (-48, -28):  # a bench with a towel and a bottle
        s.box(x, 24, 1, 4, 8, 7, STONE[1])
    s.box(-52, 23, 8, 32, 10, 3, WOOD)
    s.box(-46, 23, 11, 8, 11, 1, "#f7f3ff")
    s.box(-46, 33, 5, 8, 1, 7, "#f7f3ff")
    s.box(-28, 27, 11, 3, 3, 7, "#3fb8ff")
    s.box(-28, 27, 18, 3, 3, 2, "#ffffff")
    for x in (34, 46):  # dumbbells
        s.box(x, 34, 2, 9, 2, 2, "#c4cbdc", "metal")
        for a in (0, 7):
            s.box(x + a, 32, 1, 2, 6, 5, "#2b3568")
    tree(s, -50, 6, 1, 34, 21, GREENS)
    tree(s, 50, 5, 1, 30, 20, GREENS)
    for x, y, r in ((-22, 8, 6), (36, 10, 7), (-62, 34, 6), (62, 30, 7)):
        bush(s, x, y, 1, r, GREENS, "#ffd84a")
    tufts(s, tops, 420, ["#ffffff", "#ffd84a", "#ff9ac4"])
    return picture(s, [(0, "#2f7fd0"), (0.5, "#7cc6ee"), (1, "#e2f6ee")], 41)


def training_grounds():
    """Day 2: stone gates, a target, and fire already lit."""
    s = Scene(43)
    tops = yard(s, path=lambda x, y: abs(x) < 13 + math.sin(y * 0.4) * 1.5)

    def block(x, y, z, w, d, h):
        tones = {}
        for a in range(w):
            for b in range(d):
                for c in range(h):
                    if 0 < a < w - 1 and 0 < b < d - 1 and c < h - 1:
                        continue
                    shift = c // 5 % 2 * 4
                    tone = tones.setdefault(((a + shift) // 8, c // 5), s.random.choice(STONE))
                    seam = (a + shift) % 8 == 0 or c % 5 == 0
                    s.put(x + a, y + b, z + c, shade(rgb(tone), 0.68 if seam and c < h - 1 else 1))

    block(-34, 6, 1, 14, 12, 50)
    block(20, 6, 1, 14, 12, 50)
    block(-38, 4, 46, 76, 16, 8)
    for x in range(-38, 38, 10):
        block(x, 4, 54, 6, 16, 5)
    block(-66, 8, 1, 32, 8, 30)
    block(34, 8, 1, 32, 8, 26)
    for n in range(4):
        s.box(-14 - n, 14 + n * 3, 1, 28 + n * 2, 3, 7 - n * 2, STONE[n % 2])
    for x in range(-11, 12):  # the banner
        for z in range(20, 47):
            if z - 20 < abs(abs(x) - 6) * 0.9:
                continue
            s.put(x, 20, z, "#ffc84a" if abs(x) == 11 or z > 44 else "#8f2440")
    for x in range(-7, 8):
        side = abs(x)
        for z in range(-4, 5):
            if (side < 4 and abs(z) < 1) or (side in (4, 5) and abs(z) < 4) or (side in (6, 7) and abs(z) < 3):
                s.put(x, 21, 35 + z, "#fff3d8")
    for x in (-18, 16):  # torches
        s.box(x, 18, 18, 2, 3, 9, DARK_WOOD)
        s.disc(x + 1, 20, 27, 2.6, 2, "#4a425c")
        s.blob(x + 1, 20, 32, 2.4, 2.4, 4, ["#ffe27a", "#ffb53a", "#ff7d2a"], 0.2, "glow")
    for x in (40, 50):  # a target on two legs
        s.box(x, 30, 1, 2, 2, 12, WOOD)
    for i in range(-11, 12):
        for k in range(-11, 12):
            far = math.hypot(i, k)
            if far <= 11:
                s.box(46 + i, 32, 18 + k, 1, 2, 1, "#e2402f" if far < 2.6 or 5.4 < far < 8.2 else "#fff3dc")
    s.line((46, 34, 18), (54, 44, 21), 2, "#ffc84a")
    for _ in range(90):  # ivy
        x = s.random.choice((s.random.randrange(-38, -20), s.random.randrange(20, 38), s.random.randrange(-66, -36)))
        s.blob(x, 19, s.random.randrange(4, 52) if abs(x) < 38 else s.random.randrange(4, 28), 2, 1.4, 2, GREENS[1:], 0.4, "leaf")
    for x, y, r in ((-50, 28, 7), (-30, 34, 5), (62, 26, 6)):
        bush(s, x, y, 1, r, GREENS, "#ffffff")
    s.box(-56, 38, 1, 10, 8, 7, WOOD)
    s.box(-56, 38, 4, 10, 9, 1, DARK_WOOD)
    tufts(s, tops, 360, ["#ffffff", "#c9a6ff"])
    return picture(s, [(0, "#1d3a7a"), (0.5, "#4a7fc0"), (1, "#ffd9a0")], 43, middle=(0, -18, 25), wide=112, turn=14)


def breakthrough():
    """Day 3: the first trophy."""
    s = Scene(47)
    tops = yard(s, path=lambda x, y: math.hypot(x / 34, (y - 24) / 18) < s.random.uniform(0.9, 1.03))
    for n in range(5):
        r = 25 - n * 4
        for x in range(-r, r + 1):
            for y in range(-min(r, 17) + 24, min(r, 17) + 25):
                for z in range(4):
                    if y < 24 + min(r, 17) and abs(x) < r and z < 3:
                        continue
                    seam = (x + n * 3) % 8 == 0 or (z == 0)
                    s.put(x, y, 1 + n * 4 + z, shade(rgb(STONE[(x // 8 + n) % 4]), 0.72 if seam else 1.05))
    gold, deep = "#ffcf3a", "#f0a01e"
    base = 21
    for z, r in [(0, 7), (1, 7), (2, 5), (3, 3), (4, 2), (5, 2), (6, 2), (7, 3)]:
        s.disc(0, 24, base + z, r + 0.4, 1, gold if z != 1 else deep)
    for z in range(18):
        r = 5 + 6 * (z / 17) ** 0.6
        s.disc(0, 24, base + 8 + z, r, 1, gold if z < 15 else "#ffe681", hollow=r - 2 if z > 2 else 0)
    for side in (-1, 1):
        for turn in range(-90, 91, 6):
            a = math.radians(turn)
            s.box(side * (10 + math.cos(a) * 6) - 1, 23, base + 18 + math.sin(a) * 6, 2, 3, 2, deep)
    star = "00000100000 00001110000 00001110000 11111111111 01111111110 00111111100 00111111100 01111011110 01100000110"
    for row, line in enumerate(star.split()):
        for col, on in enumerate(line):
            if on == "1":
                s.box(col - 5, 34, base + 22 - row, 1, 2, 1, "#fffbe0")
    for side in (-1, 1):  # banners
        x = side * 42
        s.box(x - 1, 22, 1, 3, 3, 46, WOOD)
        s.box(x - 9, 22, 44, 19, 3, 2, DARK_WOOD)
        for a in range(-7, 8):
            for z in range(16, 44):
                if z - 16 < 4 - abs(a) * 0.55:
                    continue
                stripe = any(abs(z - m - abs(a) * -0.8) < 1.6 for m in (30, 37)) and abs(a) < 6
                s.put(x + a, 25, z, "#ffd15c" if stripe or abs(a) == 7 else "#8f2440")
    for x, y, tall in ((-62, 6, 26), (62, 6, 28)):
        tree(s, x, y, 1, tall, 17, ["#ffe3f0", "#ffbcd9", "#ff94c0", "#e56aa0"])
    for x, y, r in ((-30, 40, 4), (32, 40, 4), (-58, 36, 6), (58, 34, 6)):
        bush(s, x, y, 1, r, GREENS, "#ffd84a")
    tufts(s, tops, 380, ["#ffffff", "#ffd84a", "#ff9ac4"])
    return picture(s, [(0, "#3a4fae"), (0.5, "#8c8fe0"), (0.8, "#ffd08a"), (1, "#fff0b8")], 47, turn=0, middle=(0, -18, 25), rays=True)


def corner():
    """Mossy blocks for the top right corner of a sheet of paper."""
    s = Scene(53)
    for x in range(60):
        for z in range(60):
            across, down = 60 - x, 60 - z
            if across + down > 44 + math.sin(x * 0.4) * 6 + math.sin(z * 0.5) * 6 and min(across, down) > 7 + (x * 7 + z * 3) % 4:
                continue
            seam = (x + z // 6 % 2 * 4) % 8 == 0 or z % 6 == 0
            s.box(x, 0, z, 1, 5, 1, shade(rgb(STONE[(x // 8 + z // 6) % 4]), 0.7 if seam else 1))
    edge = sorted({(x, z) for x, _, z in s.cubes if (x - 1, 0, z) not in s.cubes or (x, 0, z - 1) not in s.cubes})
    for x, z in s.random.sample(edge, len(edge) // 3):
        s.blob(x, 5, z, 3.2, 2, 2.6, GREENS, 0.45, "leaf")
        for k in range(s.random.choice((0, 0, 4, 9))):
            s.put(x, 6, z - k, GREENS[min(4, k // 3 + 1)], "leaf")
    studio.clear()
    studio.cubes(s, turn=False)
    studio.sun((0.35, 1.0, -0.6), "#ffe6c0", 2.2, 6)
    studio.daybreak(warm=3.6)
    return studio.shoot(420, 420, (30, 0, 30), 62, 0, 64), {}
