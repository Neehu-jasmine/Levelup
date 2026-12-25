"""Pictures drawn straight on, without cubes: the logo, the sky, the moon and the sea."""

import math
import random

from PIL import Image, ImageDraw

from voxel import mix, rgb

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

LETTERS = {
    "L": "11000 11000 11000 11000 11000 11111 11111",
    "E": "11111 11111 11000 11110 11000 11111 11111",
    "V": "11011 11011 11011 11011 11011 01110 00100",
    "U": "11011 11011 11011 11011 11011 11111 01110",
    "P": "11110 11111 11011 11111 11110 11000 11000",
}


def logo() -> Image.Image:
    """The word climbs: every letter of UP stands one step higher."""
    cell, deep = 4, 6
    picture = Image.new("RGBA", (7 * 6 * cell + 16, 7 * cell + 40))
    draw = ImageDraw.Draw(picture)
    cells = []
    for n, letter in enumerate("LEVELUP"):
        lift = max(0, n - 4) * 8
        for row, line in enumerate(LETTERS[letter].split()):
            for col, on in enumerate(line):
                if on == "1":
                    cells.append((6 + (n * 6 + col) * cell, 22 - lift + row * cell, row, n))
    for x, y, *_ in cells:
        draw.rectangle((x - 3, y - 3, x + cell + 2, y + cell + deep + 2), fill="#140f33")
    for step in range(deep, 0, -1):
        for x, y, *_ in cells:
            draw.rectangle((x, y + step, x + cell - 1, y + step + cell - 1), fill="#a52c4e" if step > 3 else "#d9465a")
    for x, y, row, n in cells:
        color = mix(rgb("#fff3b8"), rgb("#ff9a3d"), row / 6)
        draw.rectangle((x, y, x + cell - 1, y + cell - 1), fill=tuple(map(round, color)))
    taken = {(x, y) for x, y, *_ in cells}
    for x, y, *_ in cells:
        if (x, y - cell) not in taken:
            draw.line((x, y, x + cell - 1, y), fill="#fffdf0")
    return picture.crop(picture.getbbox())


def stars() -> Image.Image:
    pick = random.Random(2)
    picture = Image.new("RGBA", (240, 200))
    for _ in range(46):
        x, y = pick.randrange(240), pick.randrange(200)
        picture.putpixel((x, y), (255, 244, 214, pick.choice((90, 140, 220))))
    for _ in range(4):
        x, y = pick.randrange(4, 236), pick.randrange(4, 196)
        for a, b, light in ((0, 0, 255), (1, 0, 170), (-1, 0, 170), (0, 1, 170), (0, -1, 170), (2, 0, 70), (-2, 0, 70), (0, 2, 70), (0, -2, 70)):
            picture.putpixel((x + a, y + b), (255, 244, 214, light))
    return picture


def edge(color: str) -> Image.Image:
    """The crumbling border between two sections."""
    pick = random.Random(6)
    picture = Image.new("RGBA", (96, 6))
    for row, chance in enumerate((0.12, 0.3, 0.5, 0.72, 0.9, 1)):
        for x in range(0, 96):
            if pick.random() < chance:
                picture.putpixel((x, row), (*rgb(color), 255))
    return picture


def sky(colors: list[str], height: int = 400) -> Image.Image:
    """Bands of colour that melt into each other through a checkered dither."""
    picture = Image.new("RGB", (4, height))
    for y in range(height):
        place = y / height * (len(colors) - 1)
        band = int(place)
        # Hold each colour for a while, then blend quickly.
        blend = min(1, max(0, (place - band - 0.3) / 0.7))
        for x in range(4):
            picture.putpixel((x, y), rgb(colors[band + (blend > (BAYER[y % 4][x] + 0.5) / 16)]))
    return picture


def moon(radius: int = 128, halo: int = 90) -> Image.Image:
    """A pale moon whose glow fades out in dithered rings."""
    size = (radius + halo) * 2
    picture = Image.new("RGBA", (size, size))
    for y in range(size):
        for x in range(size):
            dx, dy = x - size / 2 + 0.5, y - size / 2 + 0.5
            far = math.hypot(dx, dy)
            grain = (BAYER[y % 4][x % 4] + 0.5) / 16
            if far <= radius:
                light = 0.5 - (dx - dy) / radius * 0.3 + (far / radius) ** 3 * 0.3
                tone = ["#fbf8d2", "#f4f0b4", "#e9e59a"][min(2, int(max(0, light) * 2 + grain))]
                picture.putpixel((x, y), (*rgb(tone), 255))
            elif far < radius + halo:
                fade = (1 - (far - radius) / halo) ** 1.8 * 6
                step = int(fade + grain)
                if step:
                    picture.putpixel((x, y), (*rgb("#eef0b0"), step * 24))
    return picture


def sea(width: int = 480, height: int = 130, seed: int = 6) -> Image.Image:
    """Still water: bands of blue with short streaks of light, closer together far away."""
    pick = random.Random(seed)
    colors = ["#8fc4b4", "#5b9fb0", "#3b7da3", "#275d8f", "#1c4479", "#163566"]
    picture = Image.new("RGB", (width, height))
    for y in range(height):
        place = (y / height) ** 0.8 * (len(colors) - 1)
        band = int(place)
        for x in range(width):
            next_ = place - band > (BAYER[y % 4][x % 4] + 0.5) / 16
            picture.putpixel((x, y), rgb(colors[min(len(colors) - 1, band + next_)]))
    for _ in range(330):
        y = int(pick.random() ** 1.5 * (height - 1))
        long = int(4 + y / height * 26 * pick.random())
        start = pick.randrange(width)
        near = min(len(colors) - 1, int((y / height) ** 0.8 * (len(colors) - 1)))
        tone = rgb(colors[max(0, near - 1)] if pick.random() < 0.7 else colors[min(len(colors) - 1, near + 1)])
        for x in range(start, start + long):
            picture.putpixel((x % width, y), tone)
    return picture


def glitter(width: int = 260, height: int = 130, seed: int = 2) -> Image.Image:
    """The moon's path on the water."""
    pick = random.Random(seed)
    picture = Image.new("RGBA", (width, height))
    for y in range(height):
        spread = width * (0.42 - 0.18 * y / height)
        for _ in range(int(9 - 5 * y / height)):
            at = width / 2 + pick.gauss(0, 0.42) * spread
            long = pick.randrange(4, 10 + y // 7)
            for x in range(int(at - long / 2), int(at + long / 2)):
                if 0 <= x < width:
                    picture.putpixel((x, y), (*rgb(pick.choice(["#fdf9cf", "#f4eda6"])), 150 if y > 60 else 200))
    return picture


def waterfall(width: int = 12, height: int = 64, seed: int = 3) -> Image.Image:
    """A strip of falling water that repeats from top to bottom."""
    pick = random.Random(seed)
    picture = Image.new("RGB", (width, height), rgb("#5fc6ee"))
    for x in range(width):
        for _ in range(4):
            start, long = pick.randrange(height), pick.randrange(6, 24)
            tone = rgb(pick.choice(["#d9fbff", "#a5eefc", "#3f9fd8", "#86dcf6"]))
            for y in range(start, start + long):
                picture.putpixel((x, y % height), tone)
    for x in (0, width - 1):
        for y in range(height):
            picture.putpixel((x, y), rgb("#3a8fcc"))
    return picture


def birds() -> Image.Image:
    picture = Image.new("RGBA", (76, 34))
    for x, y in ((6, 20), (22, 8), (36, 16), (52, 4), (62, 14), (44, 28)):
        for dx, dy in ((-3, 0), (-2, -1), (-1, 0), (0, 1), (1, 0), (2, -1), (3, 0)):
            picture.putpixel((x + dx, y + dy), (*rgb("#142a5c"), 255))
    return picture
