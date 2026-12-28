"""Draws every picture on the site.

    cd art && uv run --python 3.13 --with bpy==5.3.1 --with pillow --with numpy python build.py [name ...]
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageEnhance

import badges
import bosses
import grounds
import journey
import landing
import logo
import makers
import mentors
import sky
import studio
import worlds

FRONT = Path(__file__).resolve().parent.parent / "frontend"
OUT = FRONT / "public" / "art"
LIFT = 9


def world(scene, wide, *, air=None, samples=64, warm=4.6, tone="#6f9bea"):
    """One floating island, cropped to its edges, and where its waterfalls start as parts of the picture."""
    studio.clear()
    studio.cubes(scene)
    studio.daybreak(warm=warm, tone=tone)
    low, high = min(z for _, _, z in scene.cubes), max(z for _, _, z in scene.cubes)
    across = max(abs(x - y) for x, y, _ in scene.cubes) * 1.42 + 6
    tall = round(wide * (high - low + across * 0.2) / across)
    shot = studio.shoot(wide, tall, (0, 0, (low + high) / 2), across, LIFT, samples)
    box = shot.getbbox()
    falls = []
    for x, y, z in scene.falls:
        tilt = math.radians(LIFT)
        right = (x - y) / math.sqrt(2)
        up = (z - (low + high) / 2) * math.cos(tilt) - (x + y) / math.sqrt(2) * math.sin(tilt)
        u, v = wide / 2 + right / across * wide, tall / 2 - up / across * wide
        falls.append([round((u - box[0]) / (box[2] - box[0]) * 100, 1), round((v - box[1]) / (box[3] - box[1]) * 100, 1)])
    picture = shot.crop(box)
    return (sky.haze(picture, *air) if air else picture), {"falls": falls}


def scene(draw, width, height, middle, wide, **how):
    studio.clear()
    draw()
    studio.daybreak()
    shot = studio.shoot(width, height, middle, wide, **how)
    return shot.crop(shot.getbbox()), {}


def ground(made, tone="#6f9bea"):
    """A training ground from the front. The first and last blocks are cut off, so it can meet the edge of the screen."""
    studio.clear()
    studio.cubes(made, turn=False)
    studio.sun((0.35, 1.0, -0.6), "#ffe6c0", 1.9, 6)  # light on the faces towards us
    studio.daybreak(warm=3.4, tone=tone)
    shot = studio.shoot(2200, 1200, (0, -20, 24), 184, 12, 64)
    return shot.crop((0, shot.getbbox()[1], 2200, shot.getbbox()[3])), {}


def medal(universe, key):
    """Kept square, so every badge is the same size beside the others."""
    studio.clear()
    badges.badge(universe, key)
    studio.daybreak(warm=3.2, rim=2.0)
    return ImageEnhance.Color(studio.shoot(384, 384, (0, 0, 0.2), 25.5, 6, 40)).enhance(1.3), {}


AIR = "#a9cfe6"
NIGHT = [(0, "#0f2d6b"), (0.3, "#1f5da6"), (0.6, "#58a5d2"), (0.8, "#a9d6e2"), (1, "#f6e9c8")]
PICTURES = {
    "ledge": lambda: scene(landing.ledge, 2600, 900, (-14.6, 0, 0.3), 54, samples=80),
    "tree": lambda: scene(landing.gulmohar, 1000, 1200, (4.2, 0, 7.5), 22, samples=64),
    "naruto": lambda: world(worlds.village(), 1100),
    "avengers": lambda: world(worlds.headquarters(), 1100, tone="#8fb4f2"),
    "harry_potter": lambda: world(worlds.castle(), 1300),
    "islet-1": lambda: world(worlds.drifter(31, 24, "blossom"), 460, air=(AIR, 0.16, 0.2)),
    "islet-2": lambda: world(worlds.drifter(12, 20, "arch"), 380, air=(AIR, 0.3, 0.2)),
    "islet-3": lambda: world(worlds.drifter(47, 18, "trees"), 340, air=(AIR, 0.42, 0.2)),
    "islet-4": lambda: world(worlds.drifter(5, 13), 240, air=(AIR, 0.5, 0.2)),
    "cloud-1": lambda: world(worlds.cloud(4, 150, 26), 1200, samples=48),
    "cloud-2": lambda: world(worlds.cloud(8, 90, 20), 800, samples=48),
    "cloud-3": lambda: world(worlds.cloud(13, 60, 15), 560, samples=48),
    "blossom-isle": lambda: world(makers.blossom_isle(), 820, tone="#a88ff0"),
    "pup": lambda: scene(makers.pup, 260, 300, (0, 0, 2.5), 6.5),
    "flame": lambda: (makers.flame(), {}),
    "ground-naruto": lambda: ground(grounds.dojo_yard()),
    "ground-avengers": lambda: ground(grounds.command_deck(), "#8fb4f2"),
    "ground-harry_potter": lambda: ground(grounds.castle_court(), "#9a8fe0"),
    "day-0": journey.awakening,
    "day-1": journey.ignition,
    "day-2": journey.training_grounds,
    "day-3": journey.breakthrough,
    "corner": journey.corner,
    "goro": lambda: scene(mentors.goro, 860, 980, (0, 0, 2.6), 8.6),
    "vanta": lambda: scene(mentors.vanta, 860, 860, (0, 0, 0.4), 7.6),
    "quill": lambda: scene(mentors.quill, 860, 1030, (0, 0, 2.9), 8.4),
    "boss-naruto": lambda: scene(bosses.sofa_oni, 860, 800, (0, 0, 1.6), 11.5),
    "boss-avengers": lambda: scene(bosses.snooze_nine, 860, 860, (0, 0, 1.0), 11.5),
    "boss-harry_potter": lambda: scene(bosses.duvet_dragon, 860, 860, (0, 0, 1.7), 11.5),
    "boss-squad": lambda: scene(bosses.kal_se_kraken, 1100, 860, (0, 0, 2.2), 12.6),
    "logo": lambda: scene(logo.logo, 1500, 460, (20.6, 0, 4.7), 45, lift=12),
    "sun": lambda: (sky.daystar(), {}),
    "sea": lambda: (sky.sea(), {}),
    "mist": lambda: (sky.mist(), {}),
    "fall": lambda: (sky.waterfall(), {}),
    "spray": lambda: (sky.spray(), {}),
    "sky": lambda: (sky.heaven(NIGHT), {}),
    "sky-naruto": lambda: (sky.heaven([(0, "#3a1f52"), (0.35, "#8a3a5c"), (0.65, "#e06a4c"), (0.85, "#f9a45c"), (1, "#ffd08a")], seed=21, tint="#ffd9b0"), {}),
    "sky-avengers": lambda: (sky.heaven([(0, "#071a3a"), (0.4, "#0f3d72"), (0.75, "#2a7fb4"), (1, "#8fd6ee")], seed=22, tint="#bfe9ff"), {}),
    "sky-harry_potter": lambda: (sky.heaven([(0, "#15123f"), (0.4, "#332a72"), (0.75, "#7359a8"), (1, "#e0a5bd")], seed=23, tint="#e6ccff", stars=190), {}),
}
PICTURES |= {
    f"badge-{universe}-{key}": lambda u=universe, k=key: medal(u, k)
    for universe, keys in badges.PICTURES.items()
    for key in keys
}
HALVES = {"ledge", "tree", "naruto", "avengers", "harry_potter", "cloud-1", "logo", "ground-naruto", "ground-avengers", "ground-harry_potter"}  # also saved small, for phones


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    notes = FRONT / "components" / "art.json"
    known = json.loads(notes.read_text()) if notes.exists() else {}
    for name in sys.argv[1:] or PICTURES:
        picture, extra = PICTURES[name]()
        picture.save(OUT / f"{name}.webp", quality=84, method=6)
        if name in HALVES:
            half = picture.resize((picture.width // 2, picture.height // 2), Image.Resampling.LANCZOS)
            half.save(OUT / f"{name}-half.webp", quality=84, method=6)
        known[name] = {"size": picture.size, "half": name in HALVES, **extra}
        print(name, picture.size, (OUT / f"{name}.webp").stat().st_size // 1024, "KB", flush=True)
    notes.write_text(json.dumps(dict(sorted(known.items())), indent=1) + "\n")
