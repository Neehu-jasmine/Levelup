"""The three floating worlds. All architecture is original."""

import math

from studio import mix, rgb, shade
from voxel import Scene, island, smooth_hills

GREENS = ["#a9d957", "#86c443", "#62a63a", "#3f8540", "#2b663c"]


def tree(s: Scene, x, y, z, tall, size, leaves, trunk="#6b4433"):
    lean = s.random.choice((-1, 1)) * tall / 6
    s.line((x, y, z), (x + lean, y, z + tall), 3 if tall > 10 else 2, trunk)
    for dx, dy, dz, part in ((0, 0, 0.3, 1), (0.75, 0.2, -0.1, 0.7), (-0.7, -0.3, 0, 0.72), (0.1, 0.8, -0.15, 0.66), (0.1, -0.75, 0.1, 0.66)):
        r = size * part
        s.blob(x + lean + dx * size, y + dy * size, z + tall + dz * size + size * 0.3, r, r, r * 0.68, leaves, 0.35, "leaf")


def pine(s: Scene, x, y, z, tall, greens=("#4d9a62", "#357a50", "#24603f")):
    s.box(x, y, z, 2, 2, 4, "#5b3a2a")
    for k in range(tall):
        ring = (1 - k / tall) * tall * 0.3 * (1.15 - 0.45 * (k % 5) / 4) + 0.7
        s.disc(x, y, z + 3 + k, ring, 1, greens[k % 5 // 2], "leaf", grain=0.16)


def bush(s: Scene, x, y, z, size, greens=GREENS, flower=None):
    s.blob(x, y, z, size, size, size * 0.8, greens[:4], 0.4, "leaf")
    if flower:
        for _ in range(int(size * 3)):
            turn = s.random.uniform(0, 6.28)
            s.put(x + math.cos(turn) * size * 0.75, y + math.sin(turn) * size * 0.75, z + size * s.random.uniform(0.2, 0.7), flower)


def tufts(s: Scene, tops, count, flowers, greens=GREENS):
    """Grass blades and flowers on open ground."""
    spots = [spot for spot in tops if (*spot, tops[spot] + 1) not in s.cubes]
    for x, y in s.random.sample(spots, min(count, len(spots))):
        z = tops[x, y] + 1
        if s.random.random() < 0.35 and flowers:
            s.put(x, y, z, greens[2])
            s.put(x, y, z + 1, s.random.choice(flowers))
        else:
            for k in range(s.random.randrange(1, 3)):
                s.put(x, y, z + k, greens[s.random.randrange(3)], "leaf")


def stream(s: Scene, tops, way, wide=3):
    """Water that runs along `way` and over the edge."""
    last = way[0]
    for a, b in zip(way, way[1:]):
        steps = int(math.dist(a, b)) + 1
        for n in range(steps + 1):
            cx, cy = mix(a, b, n / steps)
            if (round(cx), round(cy)) in tops:
                last = (round(cx), round(cy))
            for i in range(-wide - 1, wide + 2):
                for j in range(-wide - 1, wide + 2):
                    spot, far = (round(cx) + i, round(cy) + j), math.hypot(i, j)
                    if spot in tops and far <= wide + 1:
                        if s.cubes.get((*spot, tops[spot]), (0, 0))[1] == "water":
                            continue
                        wet = far <= wide
                        s.put(*spot, tops[spot], s.random.choice(["#4fc6f0", "#7fe0fa", "#3aa9e0"]) if wet else "#c9b795", "water" if wet else "paint")
    s.falls.append((*last, tops[last]))


# --- Naruto: a mountain dojo in autumn ---------------------------------------------------------


def swept_roof(s: Scene, cx, cy, z, wide, deep, color, dark, trim="#e8c27a"):
    """A tiled roof whose corners lift. `wide` and `deep` are half sizes."""
    for k in range(min(wide, deep)):
        a, b = wide - k, deep - k
        rise = int(k**0.86 * 0.62)
        for i in range(-a, a + 1):
            for j in range(-b, b + 1):
                if a - abs(i) > 1 and b - abs(j) > 1:
                    continue
                corner = (abs(i) / max(1, a)) * (abs(j) / max(1, b))
                lift = round(corner**5 * 5 * max(0, 1 - k / 7))
                ridge = (i if abs(j) == b else j) % 3 == 0
                s.box(cx + i, cy + j, z + rise + lift - 1, 1, 1, 2, trim if k == 0 else dark if ridge else color, grain=0.07)


def hall(s: Scene, cx, cy, z, wide, deep, tall, *, lit=True):
    """A timber room: dark posts, pale paper screens and warm light."""
    s.box(cx - wide, cy - deep, z, wide * 2 + 1, deep * 2 + 1, tall, "#f3e6cd", grain=0.03)
    for face, half in ((0, wide), (1, deep)):
        for a in range(-half, half + 1):
            for k in range(tall):
                post = a % 6 == half % 6 or k in (0, tall - 1)
                grid = (a + k) % 3 == 0
                if post:
                    look = ("#7a3626", "paint")
                elif lit and 1 < k < tall - 2:
                    look = ("#b98246", "paint") if a % 3 == 0 or k % 4 == 0 else ("#ffb04f", "glow")
                else:
                    look = ("#e8d5b0" if grid else "#f3e6cd", "paint")
                spot = (cx + a, cy + deep) if face == 0 else (cx + wide, cy + a)
                s.put(*spot, z + k, *look, grain=0.03)


def gate(s: Scene, x, y, z, wide, tall):
    red, dark = "#d8432f", "#33273f"
    for a in (-wide, wide):
        s.box(x + a - 2, y - 2, z, 5, 5, 3, "#8f8a99")
        s.box(x + a - 1, y - 1, z + 3, 3, 3, tall, red)
    s.box(x - wide - 3, y - 1, z + tall - 5, wide * 2 + 7, 2, 2, red)
    for a in range(-wide - 7, wide + 8):
        lift = round((abs(a) / (wide + 7)) ** 3 * 4)
        s.box(x + a, y - 1, z + tall + 2 + lift, 1, 3, 2, red)
        s.box(x + a, y - 2, z + tall + 4 + lift, 1, 5, 2, dark)
    s.box(x - 2, y + 1, z + tall - 4, 5, 1, 7, "#ffd15c")
    for a in range(-wide + 1, wide):  # rope and paper
        s.put(x + a, y + 1, z + tall - 7 - round(1.5 * math.cos(a / wide * 1.57)), "#f0dfba")
        if a % 6 == 0:
            s.box(x + a, y + 1, z + tall - 12, 2, 1, 4, "#fffaf0")


def lantern(s: Scene, x, y, z):
    grey = "#a7a3b3"
    s.box(x - 1, y - 1, z, 3, 3, 1, grey)
    s.box(x, y, z + 1, 1, 1, 4, grey)
    s.box(x - 1, y - 1, z + 5, 3, 3, 3, "#ff9f38", "glow")
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        s.box(x + a, y + b, z + 5, 1, 1, 3, grey)
    s.box(x - 2, y - 2, z + 8, 5, 5, 1, grey)
    s.box(x - 1, y - 1, z + 9, 3, 3, 1, grey)


def bamboo(s: Scene, x, y, z, count):
    for _ in range(count):
        a, b, tall = x + s.random.randrange(-6, 7), y + s.random.randrange(-6, 7), s.random.randrange(16, 30)
        for k in range(tall):
            s.put(a, b, z + k, "#4f8f3f" if k % 5 == 0 else "#8ccb57")
        for _ in range(9):
            s.blob(a + s.random.randrange(-3, 4), b + s.random.randrange(-3, 4), z + tall - s.random.randrange(0, 11), 1.8, 1.8, 0.9, ["#b7e06d", "#8ccb57", "#5aa348"], 0.5, "leaf")


def village() -> Scene:
    s = Scene(7)
    gold = ["#f2b24a", "#e2953a", "#cf7a30", "#a85c2c", "#8a4a2c"]
    maple = ["#ffc24d", "#ff943a", "#f0602f", "#cf3a30", "#96283a"]
    crimson = ["#ff7a4a", "#ee4a38", "#c9303c", "#8f2340"]

    def hill(x, y):
        back = -(x + y)
        return 10 if back > 26 else 6 if back > 12 else 3 if back > -4 else 0

    tops = island(s, 56, 9, 58, gold, "#8a5638", ("#8a5a4c", "#6b4350", "#a26e52", "#553a52"), vines=0.3, hill=hill)
    stream(s, tops, [(-30, 4), (-22, 14), (-14, 26), (-14, 60)], 3)
    # Path and steps from the gate to the pagoda.
    for k in range(-20, 46):
        for i in range(-4, 5):
            spot = (12 + i, k)
            if spot in tops and (i * 3 + k * 2) % 7:
                s.put(*spot, tops[spot], "#e6d3ab" if (i // 2 + k // 3) % 2 else "#d2bb8d")
    # The great pagoda.
    cx, cy, z = -10, -20, 11
    s.box(cx - 19, cy - 19, z - 4, 39, 39, 5, "#9b95a6")
    for wide, tall in ((15, 11), (12, 9), (9, 8), (6, 7)):
        hall(s, cx, cy, z, wide, wide, tall)
        swept_roof(s, cx, cy, z + tall, wide + 7, wide + 7, "#3b6a94", "#28496f")
        z += tall + round((wide + 7) ** 0.86 * 0.36)
    for k in range(20):
        s.disc(cx, cy, z + 2 + k, 2.4 if k % 4 == 0 and k < 16 else 0.8, 1, "#ffd15c", "metal")
    # The dojo and its open training floor.
    dz = 4
    s.box(18, -26, dz - 1, 30, 22, 4, "#8b5a3a")
    hall(s, 33, -15, dz + 3, 12, 8, 9)
    swept_roof(s, 33, -15, dz + 12, 17, 13, "#8f3a3a", "#6b2836")
    s.box(-46, 16, 1, 22, 18, 2, "#b98a56")
    for a in range(0, 22, 4):
        s.box(-46 + a, 16, 3, 1, 18, 1, "#9a6d42")
    for x, y in ((-42, 21), (-36, 27), (-31, 20)):  # training dummies
        s.box(x, y, 4, 2, 2, 11, "#c98f55")
        s.box(x - 3, y, 10, 8, 2, 2, "#a86f42")
        s.box(x, y, 8, 2, 2, 2, "#f0e2c4")
    for x, y in ((26, 18), (38, 8)):  # round targets on posts
        s.box(x, y, 1, 2, 2, 12, "#7a4a32")
        for i in range(-5, 6):
            for k in range(-5, 6):
                far = math.hypot(i, k)
                if far <= 5.2:
                    s.put(x + i, y + 2, 13 + k, "#e2402f" if far < 1.6 or 3 < far < 4.3 else "#fff3dc")
    gate(s, 12, 40, 1, 11, 25)
    for x, y in ((4, 30), (20, 30), (4, 14), (20, 14), (24, 2)):
        lantern(s, x, y, tops.get((x, y), 0) + 1)
    for x, y, color in ((-2, 44, "#2f5a9a"), (27, 44, "#2f5a9a"), (-24, 4, "#d8432f")):  # banners
        base = tops.get((x, y), 0) + 1
        s.box(x, y, base, 1, 1, 24, "#4a3140")
        s.box(x + 1, y, base + 9, 5, 1, 14, color)
        s.box(x + 2, y + 1, base + 13, 3, 1, 6, "#fff3dc")
    for x, y, tall, size, leaves in ((-44, -8, 17, 12, maple), (-32, -34, 20, 12, crimson), (22, -42, 18, 12, maple), (46, 2, 13, 9, crimson), (-34, 42, 12, 8, maple), (44, 24, 9, 7, maple), (-48, 12, 8, 6, crimson)):
        tree(s, x, y, tops.get((x, y), 2) + 1, tall, size, leaves)
    bamboo(s, 50, -14, 4, 9)
    for x, y, r in ((-8, 48, 3), (30, 40, 4), (48, 18, 4), (-24, 36, 4), (-52, 4, 3)):
        s.blob(x, y, tops.get((x, y), 0) + 1, r, r, r * 0.8, ["#b9b3c4", "#8f899d", "#6d6780"], 0.2)
    tufts(s, tops, 420, ["#fff3dc", "#ff7a4a"], gold[:3])
    return s


# --- Avengers: a headquarters of glass, metal and blue light -----------------------------------

BLUE, WHITE, STEEL, DARK = "#1fa8ff", "#e6eef5", "#9fb2c4", "#3a4a62"


def glass_tower(s: Scene, cx, cy, z, rx, ry, tall, *, taper=0.25, twist=0.0, fins=True):
    """A rounded tower: glass between white floors, with blue light in its seams."""
    for k in range(tall):
        t = k / tall
        a, b = rx * (1 - taper * t**1.7), ry * (1 - taper * t**1.7)
        dx, dy = math.sin(t * 3) * twist, math.cos(t * 3) * twist
        reach = math.ceil(max(a, b)) + 1
        for i in range(-reach, reach + 1):
            for j in range(-reach, reach + 1):
                far = (abs(i) / a) ** 3.2 + (abs(j) / b) ** 3.2
                if far > 1:
                    continue
                rim = (abs(i) + 1) / a > (1 - (abs(j) / b) ** 3.2) ** 0.3125 or (abs(j) + 1) / b > (1 - (abs(i) / a) ** 3.2) ** 0.3125
                spot = (cx + i + dx, cy + j + dy, z + k)
                if not rim or k == tall - 1:
                    s.put(*spot, STEEL, "metal", 0.02)
                elif k % 9 == 0:
                    s.put(*spot, WHITE, "metal", 0.02)
                elif k % 9 == 1 and k > 6:
                    s.put(*spot, BLUE, "glow", 0.02)
                elif fins and (i + j * 2) % 5 == 0:
                    s.put(*spot, "#c3d2df", "metal", 0.03)
                else:
                    lamp = s.random.random() < 0.07
                    s.put(*spot, "#bfeaff" if lamp else s.random.choice(["#2f6ea8", "#2a5f97", "#3b81b8"]), "glow" if lamp else "glass", 0.05)


def ring(s: Scene, cx, cy, z, inner, outer, h, color, kind="metal", gap=None):
    for i in range(-outer, outer + 1):
        for j in range(-outer, outer + 1):
            if inner <= math.hypot(i, j) <= outer and not (gap and gap(math.degrees(math.atan2(j, i)))):
                for k in range(h):
                    s.put(cx + i, cy + j, z + k, color, kind, 0.03)


def pad(s: Scene, cx, cy, z, r):
    """A round landing pad on a thick white disc."""
    s.disc(cx, cy, z, r, 2, STEEL, "metal")
    s.disc(cx, cy, z + 2, r, 1, WHITE, "metal")
    s.disc(cx, cy, z + 2, r * 0.82, 1, "#51627a")
    ring(s, cx, cy, z + 2, round(r * 0.6), round(r * 0.7), 1, BLUE, "glow")
    for a in range(-int(r * 0.32), int(r * 0.32) + 1):
        s.box(cx + a, cy - 1, z + 2, 1, 2, 1, WHITE)
        s.box(cx - 1, cy + a, z + 2, 2, 1, 1, WHITE)


def jet(s: Scene, x, y, z):
    """A small aircraft at rest, nose to the lower left."""
    for n in range(17):
        wide = 1 if n < 3 else 2
        s.box(x - wide, y - n, z, wide * 2 + 1, 1, 3 if n < 13 else 2, "#d9e3ec" if n % 5 else STEEL, "metal")
    s.box(x - 1, y - 5, z + 3, 3, 4, 1, "#2f6ea8", "glass")
    for a in range(9):
        s.box(x + 3 + a, y - 8 - a // 2, z + 1, 1, 6 - a // 2, 1, "#b7c7d6", "metal")
        s.box(x - 3 - a, y - 8 - a // 2, z + 1, 1, 6 - a // 2, 1, "#b7c7d6", "metal")
    for side in (-2, 2):
        s.box(x + side, y - 17, z + 1, 1, 1, 2, BLUE, "glow")


def headquarters() -> Scene:
    s = Scene(11)
    lawn = ["#9fd06a", "#7dbb55", "#5a9d4c", "#3f7f4c", "#2d6248"]
    tops = island(s, 54, 8, 56, lawn, "#59687a", ("#5e728c", "#465a78", "#7489a0", "#3a4968"), vines=0.12, hill=lambda x, y: 2 if x + y < 10 else 0)
    stream(s, tops, [(30, 2), (34, 22), (30, 60)], 3)
    # A metal collar round the rock, and engines that hold the island up.
    for turn in range(0, 720):
        a = math.radians(turn / 2)
        for r in (52, 53, 54, 55):
            x, y = math.cos(a) * r, math.sin(a) * r
            lit = turn // 24 % 5 == 0
            s.box(x, y, -11, 1, 1, 5, STEEL if r < 55 or not lit else WHITE, "metal")
            if r == 55:
                s.box(x, y, -9, 1, 1, 1, BLUE, "glow")
    for x, y in ((40, 22), (20, 42), (44, -18), (-18, 44)):
        s.disc(x, y, -22, 6, 12, STEEL, "metal")
        s.disc(x, y, -24, 7, 3, WHITE, "metal")
        s.disc(x, y, -27, 5, 3, "#2a3850", "metal")
        s.disc(x, y, -29, 4, 3, BLUE, "glow")
        for k in range(14):
            s.disc(x, y, -30 - k, max(0.8, 3.4 - k * 0.22), 1, "#5cc9ff" if k < 5 else BLUE, "glow")
    # Plaza.
    s.disc(-4, -4, 2, 39, 2, "#c7d2dc")
    ring(s, -4, -4, 3, 36, 37, 1, BLUE, "glow")
    for turn in range(0, 360, 45):
        a = math.radians(turn)
        s.line((-4 + math.cos(a) * 18, -4 + math.sin(a) * 18, 3), (-4 + math.cos(a) * 36, -4 + math.sin(a) * 36, 3), 2, "#8fa3b7")
    # Towers, joined by bridges, round a shining core.
    glass_tower(s, -12, -14, 4, 14, 14, 92, taper=0.6)
    glass_tower(s, 12, -26, 4, 9, 9, 58, taper=0.35)
    glass_tower(s, -28, 6, 4, 9, 9, 50, taper=0.35)
    glass_tower(s, 24, -8, 4, 7, 7, 34, taper=0.2)
    glass_tower(s, -14, 20, 4, 7, 7, 26, taper=0.2)
    for z, r in ((34, 17), (60, 14)):
        ring(s, -12, -14, z, 10, r, 2, WHITE, "metal")
        ring(s, -12, -14, z - 1, r, r, 1, BLUE, "glow")
    s.disc(-12, -14, 96, 5, 3, WHITE, "metal")
    s.disc(-12, -14, 99, 3, 9, BLUE, "glow")
    ring(s, -12, -14, 103, 7, 9, 2, WHITE, "metal")
    s.disc(-12, -14, 108, 1.4, 14, STEEL, "metal")
    s.disc(-12, -14, 122, 1.4, 2, "#ffffff", "glow")
    s.line((-12, -14, 44), (12, -26, 44), 4, WHITE, "metal")
    s.line((-12, -14, 30), (-28, 6, 30), 4, WHITE, "metal")
    # A dome, two pads with a jet, and lamps.
    for k in range(12):
        r = math.sqrt(max(0, 13**2 - (k * 1.05) ** 2))
        ring(s, 16, 16, 4 + k, max(0, round(r) - 2), round(r), 1, "#3b81b8" if k % 4 else WHITE, "glass" if k % 4 else "metal")
    s.disc(16, 16, 15, 5, 1, BLUE, "glow")
    s.disc(42, 4, -6, 4, 12, STEEL, "metal")
    pad(s, 42, 4, 6, 14)
    jet(s, 42, 12, 9)
    s.line((-24, 24, 14), (-34, 34, 14), 5, STEEL, "metal")
    pad(s, -38, 38, 14, 12)
    for n in range(12):
        a = math.radians(n * 30 + 8)
        x, y = -4 + math.cos(a) * 33, -4 + math.sin(a) * 33
        s.box(x, y, 4, 1, 1, 6, STEEL, "metal")
        s.box(x, y, 10, 1, 1, 2, "#d6f6ff", "glow")
    for x, y, r in ((44, 26, 5), (30, 38, 5), (4, 46, 5), (-10, 44, 4), (48, -20, 5), (-46, 14, 5), (22, 30, 4)):
        bush(s, x, y, tops.get((x, y), 0) + 2, r, lawn, "#dff4ff")
    for x, y in ((36, 34), (12, 48), (-24, 46), (52, 12)):
        tree(s, x, y, tops.get((x, y), 0) + 1, 9, 6, ["#b6e36e", "#86c653", "#5aa04a", "#3a7d48"])
    tufts(s, tops, 200, ["#e8f7ff", "#8fdcff"], lawn[:3])
    return s


# --- Harry Potter: a castle of many towers -----------------------------------------------------

STONE, PALE, COOL = "#cbb795", "#e9dbba", "#a08e7c"


def masonry(s: Scene, x, y, z, n):
    """The colour of a stone in a wall of uneven courses."""
    course = z // 3
    mark = ((n + course * 4) // 6 * 31 + course * 17) % 11
    joint = z % 3 == 0 or (n + course * 4) % 6 == 0
    return shade(mix(rgb(STONE), rgb(COOL), mark / 13), 0.82 if joint else 1.05)


def window(s: Scene, spot, across, z, tall):
    """An arched window with light behind it. `across` steps along the wall."""
    x, y = spot
    dx, dy = across
    for i in (-1, 0, 1):
        for k in range(tall - abs(i)):
            s.put(x + dx * i, y + dy * i, z + k, "#ffae3d", "glow", 0.05)
    for k in range(tall + 1):
        s.put(x + dx * 2, y + dy * 2, z + k, PALE)
        s.put(x - dx * 2, y - dy * 2, z + k, PALE)


def spire(s: Scene, x, y, z, r, tall, color, dark, flag=None):
    for k in range(tall):
        t = k / tall
        ring_ = (r + 2.4) * (1 - t) ** 1.12 + 0.4
        s.disc(x, y, z + k, ring_, 1, dark if k % 3 == 0 else color, grain=0.13)
    s.box(x, y, z + tall, 1, 1, 5, "#ffd15c", "metal")
    if flag:
        for n in range(8):
            s.box(x + 1 + n, y, z + tall + 1 + round(math.sin(n * 0.9)), 1, 1, 4 if n < 6 else 2, flag)


def round_tower(s: Scene, x, y, z, r, tall, roof, dark, *, steep=3.0, flag=None, every=15):
    for k in range(tall):
        wide = r + (0.9 if k < 3 else 0)
        for i in range(-r - 1, r + 2):
            for j in range(-r - 1, r + 2):
                if math.hypot(i, j) <= wide:
                    turn = int((math.atan2(j, i) + 3.2) * r)
                    s.put(x + i, y + j, z + k, masonry(s, x, y, z + k, turn), grain=0.05)
    for k in range(4):  # the head of the tower stands out on corbels
        s.disc(x, y, z + tall + k, r + 1 + min(k, 1), 1, PALE if k in (1, 3) else STONE)
    for n in range(int(r * 6)):
        a = n / (r * 6) * 6.28
        if n % 4 < 2:
            s.box(x + round(math.cos(a) * (r + 1.6)), y + round(math.sin(a) * (r + 1.6)), z + tall + 4, 1, 1, 2, PALE)
    for k in range(8, tall - 5, every):
        window(s, (x, y + r), (1, 0), z + k, 5)
        window(s, (x + r, y), (0, 1), z + k + 4, 5)
    spire(s, x, y, z + tall + 4, r, int(r * steep), roof, dark, flag)


def block(s: Scene, x, y, z, w, d, h, *, step=9, tall=8, first=6, teeth=True):
    """A stone building with rows of arched windows."""
    for i in range(w):
        for j in range(d):
            for k in range(h):
                edge = i in (0, w - 1) or j in (0, d - 1)
                s.put(x + i, y + j, z + k, masonry(s, x, y, z + k, i + j) if edge else STONE, grain=0.05)
    for k in range(first, h - tall, tall + 7):
        for i in range(step // 2, w - 2, step):
            window(s, (x + i, y + d - 1), (1, 0), z + k, tall)
        for j in range(step // 2, d - 2, step):
            window(s, (x + w - 1, y + j), (0, 1), z + k, tall)
    for i in range(step - 1, w - 1, step):  # buttresses
        s.box(x + i, y + d, z, 1, 2, int(h * 0.75), COOL)
    for j in range(step - 1, d - 1, step):
        s.box(x + w, y + j, z, 2, 1, int(h * 0.75), COOL)
    s.box(x - 1, y - 1, z + h, w + 2, d + 2, 1, PALE)
    if teeth:
        for i in range(-1, w + 1):
            if i % 4 < 2:
                s.box(x + i, y + d, z + h + 1, 1, 1, 2, PALE)
        for j in range(-1, d + 1):
            if j % 4 < 2:
                s.box(x + w, y + j, z + h + 1, 1, 1, 2, PALE)


def ridge_roof(s: Scene, x, y, z, w, d, color, dark):
    """A steep roof whose ridge runs along x."""
    for k in range(d // 2 + 1):
        tone = dark if k % 3 == 0 else color
        s.box(x - 1, y - 1 + k, z + round(k * 1.5), w + 2, d + 2 - 2 * k, 2, tone, grain=0.1)
    s.box(x - 1, y + d // 2, z + round(d * 0.75) + 1, w + 2, 1, 1, "#ffd15c", "metal")


def crystal(s: Scene, x, y, z, tall, color="#7a52ff"):
    for k in range(tall):
        r = min(2, k + 1) if k < tall * 0.6 else max(0, round((tall - k) * 0.5))
        s.disc(x, y, z + k, r, 1, color if k % 4 else "#b49cff", "glow", grain=0.08)


def islet(s: Scene, cx, cy, z, r, greens=GREENS):
    """A scrap of ground that floats on its own."""
    small = Scene(cx * 7 + cy)
    tops = island(small, r, 3, r * 1.7, greens, "#6f5a48", ("#7f7690", "#5d5578", "#9a8a8e"), vines=0.3, long=8)
    s.add(small, cx, cy, z)
    return tops


def castle() -> Scene:
    s = Scene(5)
    wine, wined, slate, slated = "#a82f49", "#7a1f3a", "#3d6f86", "#2a5068"

    def hill(x, y):
        far = math.hypot(x + 8, y + 8)
        return 12 if far < 40 else 8 if far < 47 else 4 if far < 55 else 0

    tops = island(s, 68, 11, 78, GREENS, "#75604c", ("#7c7694", "#5b5680", "#978ba0", "#4a4670", "#8a7a82"), vines=0.2, long=18, hill=hill)
    stream(s, tops, [(26, 6), (40, 18), (48, 34), (50, 70)], 3)
    stream(s, tops, [(-30, 30), (-22, 50), (-22, 80)], 4)
    base = 13
    # Lower walls, the great hall, the keep and everything that climbs above it.
    block(s, -40, -40, base, 62, 58, 14, step=10, tall=6, first=5)
    block(s, -34, -4, base + 14, 44, 18, 20, step=8, tall=12, first=4)
    ridge_roof(s, -34, -4, base + 36, 44, 18, wine, wined)
    block(s, -30, -36, base + 14, 34, 32, 40, step=8, tall=8)
    ridge_roof(s, -30, -36, base + 56, 34, 32, slate, slated)
    # The gatehouse.
    block(s, 4, 6, base - 6, 16, 18, 24, step=20, teeth=True)
    for i in range(-4, 5):
        for k in range(15 - abs(i)):
            s.put(12 + i, 24, base - 6 + k, "#5a3525" if abs(i) < 4 else PALE)
    s.box(11, 25, base + 2, 2, 1, 2, "#ffd15c", "metal")
    for r, x, y, tall, roof, dark, steep, flag, z in (
        (8, -14, -20, 92, slate, slated, 3.6, "#ffcf5c", base),
        (6, -34, -34, 74, wine, wined, 3.6, "#ffcf5c", base),
        (6, 6, -34, 66, wine, wined, 3.6, None, base),
        (5, 8, -4, 58, slate, slated, 3.5, "#e85d5d", base),
        (5, -36, 4, 50, slate, slated, 3.5, None, base),
        (7, -40, 18, 30, wine, wined, 3.0, "#ffcf5c", base - 3),
        (6, 22, -40, 34, slate, slated, 3.2, None, base - 3),
        (6, 22, 16, 26, wine, wined, 3.0, "#e85d5d", base - 5),
        (4, 3, 25, 20, slate, slated, 3.0, None, base - 7),
        (3, -22, 14, 48, wine, wined, 4.2, None, base),
        (3, -2, -14, 76, wine, wined, 4.2, None, base),
    ):
        round_tower(s, x, y, z, r, tall, roof, dark, steep=steep, flag=flag)
    # A bridge on arches to a round tower standing on its own rock.
    for n in range(34):
        s.box(24 + n, -12, base + 3, 1, 7, 2, STONE)
        s.box(24 + n, -12, base + 5, 1, 1, 2 if n % 4 < 2 else 1, PALE)
        s.box(24 + n, -6, base + 5, 1, 1, 2 if n % 4 < 2 else 1, PALE)
        drop = round(9 - 8 * abs(math.sin(n / 34 * math.pi * 3)))
        s.box(24 + n, -10, base + 3 - drop, 1, 3, drop, COOL)
    s.disc(60, -9, -14, 9, base + 16, COOL)
    round_tower(s, 60, -9, base, 6, 26, slate, slated, steep=3.2, flag="#ffcf5c")
    # Path down to the shore.
    for k in range(25, 66):
        for i in range(-3, 4):
            spot = (12 + i, k)
            if spot in tops and (i + k * 2) % 5:
                s.put(*spot, tops[spot], "#d9c9a4")
    for x, y, tall in ((-54, 14, 24), (-50, 28, 18), (-58, -6, 26), (36, 30, 20), (28, 40, 24), (44, 10, 17), (-8, 52, 20), (-34, 48, 24), (36, -34, 26), (46, -28, 20), (-6, 40, 14), (30, 54, 16), (-44, 40, 15), (56, 14, 18)):
        pine(s, x, y, tops.get((x, y), 0) + 1, tall)
    for x, y, r, flower in ((2, 56, 4, "#ffd6ef"), (22, 60, 4, "#fff3a8"), (40, 44, 5, "#ffd6ef"), (-28, 58, 4, "#c9b6ff"), (-50, 38, 4, "#fff3a8"), (0, 34, 4, "#ffd6ef"), (54, 24, 4, "#c9b6ff")):
        bush(s, x, y, tops.get((x, y), 0) + 2, r, GREENS, flower)
    # What the magic holds up: candles, crystals, and steps that lead nowhere yet.
    for x, y, z in ((24, 44, 32), (34, 34, 42), (12, 54, 26), (40, 20, 54), (-14, 50, 34), (48, 36, 30), (-30, 44, 44), (2, 48, 44)):
        s.box(x, y, z, 2, 2, 6, "#fff3dc")
        s.box(x, y, z + 6, 1, 1, 2, "#ffb84d", "glow")
    for x, y, z, tall in ((62, 34, 4, 13), (-62, 26, 10, 12), (-6, 74, -14, 10)):
        crystal(s, x, y, z, tall)
    for n in range(7):
        s.box(54 + n * 3, 26 - n * 5, 6 + n * 5, 7, 5, 2, PALE)
        s.box(55 + n * 3, 27 - n * 5, 4 + n * 5, 5, 3, 2, COOL)
    tufts(s, tops, 520, ["#fff3a8", "#ffd6ef", "#c9b6ff"])
    return s


def drifter(seed: int, radius: int, what: str = "") -> Scene:
    """Small far islands that give the sky its scale."""
    s = Scene(seed)
    tops = island(s, radius, 4, radius * 1.6, GREENS, "#75604c", ("#6f7a9a", "#55608a", "#8f86a0"), vines=0.25, long=radius // 2 + 5, hill=smooth_hills(seed, 2))
    if what == "blossom":
        tree(s, 0, 0, 2, radius // 2 + 4, radius * 0.5, ["#ffe3ee", "#ffc2d9", "#f59abf", "#c56a9e"], "#5d4150")
    elif what == "arch":
        for x in (-8, 6):
            block(s, x, -3, 1, 4, 5, 20, step=20)
        s.box(-9, -3, 20, 20, 5, 4, PALE)
        s.box(-6, 0, 18, 13, 1, 2, "#7fe3ff", "glow")
    elif what == "trees":
        for x, y in ((-6, 2), (5, -4), (3, 8)):
            pine(s, x, y, tops.get((x, y), 0) + 1, radius)
    stream(s, tops, [(0, 4), (4, radius + 4)], 2) if radius > 16 else None
    tufts(s, tops, radius * 5, ["#fff3a8", "#ffd6ef"])
    return s


def cloud(seed: int, long: int, tall: int) -> Scene:
    """Heaped cloud with a flat foot: big billows with many small ones on their sunny side."""
    s = Scene(seed)
    pick = s.random
    for n in range(long // 7):
        t = (n + pick.random()) / (long // 7) * 2 - 1
        size = (1 - t * t * 0.85) * tall * pick.uniform(0.34, 0.6) + 2
        along, off = t * long / 2, pick.uniform(-0.4, 0.4) * tall
        cx, cy, cz = along * 0.71 + off, -along * 0.71 + off, pick.uniform(0.1, 0.55) * tall * (1 - abs(t))
        s.blob(cx, cy, cz, size, size, size * 0.8, ["#ffffff"], 0.1, "cloud")
        for _ in range(7):
            turn, up = pick.uniform(0, 6.28), pick.uniform(0.05, 1)
            flat, r = math.sqrt(1 - up * up), size * pick.uniform(0.25, 0.42)
            s.blob(cx + math.cos(turn) * flat * size, cy + math.sin(turn) * flat * size, cz + up * size * 0.8, r, r, r * 0.85, ["#ffffff"], 0.15, "cloud")
    for spot in [p for p in s.cubes if p[2] < -tall * 0.08]:
        del s.cubes[spot]
    return s
