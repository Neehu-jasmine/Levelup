"""Draws every picture on the site.

    cd art && uv run --python 3.13 --with bpy==5.3.1 --with pillow --with numpy python build.py [name ...]
"""

import json
import sys
from pathlib import Path

import flat
import landing
import mentors
import studio
import worlds

OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "art"


def save(name, picture, colors=0):
    if colors:
        picture = picture.quantize(colors, dither=0)
    picture.save(OUT / f"{name}.png")
    print(name, picture.size, flush=True)


def voxels(scene, wide, colors=100, lift=13, outline="#14123a"):
    """One cube scene on its own, cropped to its edges, `wide` pixels across."""
    studio.clear()
    studio.cubes(scene)
    studio.moonlight()
    low, high = min(z for _, _, z in scene.cubes), max(z for _, _, z in scene.cubes)
    across = max(abs(x - y) for x, y, _ in scene.cubes) * 1.42 + 6
    tall = round(wide * (high - low + across * 0.3) / across)
    shot = studio.shoot(wide, tall, (0, 0, (low + high) / 2), across, lift)
    return trim(studio.pixels(shot, colors, outline))


def trim(picture):
    return picture.crop(picture.getbbox())


def scene(draw, width, height, middle, wide, colors=120):
    studio.clear()
    draw()
    studio.moonlight()
    return trim(studio.pixels(studio.shoot(width, height, middle, wide), colors))


PICTURES = {
    "ledge": lambda: scene(landing.ledge, 640, 224, (-14.6, 0, 0.2), 640 / 12, 160),
    "tree": lambda: scene(landing.gulmohar, 230, 300, (4.2, 0, 7.5), 230 / 11, 110),
    "naruto": lambda: voxels(worlds.village(), 220),
    "avengers": lambda: voxels(worlds.city(), 220),
    "harry_potter": lambda: voxels(worlds.castle(), 220),
    "naruto-far": lambda: voxels(worlds.village(), 136),
    "avengers-far": lambda: voxels(worlds.city(), 150),
    "harry_potter-far": lambda: voxels(worlds.castle(), 140),
    "goro": lambda: scene(mentors.goro, 150, 170, (0, 0, 2.6), 8.6),
    "vanta": lambda: scene(mentors.vanta, 150, 150, (0, 0, 0.4), 7.6),
    "quill": lambda: scene(mentors.quill, 150, 180, (0, 0, 2.9), 8.4),
    "cloud-1": lambda: voxels(worlds.cloud(4, 46), 180, 40, 8, None),
    "cloud-2": lambda: voxels(worlds.cloud(8, 30), 120, 40, 8, None),
    "cloud-3": lambda: voxels(worlds.cloud(13, 62), 230, 40, 8, None),
    "logo": flat.logo,
    "moon": flat.moon,
    "sea": flat.sea,
    "glitter": flat.glitter,
    "fall": flat.waterfall,
    "birds": flat.birds,
    "stars": flat.stars,
    "edge": lambda: flat.edge("#fff3d6"),
    "sky": lambda: flat.sky(["#12306e", "#163b7e", "#1b4a90", "#235f9f", "#3078ab", "#4a94b2", "#74afb4", "#a3c8b4", "#cfdcb4"]),
    "sky-naruto": lambda: flat.sky(["#4a2350", "#6d2f55", "#963f54", "#bd5349", "#dd6f42", "#ef9148"]),
    "sky-avengers": lambda: flat.sky(["#0b1626", "#102137", "#172d47", "#1f3c58", "#2b506c", "#3b6883"]),
    "sky-harry_potter": lambda: flat.sky(["#1a1942", "#242455", "#303267", "#404878", "#546387", "#6f7f97"]),
}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sizes_file = OUT.parent.parent / "components" / "art.json"
    sizes = json.loads(sizes_file.read_text()) if sizes_file.exists() else {}
    for name in sys.argv[1:] or PICTURES:
        picture = PICTURES[name]()
        save(name, picture, 200)
        sizes[name] = picture.size
    sizes_file.write_text(json.dumps(dict(sorted(sizes.items())), indent=2) + "\n")
