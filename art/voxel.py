"""Scenes made of coloured cubes, kept in a dictionary. `studio.py` lights and draws them.

Seen corner on, x runs to the lower right, y to the lower left and z up.
"""

import math
import random


def rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


class Scene:
    def __init__(self, seed: int = 1):
        self.cubes: dict[tuple[int, int, int], tuple] = {}
        self.random = random.Random(seed)

    def put(self, x, y, z, color, glow=False, grain=0.06):
        if isinstance(color, str):
            color = rgb(color)
        shade = 1 + self.random.uniform(-grain, grain)
        self.cubes[(int(x), int(y), int(z))] = (tuple(c * shade for c in color), glow)

    def box(self, x, y, z, w, d, h, color, glow=False, grain=0.06):
        for i in range(int(w)):
            for j in range(int(d)):
                for k in range(int(h)):
                    self.put(x + i, y + j, z + k, color, glow, grain)

    def disc(self, cx, cy, z, radius, h, color, glow=False, hollow=0.0, grain=0.06):
        reach = math.ceil(radius)
        for i in range(-reach, reach + 1):
            for j in range(-reach, reach + 1):
                if hollow <= math.hypot(i, j) <= radius:
                    for k in range(h):
                        self.put(cx + i, cy + j, z + k, color, glow, grain)

    def blob(self, cx, cy, cz, rx, ry, rz, colors, rough=0.25):
        """A lumpy ball, lighter colours first at the top."""
        for i in range(-math.ceil(rx), math.ceil(rx) + 1):
            for j in range(-math.ceil(ry), math.ceil(ry) + 1):
                for k in range(-math.ceil(rz), math.ceil(rz) + 1):
                    far = (i / rx) ** 2 + (j / ry) ** 2 + (k / rz) ** 2
                    if far <= 1 - self.random.random() * rough:
                        height = (1 - (k / rz + 1) / 2) * (len(colors) - 1)
                        pick = min(len(colors) - 1, max(0, round(height + self.random.uniform(-0.6, 0.6))))
                        self.put(cx + i, cy + j, cz + k, colors[pick])

    def add(self, other: "Scene", dx=0, dy=0, dz=0):
        for (x, y, z), cube in other.cubes.items():
            self.cubes[(x + dx, y + dy, z + dz)] = cube


def island(scene: Scene, radius, depth, grass, soil, rock, vines=0.5, squash=1.0):
    """Floating land with its surface at z = 0."""
    pick = scene.random
    waves = [(pick.uniform(0, 6.28), pick.uniform(0.03, 0.09), n) for n in (2, 3, 5, 7)]
    drops: dict[tuple[int, int], float] = {}
    blocks: dict[tuple, float] = {}
    for i in range(-radius - 4, radius + 5):
        for j in range(-radius - 4, radius + 5):
            angle = math.atan2(j, i)
            edge = radius * (1 + sum(size * math.sin(n * angle + turn) for turn, size, n in waves))
            far = math.hypot(i, j * squash) / edge
            if far > 1:
                continue
            spike = drops.setdefault((i // 4, j // 4), pick.uniform(0.45, 1.25))
            deep = 3 + int((1 - far) ** 0.75 * depth * spike)
            for k in range(deep):
                if k == 0:
                    color, grain = grass[pick.randrange(len(grass))], 0.05
                elif k < 3:
                    color, grain = (grass[-1] if pick.random() < 0.25 else soil), 0.08
                else:
                    # Shade in chunks of cubes so the rock reads as stacked blocks.
                    chunk = blocks.setdefault(((i + k) // 3, j // 3, k // 4), pick.uniform(0, 1))
                    color, grain = mix(rgb(rock[0]), rgb(rock[1]), chunk), 0.05
                scene.put(i, j, -k, color, grain=grain)
            if far > 0.9 and pick.random() < vines:
                for k in range(pick.randrange(2, 11)):
                    scene.put(i, j, -k, grass[k % len(grass)])
