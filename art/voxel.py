"""Scenes made of coloured cubes, kept in a dictionary. `studio.py` lights and draws them.

Seen corner on, x runs to the lower right, y to the lower left and z up.
"""

import math
import random

from studio import mix, rgb


class Scene:
    def __init__(self, seed: int = 1):
        self.cubes: dict[tuple[int, int, int], tuple] = {}
        self.random = random.Random(seed)
        self.falls: list[tuple[int, int, int]] = []  # where water leaves the land

    def put(self, x, y, z, color, kind="paint", grain=0.06):
        light = 1 + self.random.uniform(-grain, grain)
        self.cubes[(int(x), int(y), int(z))] = (tuple(c * light for c in rgb(color)), kind)

    def box(self, x, y, z, w, d, h, color, kind="paint", grain=0.05):
        for i in range(int(w)):
            for j in range(int(d)):
                for k in range(int(h)):
                    self.put(x + i, y + j, z + k, color, kind, grain)

    def disc(self, cx, cy, z, radius, h, color, kind="paint", hollow=0.0, grain=0.05):
        reach = math.ceil(radius)
        for i in range(-reach, reach + 1):
            for j in range(-reach, reach + 1):
                if hollow <= math.hypot(i, j) <= radius:
                    for k in range(h):
                        self.put(cx + i, cy + j, z + k, color, kind, grain)

    def blob(self, cx, cy, cz, rx, ry, rz, colors, rough=0.25, kind="paint"):
        """A lumpy ball, first colours at the top."""
        for i in range(-math.ceil(rx), math.ceil(rx) + 1):
            for j in range(-math.ceil(ry), math.ceil(ry) + 1):
                for k in range(-math.ceil(rz), math.ceil(rz) + 1):
                    far = (i / rx) ** 2 + (j / ry) ** 2 + (k / rz) ** 2
                    if far <= 1 - self.random.random() * rough:
                        height = (1 - (k / rz + 1) / 2) * (len(colors) - 1)
                        pick = min(len(colors) - 1, max(0, round(height + self.random.uniform(-0.7, 0.7))))
                        self.put(cx + i, cy + j, cz + k, colors[pick], kind)

    def line(self, a, b, size, color, kind="paint"):
        """A square beam between two points."""
        steps = max(1, round(max(abs(q - p) for p, q in zip(a, b))))
        for n in range(steps + 1):
            x, y, z = mix(a, b, n / steps)
            self.box(round(x - size / 2), round(y - size / 2), round(z), size, size, max(1, size - 1), color, kind)

    def add(self, other: "Scene", dx=0, dy=0, dz=0):
        for (x, y, z), cube in other.cubes.items():
            self.cubes[(x + dx, y + dy, z + dz)] = cube


def island(s: Scene, radius, spikes, depth, grass, soil, rock, *, vines=0.4, long=14, hill=None, squash=1.0, seam=0.72):
    """Floating land. Its top is at `hill(x, y)`, and rock hangs below it in `spikes` broken columns."""
    pick = s.random
    hill = hill or (lambda i, j: 0)
    waves = [(pick.uniform(0, 6.28), pick.uniform(0.02, 0.07), n) for n in (2, 3, 5, 8)]
    hanging = [(0, 0, radius * 0.7, depth)]
    for n in range(spikes):
        turn, far = n / spikes * 6.28 + pick.uniform(-0.3, 0.3), radius * pick.uniform(0.3, 0.75)
        hanging.append((math.cos(turn) * far, math.sin(turn) * far, radius * pick.uniform(0.24, 0.42), depth * pick.uniform(0.5, 1.0) * (1.3 - far / radius)))
    loose, tones = {}, {}
    tops = {}

    def inside(i, j):
        turn = math.atan2(j, i)
        edge = radius * (1 + sum(size * math.sin(n * turn + start) for start, size, n in waves))
        return math.hypot(i, j * squash) / edge

    for i in range(-radius - 8, radius + 9):
        for j in range(-radius - 8, radius + 9):
            far = inside(i, j)
            if far > 1:
                continue
            a, b = i // 4, j // 4
            slip = loose.setdefault((a, b), pick.uniform(-0.12, 0.2))
            rest = math.sqrt(max(0, 1 - far**2)) * depth * 0.3 + 6
            deep = max([rest] + [size * (1 - math.hypot(a * 4 - x, b * 4 - y) / wide) for x, y, wide, size in hanging])
            deep = int(deep * (1 + slip) / 3) * 3 + 3
            top = tops[i, j] = int(hill(i, j))
            for k in range(top + deep):
                z = top - k
                if k == 0:
                    clump = tones.setdefault(("g", i // 3, j // 3), pick.uniform(0, 1))
                    color = grass[min(len(grass) - 1, int(clump * len(grass) * 0.75 + pick.random() * 0.9))]
                elif k < 3:
                    color = grass[-1] if k == 1 or pick.random() < 0.3 else soil
                else:
                    layer = (z + (a * 7 + b * 5) % 4) // 5
                    tone = tones.setdefault((a, b, layer), pick.random())
                    color = mix(rgb(rock[int(tone * 97) % len(rock)]), rgb(rock[0]), 0.3)
                    if (z + (a * 7 + b * 5) % 4) % 5 == 0 or i % 4 == 0 or j % 4 == 0:
                        color = tuple(c * seam for c in color)
                    else:
                        color = tuple(c * (0.85 + tone * 0.35) for c in color)
                s.put(i, j, z, color, grain=0.04)
    for (i, j), top in tops.items():  # turf folds over the edge and vines hang from it
        for x, y in ((i + 1, j), (i, j + 1)):
            if (x, y) in tops:
                continue
            drop = pick.randrange(2, 5) + (pick.randrange(4, long) if pick.random() < vines else 0)
            for k in range(drop):
                s.put(x, y, top - k, grass[min(len(grass) - 1, k // 3 + pick.randrange(2))], "leaf" if k > 3 else "paint")
    return tops


def smooth_hills(seed, high, wide=22):
    """Low hills in whole steps."""
    pick = random.Random(seed)
    waves = [(pick.uniform(0, 6.28), pick.uniform(-1, 1) / wide, pick.uniform(-1, 1) / wide) for _ in range(4)]
    return lambda x, y: round(high * (0.5 + 0.25 * sum(math.sin(start + (x * a + y * b) * 6.28) for start, a, b in waves[:2])))
