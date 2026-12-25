"""Draws every picture on the site.

    cd art && uv run --with pillow --with numpy python build.py
"""

from pathlib import Path

import flat
import worlds

OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "art"


def save(name, picture):
    picture.quantize(200, dither=0).save(OUT / f"{name}.png")
    print(name, picture.size)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    save("naruto", worlds.village().draw("#4a2560", "#ffb04a"))
    save("avengers", worlds.city().draw("#1b2c5c", "#ffb62e"))
    save("harry_potter", worlds.castle().draw("#2f2a66", "#ffcf6b"))
    save("rooftop", worlds.rooftop().draw("#3a2a74", "#ffb35c"))
    save("goro", worlds.goro().draw("#4a2560"))
    save("vanta", worlds.vanta().draw("#1b2c5c", "#ffb62e"))
    save("quill", worlds.quill().draw("#4a2a66"))
    save("logo", flat.logo())
    save("skyline-far", flat.skyline(3, 70, "#2b3f8f", "#6f7fd0", 0.22))
    save("skyline-near", flat.skyline(8, 58, "#1c2459", "#ffc06a", 0.3))
    save("sky", flat.sky(["#1b2160", "#232c78", "#2d3b8e", "#3f52a5", "#6072b4", "#8e87bb", "#c79db4", "#f3b69b", "#ffcb8f"]))
    save("sky-naruto", flat.sky(["#4a2350", "#6d2f55", "#963f54", "#bd5349", "#dd6f42", "#ef9148"]))
    save("sky-avengers", flat.sky(["#0b1626", "#102137", "#172d47", "#1f3c58", "#2b506c", "#3b6883"]))
    save("sky-harry_potter", flat.sky(["#1a1942", "#242455", "#303267", "#404878", "#546387", "#6f7f97"]))
    save("stars", flat.stars())
    save("edge", flat.edge("#fff3d6"))
    for number, (seed, length) in enumerate(((4, 46), (8, 30), (13, 62)), 1):
        save(f"cloud-{number}", worlds.cloud(seed, length).draw("#7d7fd0", "#ffffff"))
