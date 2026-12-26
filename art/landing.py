"""The scenes on the landing page: the ledge with the boy, a gulmohar tree, and clouds."""

import math

from boy import dog
from player import boy
from studio import Sculpt, bricks, group, mix, rgb, scatter, shade

GRASS = ["#b8dc3c", "#94c832", "#6fae2c", "#4c8f2f", "#2f7038"]
STONE = ["#5d6fa3", "#48588c", "#3a4878", "#8a6a5f", "#a97855", "#2e3a68"]

LEAN = 0.5  # how far the ground turns its right side towards us


def ground(height, left, right, near, far, deep, seed, size=1.5):
    """Stone blocks under grass that spills over their edges. `height(i, j)` is in blocks, or None for no ground."""
    pick = scatter(seed)
    stones, turf = [], []
    bit = size / 3
    for i in range(left, right):
        for j in range(near, far):
            top = height(i, j)
            if top is None:
                continue
            x, y = i * size, j * size
            front = height(i, j - 1) if j > near else None
            beside = height(i + 1, j)
            for k in range(deep):
                hidden = front is not None and front >= top - k and beside is not None and beside >= top - k
                if hidden and k > 0:
                    continue
                color = shade(pick.choice(STONE), pick.uniform(0.8, 1.15))
                push = pick.choice([0, 0, 0.12, -0.12, -0.3])
                stones.append(((x + push * 0.5, y + push, (top - k - 0.5) * size - bit), (size * 0.97, size * 0.97, size * 0.96), color))
            for a in range(3):
                for b in range(3):
                    tall = bit * pick.choice([1, 1, 1, 1.25, 1.5])
                    color = shade(GRASS[pick.choice([0, 1, 1, 1, 2, 2, 3])], pick.uniform(0.92, 1.08))
                    turf.append(((x + (a - 1) * bit, y + (b - 1) * bit, top * size - bit + tall / 2), (bit, bit, tall), color))
            for open_, along, off in ((front is None or front < top, 0, (0, -1)), (beside is None or beside < top, 1, (1, 0))):
                if not open_:
                    continue
                for a in range(3):
                    long = pick.choice([1, 1, 2, 2, 3, 4]) + (pick.randrange(4, 11) if pick.random() < 0.12 else 0)
                    for n in range(long):
                        color = shade(GRASS[min(4, 1 + n // 2 + pick.randrange(2))], pick.uniform(0.9, 1.1))
                        across = (a - 1) * bit
                        spot = (x + across, y - size / 2 - bit * 0.3) if along == 0 else (x + size / 2 + bit * 0.3, y + across)
                        turf.append(((*spot, top * size - bit * (n + 0.6)), (bit * 0.96, bit * 0.7, bit) if along == 0 else (bit * 0.7, bit * 0.96, bit), color))
    bricks(stones, lean=LEAN, bevel=0.09)
    bricks(turf, lean=LEAN)


def leaves(at, radii, size, colors, pick, taken, low=-1.0):
    """A leafy ball: a closed shell of cubes, lighter towards the top, with a few loose ones outside it."""
    boxes = []
    thick = 2.2 * size / min(radii)
    span = [range(math.floor((c - r) / size) - 1, math.ceil((c + r) / size) + 2) for c, r in zip(at, radii)]
    for spot in ((i, j, k) for i in span[0] for j in span[1] for k in span[2]):
        way = [(n * size - c) / r for n, c, r in zip(spot, at, radii)]
        far = math.sqrt(sum(w * w for w in way))
        if spot in taken or not 1 - thick < far < pick.uniform(0.92, 1.1) or way[2] < low:
            continue
        taken.add(spot)
        tone = (0.5 - way[2] / max(far, 0.01) * 0.5) * (len(colors) - 1) + pick.uniform(-0.7, 0.7)
        color = colors[min(len(colors) - 1, max(0, round(tone)))]
        boxes.append((tuple(n * size for n in spot), size, shade(color, pick.uniform(0.94, 1.06)), "leaf"))
    return boxes


def clump(x, y, z, pick, kind):
    """A tuft of tall grass, a leafy bush or a patch of small wild flowers."""
    boxes = []
    if kind == "bush":
        size = pick.uniform(0.7, 1.15)
        boxes = leaves((x, y, z + size * 0.2), (size, size, size * 0.85), 0.17, GRASS, pick, set(), -0.5)
    else:
        for _ in range(16 if kind == "grass" else 9):
            a, b, tall = x + pick.uniform(-0.7, 0.7), y + pick.uniform(-0.5, 0.5), pick.uniform(0.35, 1.0)
            boxes.append(((a, b, z + tall / 2), (0.1, 0.1, tall), GRASS[pick.randrange(1, 4)], "leaf"))
            if kind != "grass":
                boxes += [((a + c * 0.13, b, z + tall + d * 0.13), 0.13, "#ffc62e" if c == d == 0 else kind) for c, d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
    bricks(boxes)


def marigold(x, y, z, pick, color):
    stem = pick.uniform(0.8, 1.5)
    bricks([((x + 0.1, y, z + stem / 2), (0.12, 0.12, stem), "#3f8a3a"), ((x + 0.25, y, z + stem * 0.45), (0.3, 0.12, 0.12), "#4f9a3a")])
    petals = [((x + 0.1 + a * 0.24, y + b * 0.24, z + stem + 0.12 + (a == b == 0) * 0.16), 0.25, color) for a in (-1, 0, 1) for b in (-1, 0, 1) if abs(a) + abs(b) < 2]
    bricks(petals)


def ledge():
    """The edge of the ordinary world. The ground stretches a long way to the left."""
    def height(i, j):
        if i > 5 or (i > 3 and j < 0) or (i == 5 and j > 3):
            return None
        if j < -2:
            return -2 if i < -4 else None if i > 0 else -3
        if j < 0:
            return -1 if i < 1 else None
        return 0

    ground(height, -48, 6, -4, 6, 13, 3)
    bricks([((-37.5, 9, -10), (90, 1, 18), "#1b2350")])  # no sky between the stones
    boy((-0.4, 1.6, -0.1))
    dog((5.6, 2.6, -0.1), -28, 0.98)
    pick = scatter(4)
    for x, y, z in ((-4.6, 0.3, -0.4), (-6.2, 1.2, -0.4), (-9.5, 0.6, -0.4), (-5.2, -2.2, -1.9), (-1.4, -2.3, -1.9), (-14, 0.5, -0.4), (-18.5, -2, -1.9), (-11, -4.4, -3.4), (-23, 0.6, -0.4), (6.4, 0.6, -0.4), (-29, -2, -1.9), (-34, 0.7, -0.4), (-8, 3.5, -0.4), (-16, 3.8, -0.4)):
        marigold(x, y, z, pick, pick.choice(["#ffb21f", "#ff7a1f", "#ffd84a"]))
    levels = [(0.3, 0), (3.6, 0), (-2.4, -1.5), (-4.6, -3)]
    for n in range(74):
        y, z = levels[n % 4]
        x = pick.uniform(-41, -4.5 if n % 4 != 3 else -9)
        clump(x + y * LEAN, y + pick.uniform(-0.6, 0.6), z, pick, pick.choice(["grass", "grass", "grass", "bush", "#ffffff", "#8fc4ff", "#ff9ac4"]))
    for x, y, kind in ((8.6, 1.0, "#ffffff"), (8.8, 3.6, "bush"), (3.6, 0.4, "grass"), (-3.6, 4.2, "#8fc4ff"), (9.2, 0.2, "grass"), (1.2, 0.2, "#ff9ac4")):
        clump(x, y, 0, pick, kind)
    # A dumbbell and a glass of tea on the grass.
    s = Sculpt()
    kit = group((-5.4, 0.6, 0.75), 20)
    s.tube([(-0.8, 0, 0), (0.8, 0, 0)], [0.13, 0.13], "#d5dcf2", kit)
    for side in (-1, 1):
        s.tube([(side * 0.7, 0, 0), (side * 1.05, 0, 0)], [0.55, 0.55], "#2b3568", kit)
        s.tube([(side * 1.05, 0, 0), (side * 1.3, 0, 0)], [0.4, 0.4], "#ff5148", kit)
    s.carve(0.12, turn=20)


def gulmohar():
    """A flame tree in full flower, leaning into the picture from the right."""
    pick = scatter(12)

    def height(i, j):
        return None if i < -3 + (j < 0) else (0 if j >= 0 else -1)

    ground(height, -4, 12, -2, 4, 12, 9)
    trunk = []
    ways = [
        [(4.5, 2, 0), (3.6, 2, 4), (4.2, 2, 8), (2.6, 2, 12)],
        [(4.0, 2, 7), (6.5, 2, 10), (7.5, 2, 14)],
        [(3.4, 2, 10), (0, 2, 12.5), (-2.5, 2, 13)],
    ]
    for n, way in enumerate(ways):
        for a, b in zip(way, way[1:]):
            for k in range(9):
                t = k / 9
                spot = mix(a, b, t)
                thick = (1.5 if n == 0 else 0.95) - spot[2] * 0.045
                for _ in range(5):
                    off = [pick.uniform(-0.4, 0.4) * thick for _ in range(3)]
                    trunk.append((tuple(s + o for s, o in zip(spot, off)), thick * pick.uniform(0.7, 1), shade(pick.choice(["#6b4a52", "#8a5c4d", "#4d3850"]), pick.uniform(0.85, 1.15))))
    for a in range(7):
        trunk.append(((4.5 + math.cos(a) * 1.4, 2 + math.sin(a) * 1.4, 0.3), pick.uniform(0.7, 1.1), "#6b4a52"))
    bricks(trunk)
    for x, y, kind in ((-2, 0, "#ffffff"), (0.5, 3, "bush"), (8, 0.5, "grass"), (1.8, -0.4, "grass"), (10, 2, "bush"), (-3, 2.6, "#8fc4ff")):
        clump(x, y, 0, pick, kind)
    reds = ["#ffb072", "#ff8a4f", "#ff6a3f", "#ee4a38", "#c93345"]
    flowers, taken = [], set()
    for cx, cy, cz, r in ((2, 2, 14.5, 3.6), (6.5, 2, 16, 4.0), (-2.2, 2, 13.6, 2.9), (-5, 1.5, 12.2, 2.0), (10, 2, 14.5, 3.6), (4.2, 0.6, 18.2, 3.2), (8.6, 1, 11.8, 2.6), (0.2, 0.8, 16.6, 2.4)):
        for spot, size, color, kind in leaves((cx, cy, cz), (r, r * 0.8, r * 0.72), 0.36, reds, pick, taken):
            flowers.append((spot, size, shade("#5da23a", pick.uniform(0.8, 1.1)) if pick.random() < 0.05 else color, kind))
    for _ in range(60):  # fallen petals
        flowers.append(((pick.uniform(-3, 12), pick.uniform(-1, 4), 0.12), 0.2, pick.choice(reds[:4])))
    bricks(flowers)
