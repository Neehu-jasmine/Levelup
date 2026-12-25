"""The name as a carved golden sign that grass has started to grow on."""

import math

from studio import bricks, mix, rgb, scatter, shade, sun

LETTERS = {
    "L": "11000 11000 11000 11000 11000 11111 11111",
    "E": "11111 11111 11000 11110 11000 11111 11111",
    "V": "11011 11011 11011 11011 11011 01110 00100",
    "U": "11011 11011 11011 11011 11011 11111 01110",
    "P": "11110 11111 11011 11111 11110 11000 11000",
}
LEAN = 0.42


def logo():
    sun((-0.15, 1.0, -0.35), "#fff4d8", 2.1, 10)
    pick, boxes = scatter(6), []
    cells = {}
    for n, letter in enumerate("LEVELUP"):
        lift = max(0, n - 4) * 1.5  # every letter of UP stands one step higher
        for row, line in enumerate(LETTERS[letter].split()):
            for col, on in enumerate(line):
                if on == "1":
                    cells[n * 6 + col, 6 - row + lift] = row
    for (x, z), row in cells.items():
        for a in (-0.25, 0.25):
            for c in (-0.25, 0.25):
                gold = mix(rgb("#ffd400"), rgb("#ff9a00"), (row + 0.5 - c) / 7)
                out = pick.choice((0, 0, 0, 0, 0.04))
                boxes.append(((x + a, -0.35 + out, z + c), (0.5, 0.7, 0.5), shade(gold, pick.uniform(0.97, 1.03))))
        boxes.append(((x, 0.6, z), (1, 1.2, 1), "#c23a4a"))
        for dx, dz in ((0, 0), (0.32, 0), (-0.32, 0), (0, 0.32), (0, -0.32), (0.32, 0.32), (-0.32, -0.32), (0.32, -0.32), (-0.32, 0.32)):
            boxes.append(((x + dx, 1.5, z + dz), (1, 0.6, 1), "#1c1a4d"))
    greens = ["#b8e05a", "#8fcb45", "#5fa63a", "#3d8540"]
    for (x, z), _ in cells.items():
        if (x, z + 1) in cells:
            continue
        for a in range(4):  # turf along the tops
            if pick.random() < 0.72:
                for b in range(4):
                    if pick.random() < 0.8:
                        tall = pick.choice((0.12, 0.2, 0.3))
                        boxes.append(((x - 0.375 + a * 0.25, -0.55 + b * 0.4, z + 0.5 + tall / 2), (0.25, 0.4, tall), pick.choice(greens[:3]), "leaf"))
                for k in range(pick.choice((0, 1, 1, 2, 2, 3, 6 if x > 27 else 3))):
                    boxes.append(((x - 0.375 + a * 0.25, -0.78, z + 0.42 - k * 0.2), (0.24, 0.12, 0.2), greens[min(3, k // 2 + pick.randrange(2))], "leaf"))
        if pick.random() < 0.16:
            color = pick.choice(["#ffffff", "#ff9ac0", "#ffd84a"])
            for a, c in ((0, 0.2), (0.12, 0.32), (-0.12, 0.32), (0, 0.44), (0, 0.32)):
                boxes.append(((x + a, -0.5, z + 0.5 + c), 0.13, "#ffb21f" if (a, c) == (0, 0.32) else color))
    bricks(boxes, texel=0.25, lean=LEAN, bevel=0.035)
