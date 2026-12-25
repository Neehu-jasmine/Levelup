"""Pictures drawn straight on, without cubes: the logo, the skyline and the stars."""

import random

from PIL import Image, ImageDraw

from voxel import mix, rgb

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


def skyline(seed: int, height: int, color: str, windows: str, density: float) -> Image.Image:
    """A strip that repeats sideways without a seam."""
    pick = random.Random(seed)
    width = 480
    picture = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(picture)
    x = 0
    while x < width:
        w = min(pick.randrange(12, 34), width - x)
        top = pick.randrange(6, height * 2 // 3)
        draw.rectangle((x, top, x + w - 1, height), fill=color)
        roof = pick.randrange(4)
        if roof == 0:  # water tank
            draw.rectangle((x + 3, top - 5, x + 9, top - 1), fill=color)
        elif roof == 1:  # aerial
            draw.line((x + w // 2, top - 6, x + w // 2, top), fill=color)
        elif roof == 2 and w > 16:  # stepped tower
            for k in range(4):
                draw.rectangle((x + 2 + k * 2, top - 1 - k, x + w - 3 - k * 2, top - k), fill=color)
        for a in range(x + 3, x + w - 3, 4):
            for b in range(top + 4, height, 5):
                if pick.random() < density:
                    draw.rectangle((a, b, a + 1, b + 1), fill=windows)
        x += w
    return picture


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
    grid = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    picture = Image.new("RGB", (4, height))
    for y in range(height):
        place = y / height * (len(colors) - 1)
        band = int(place)
        # Hold each colour for a while, then blend quickly.
        blend = min(1, max(0, (place - band - 0.3) / 0.7))
        for x in range(4):
            picture.putpixel((x, y), rgb(colors[band + (blend > (grid[y % 4][x] + 0.5) / 16)]))
    return picture
