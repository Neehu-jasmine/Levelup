"""A tiny voxel renderer. Scenes are dictionaries of coloured cubes, drawn as pixel art.

x runs to the lower right, y to the lower left and z up. Light comes from the left.
"""

import math
import random

import numpy as np
from PIL import Image, ImageFilter

RISE = 3  # screen pixels between one cube and the cube on top of it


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

    def _lit(self, x, y, z) -> bool:
        return not any((x, y + k, z + k) in self.cubes for k in range(1, 16))

    def draw(self, tint="#2a2f7a", glow="#ffb84d", margin=6) -> Image.Image:
        """Shadows lean towards `tint`; glowing cubes spill `glow` on what is around them."""
        cubes = self.cubes
        left = min((x - y) * 2 for x, y, _ in cubes) - margin
        right = max((x - y) * 2 for x, y, _ in cubes) + 4 + margin
        top = min(x + y - z * RISE for x, y, z in cubes) - margin
        bottom = max(x + y - z * RISE for x, y, z in cubes) + 6 + margin
        picture = np.zeros((bottom - top, right - left, 4), np.uint8)
        lights = np.zeros(picture.shape[:2], np.float32)
        shadow = rgb(tint)

        def shown(color):
            return (*(max(0, min(255, round(c))) for c in color), 255)

        for x, y, z in sorted(cubes, key=lambda p: (p[0] + p[1] + p[2], p[2])):
            up, front_left, front_right = (
                (x, y, z + 1) in cubes, (x, y + 1, z) in cubes, (x + 1, y, z) in cubes
            )
            if up and front_left and front_right:
                continue
            color, glows = cubes[(x, y, z)]
            u, v = (x - y) * 2 - left, x + y - z * RISE - top
            if glows:
                faces = [mix(color, (255, 255, 255), 0.25), color, mix(color, (0, 0, 0), 0.08)]
                lights[v : v + 6, u : u + 4] = 1
            else:
                crowded = sum(
                    p in cubes for p in ((x - 1, y, z + 1), (x, y - 1, z + 1), (x + 1, y, z + 1), (x, y + 1, z + 1))
                )
                sun = 1.0 if self._lit(x, y, z + 1) else 0.62
                roof = mix(shadow, tuple(c * 1.12 for c in color), max(0.35, sun - crowded * 0.09))
                side = 0.80 if self._lit(x, y + 1, z) else 0.55
                faces = [roof, mix(shadow, color, side), mix(tuple(c * 0.6 for c in shadow), color, 0.42)]
                lights[v : v + 6, u : u + 4] = 0
            t, l, r = map(shown, faces)
            picture[v, u + 1 : u + 3] = t
            picture[v + 1, u : u + 4] = t
            picture[v + 2 : v + 2 + RISE, u : u + 2] = l
            picture[v + 2 : v + 2 + RISE, u + 2 : u + 4] = r
            picture[v + 2 + RISE, u + 1] = l
            picture[v + 2 + RISE, u + 2] = r
        return self._bloom(picture, lights, rgb(glow))

    @staticmethod
    def _bloom(picture, lights, color):
        if not lights.any():
            return Image.fromarray(picture)
        soft = Image.fromarray((lights * 255).astype(np.uint8))
        spread = np.asarray(soft.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
        # Stepped, so the light keeps hard pixel edges.
        steps = np.floor(np.clip(spread * 2.4, 0, 1) * 5) / 5 * 0.55 * (1 - lights)
        body = picture[..., :3].astype(np.float32)
        lit = body + (np.array(color, np.float32) - body * 0.35) * steps[..., None]
        picture[..., :3] = np.clip(lit, 0, 255).astype(np.uint8)
        return Image.fromarray(picture)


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
            spike = drops.setdefault((i // 4, j // 4), pick.uniform(0.55, 1.15))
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
