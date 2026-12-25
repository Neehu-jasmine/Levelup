"""The scenes on the landing page: the ledge with the boy, a gulmohar tree, and clouds."""

import math

from boy import boy, dog
from studio import bricks, group, scatter, slab, tube
from voxel import mix, rgb

GRASS = ["#b8dc3c", "#94c832", "#6fae2c", "#4c8f2f", "#2f7038"]
STONE = ["#5d6fa3", "#48588c", "#3a4878", "#8a6a5f", "#a97855", "#2e3a68"]

LEAN = 0.5  # how far the ground turns its right side towards us


def shade(color, amount):
    return tuple(c * amount for c in (rgb(color) if isinstance(color, str) else color))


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
    bricks(stones, round_=0.07, lean=LEAN)
    bricks(turf, lean=LEAN)


def marigold(x, y, z, pick, color):
    stem = pick.uniform(0.8, 1.5)
    tube([(x, y, z), (x + 0.1, y, z + stem)], [0.09, 0.08], "#3f8a3a")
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
    slab((-37.5, 9, -10), (90, 1, 18), "#1b2350")  # no sky between the stones
    boy((-0.2, 1.6, -0.15), -38)
    dog((5.6, 2.6, -0.1), -28, 0.98)
    pick = scatter(4)
    for x, y, z in ((-4.6, 0.3, -0.4), (-6.2, 1.2, -0.4), (-9.5, 0.6, -0.4), (-5.2, -2.2, -1.9), (-1.4, -2.3, -1.9), (-14, 0.5, -0.4), (-18.5, -2, -1.9), (-11, -4.4, -3.4), (-23, 0.6, -0.4), (6.4, 0.6, -0.4), (-29, -2, -1.9), (-34, 0.7, -0.4), (-8, 3.5, -0.4), (-16, 3.8, -0.4)):
        marigold(x, y, z, pick, pick.choice(["#ffb21f", "#ff7a1f", "#ffd84a"]))
    # A dumbbell and a glass of tea on the grass.
    kit = group((-5.4, 0.6, 0.75), 20)
    tube([(-0.8, 0, 0), (0.8, 0, 0)], [0.13, 0.13], "#d5dcf2", kit)
    for side in (-1, 1):
        tube([(side * 0.7, 0, 0), (side * 1.05, 0, 0)], [0.55, 0.55], "#2b3568", kit)
        tube([(side * 1.05, 0, 0), (side * 1.3, 0, 0)], [0.4, 0.4], "#ff5148", kit)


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
    bricks(trunk, round_=0.05)
    reds = ["#ffb072", "#ff8a4f", "#ff6a3f", "#ee4a38", "#c93345"]
    flowers = []
    for cx, cy, cz, r in ((2, 2, 14.5, 3.6), (6.5, 2, 16, 4.0), (-2.2, 2, 13.6, 2.9), (-5, 1.5, 12.2, 2.0), (10, 2, 14.5, 3.6), (4.2, 0.6, 18.2, 3.2), (8.6, 1, 11.8, 2.6), (0.2, 0.8, 16.6, 2.4)):
        for _ in range(int(r * r * 34)):
            a, up = pick.uniform(0, 6.28), pick.uniform(-0.75, 1)
            flat = math.sqrt(1 - up * up)
            far = r * pick.uniform(0.82, 1.03)
            spot = tuple(round(v / 0.62) * 0.62 for v in (cx + math.cos(a) * flat * far, cy + math.sin(a) * flat * far * 0.8, cz + up * far * 0.72))
            tone = min(4, max(0, round(1.6 - up * 1.6 + pick.uniform(-0.8, 0.8))))
            color = "#5da23a" if pick.random() < 0.07 else reds[tone]
            flowers.append((spot, 0.66 * pick.uniform(0.85, 1.12), shade(color, pick.uniform(0.94, 1.06))))
    for _ in range(26):  # fallen petals
        flowers.append(((pick.uniform(-3, 12), pick.uniform(-1, 4), 0.12), 0.26, pick.choice(reds[:4])))
    bricks(flowers)
