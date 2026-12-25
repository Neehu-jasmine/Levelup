"""The player, sitting with his training bag to look at the worlds, and the street dog who follows him."""

import math

from studio import Sculpt, group, scatter

CUBE = 0.12  # the side of one small cube
SKIN, SKIN_DARK = "#d08a5a", "#a9603f"
HAIR, HAIR_SHINE, HAIR_WARM = "#33203a", "#5a3440", "#9a5534"
SHIRT, SLEEVE = "#f4762e", "#ffdfa6"
TROUSERS, STRIPE = "#26336e", "#ffc23d"
BAG, BAG_DARK, BAG_TRIM = "#2f4fb0", "#213784", "#ffb52e"


def hair(s, parent, seed=5):
    """Messy locks that follow the head round from the crown and flick out at their tips."""
    pick = scatter(seed)
    s.ball((0, -0.1, 0.12), (1.58, 1.6, 1.56), HAIR, parent)

    def spot(around, down, far):
        a, d = math.radians(around), math.radians(down)
        return (math.sin(a) * math.sin(d) * far, math.cos(a) * math.sin(d) * far - 0.1, math.cos(d) * far + 0.12)

    rows = [(4, 5, 1.0), (24, 9, 1.0), (45, 13, 1.0), (66, 15, 1.0), (86, 15, 0.95), (106, 13, 0.8)]
    for down, count, long in rows:
        for n in range(count):
            around = (n + pick.random() * 0.8) / count * 360
            ahead = math.cos(math.radians(around))
            # Keep the face clear: it looks along y.
            if (down > 60 and ahead > 0.55) or (down > 80 and ahead > 0.1) or (down > 100 and ahead > -0.2):
                continue
            size = long * pick.uniform(0.8, 1.25)
            bend = pick.uniform(-16, 16)
            flick = pick.uniform(0.35, 0.75) * size
            points = [spot(around, down, 1.4), spot(around + bend * 0.5, down + 17 * size, 1.86), spot(around + bend, down + 36 * size, 1.82 + flick)]
            shine = pick.random()
            s.tube(points, [0.5, 0.42, 0.0], HAIR_WARM if shine < 0.16 else HAIR_SHINE if shine < 0.45 else HAIR, parent)
    # Two locks that never lie down.
    for around, lean in ((20, 0.5), (200, 0.35)):
        root = spot(around, 12, 1.4)
        s.tube([root, (root[0] + lean * 0.3, root[1], root[2] + 0.7), (root[0] + lean * 1.5, root[1] - 0.2, root[2] + 1.0)], [0.4, 0.28, 0.0], HAIR_SHINE, parent)


def boy(at=(0, 0, 0), turn=-38, scale=1.0):
    s, me = Sculpt(), group(at, turn, scale)
    # Legs: one knee up, the other folded on the ground.
    s.tube([(-0.7, 0.1, 0.75), (-2.1, 1.5, 1.0), (-2.5, 2.1, 0.85)], [0.85, 0.75, 0.62], TROUSERS, me)
    s.tube([(-2.5, 2.1, 0.8), (-1.2, 2.9, 0.6), (0.2, 2.9, 0.45)], [0.62, 0.52, 0.42], TROUSERS, me)
    s.tube([(0.75, 0.1, 0.8), (1.25, 1.5, 2.3), (1.45, 2.3, 3.1)], [0.88, 0.76, 0.62], TROUSERS, me)
    s.tube([(1.45, 2.3, 3.1), (1.6, 2.75, 1.8), (1.6, 2.6, 0.55)], [0.62, 0.54, 0.42], TROUSERS, me)
    s.tube([(1.55, 0.1, 0.95), (2.0, 1.45, 2.3), (2.06, 2.3, 3.05), (2.12, 2.75, 1.8), (2.02, 2.6, 0.6)], [0.13] * 5, STRIPE, me)
    s.slab((1.6, 3.0, 0.3), (0.85, 1.9, 0.55), "#f6f3ff", me, round_=0.22)
    s.slab((1.6, 3.0, 0.06), (0.92, 2.0, 0.16), "#ff5148", me, round_=0.05)
    s.slab((0.7, 2.95, 0.32), (1.5, 0.8, 0.55), "#f6f3ff", me, round_=0.22)
    # Body.
    s.tube([(0, 0, 0.5), (0, -0.05, 2.0), (0, 0.05, 3.4), (0, 0.1, 4.35)], [1.28, 1.12, 1.26, 0.9], SHIRT, me)
    s.tube([(-1.35, 0.1, 4.0), (0, 0.05, 4.35), (1.35, 0.1, 4.0)], [0.66, 0.72, 0.66], SHIRT, me)
    s.tube([(0, 0.1, 4.3), (0, 0.15, 5.2)], [0.55, 0.52], SKIN_DARK, me)
    # Right arm rests on the raised knee, left hand is on the grass behind.
    s.tube([(1.45, 0.1, 4.05), (2.15, 0.45, 3.5), (2.4, 0.8, 3.15)], [0.66, 0.62, 0.66], SHIRT, me)
    s.tube([(2.28, 0.62, 3.32), (2.46, 0.9, 3.05)], [0.7, 0.7], SLEEVE, me)
    s.tube([(2.35, 0.75, 3.2), (2.55, 1.35, 2.95), (2.1, 2.3, 3.6)], [0.44, 0.4, 0.33], SKIN, me)
    s.tube([(2.25, 2.0, 3.45), (2.08, 2.35, 3.65)], [0.42, 0.42], "#ff5148", me)
    s.tube([(2.1, 2.35, 3.65), (1.85, 2.9, 3.75), (1.75, 3.2, 3.45)], [0.42, 0.42, 0.3], SKIN, me)
    s.tube([(-1.45, 0.1, 4.05), (-2.2, -0.1, 3.4), (-2.45, -0.3, 2.9)], [0.66, 0.62, 0.66], SHIRT, me)
    s.tube([(-2.36, -0.2, 3.05), (-2.5, -0.35, 2.75)], [0.7, 0.7], SLEEVE, me)
    s.tube([(-2.42, -0.3, 2.9), (-2.75, -0.75, 1.7), (-2.6, -1.0, 0.35)], [0.44, 0.38, 0.32], SKIN, me)
    s.ball((-2.6, -1.0, 0.2), (0.5, 0.6, 0.25), SKIN, me)
    # Head, turned a little further towards the worlds and tipped up.
    head = group((0.05, 0.3, 6.3), -46, 1.08)
    head.rotation_euler.x = math.radians(8)
    head.parent = me
    s.ball((0, 0, 0), (1.45, 1.5, 1.5), SKIN, head)
    s.ball((0, 0.55, -0.62), (1.1, 1.08, 0.92), SKIN, head)
    s.ball((0, 1.62, -0.42), (0.18, 0.28, 0.2), SKIN, head)
    s.ball((1.42, -0.05, -0.35), (0.22, 0.42, 0.5), SKIN, head, turn=(0, 0, 15))
    s.ball((1.57, -0.07, -0.35), (0.12, 0.22, 0.28), SKIN_DARK, head, turn=(0, 0, 15))
    s.ball((0.9, 1.12, -0.12), (0.2, 0.26, 0.38), "#1c1430", head, turn=(0, 0, -35))
    s.slab((0.95, 1.12, 0.42), (0.5, 0.2, 0.14), HAIR, head, turn=(0, -12, -40), round_=0.04)
    hair(s, head)
    # Headphones round his neck, for the mentor's voice.
    ring = [(math.sin(a) * 1.05, math.cos(a) * 0.95 + 0.15, 4.85 + math.cos(a) * 0.12) for a in (n * math.pi / 8 for n in range(4, 13))]
    s.tube(ring, [0.17] * 9, "#f6f3ff", me)
    for side in (-1, 1):
        s.ball((side * 1.1, 0.35, 4.85), (0.28, 0.55, 0.55), "#ff5148", me)
        s.ball((side * 1.3, 0.35, 4.85), (0.12, 0.36, 0.36), "#7fe3ff", me, kind="glow")
    backpack(s, me)
    return s.carve(CUBE, turn=turn)


def backpack(s, me):
    bag = group((0, -1.75, 2.45))
    bag.parent = me
    s.slab((0, 0, 0), (2.75, 1.4, 3.3), BAG, bag, round_=0.5)
    s.slab((0, -0.15, 1.35), (2.45, 1.35, 0.95), BAG_DARK, bag, round_=0.42)
    s.slab((0, -0.72, 1.05), (2.5, 0.12, 0.14), BAG_TRIM, bag, round_=0.03)
    s.slab((0, -0.72, -0.75), (2.05, 0.55, 1.35), BAG_DARK, bag, round_=0.24)
    s.slab((0, -1.0, -0.22), (1.75, 0.1, 0.12), BAG_TRIM, bag, round_=0.02)
    for side in (-1, 1):
        s.slab((side * 1.12, -0.6, 0.1), (0.24, 0.3, 2.9), BAG_TRIM, bag, round_=0.08)
        s.tube([(side * 0.95, 0.5, 1.5), (side * 1.05, 1.5, 2.15), (side * 1.05, 2.85, 1.3), (side * 1.2, 2.9, 0.0), (side * 1.3, 1.0, -1.2)], [0.2] * 5, BAG_TRIM, bag)
    s.tube([(-0.35, 0.1, 1.7), (0, 0.1, 2.15), (0.35, 0.1, 1.7)], [0.11] * 3, BAG_TRIM, bag)
    # An arrow pointing up, our own mark.
    for x, z, w, h in ((0, 0.95, 0.24, 0.2), (0, 0.76, 0.66, 0.2), (0, 0.57, 1.08, 0.2), (0, 0.25, 0.36, 0.5)):
        s.slab((x, -0.74, z - 0.18), (w, 0.14, h), "#fff6dc", bag, round_=0, kind="glow")
    # A rolled mat underneath and a bottle at the side.
    s.tube([(-1.75, -0.1, -1.95), (1.75, -0.1, -1.95)], [0.52, 0.52], "#e2517e", bag)
    for x in (-0.9, 0.9):
        s.tube([(x - 0.1, -0.1, -1.95), (x + 0.1, -0.1, -1.95)], [0.58, 0.58], BAG_TRIM, bag)
    s.tube([(1.62, -0.1, -1.1), (1.62, -0.1, 0.1)], [0.32, 0.32], "#6fe0d0", bag)
    s.tube([(1.62, -0.1, 0.1), (1.62, -0.1, 0.36)], [0.2, 0.2], "#f6f3ff", bag)


def dog(at=(0, 0, 0), turn=-30, scale=1.0):
    """An ordinary Indian street dog with a red scarf."""
    s, me = Sculpt(), group(at, turn, scale)
    coat, light, dark = "#c9853f", "#ffe6bd", "#7a4526"
    s.tube([(0, -0.5, 0.8), (0, 0.1, 1.9), (0, 0.55, 2.7)], [0.95, 0.85, 0.62], coat, me)
    s.ball((0, 0.75, 2.0), (0.5, 0.5, 0.8), light, me)
    for side in (-1, 1):
        s.ball((side * 0.62, -0.35, 0.65), (0.52, 0.85, 0.66), coat, me)
        s.slab((side * 0.68, 0.35, 0.16), (0.42, 0.9, 0.32), light, me, round_=0.12)
        s.tube([(side * 0.36, 0.75, 1.8), (side * 0.38, 1.0, 0.9), (side * 0.38, 1.05, 0.2)], [0.3, 0.24, 0.24], coat, me)
        s.ball((side * 0.38, 1.2, 0.16), (0.27, 0.38, 0.18), light, me)
        s.tube([(side * 0.42, 0.55, 3.95), (side * 0.62, 0.5, 4.5), (side * 0.7, 0.58, 4.95)], [0.34, 0.25, 0.0], dark, me)
    s.tube([(-0.5, 0.5, 2.72), (0, 0.98, 2.62), (0.5, 0.5, 2.72), (0, 0.05, 2.8), (-0.5, 0.5, 2.72)], [0.2] * 5, "#ff5148", me)
    s.tube([(0.2, 0, 2.7), (0.4, -0.45, 2.3), (0.35, -0.6, 1.8)], [0.24, 0.3, 0.0], "#ff5148", me)
    s.ball((0, 0.62, 3.55), (0.74, 0.78, 0.7), coat, me)
    s.tube([(0, 1.1, 3.4), (0, 1.75, 3.3)], [0.4, 0.3], light, me)
    s.ball((0, 2.0, 3.4), (0.16, 0.14, 0.13), "#1c1430", me)
    # A curled tail.
    curl = [(0.1 + 0.1 * a, -1.15 - 0.62 * math.sin(a), 1.35 - 0.62 * math.cos(a)) for a in (n * 0.7 for n in range(8))]
    s.tube([(0, -0.9, 0.6), *curl], [0.26, 0.27, 0.28, 0.28, 0.27, 0.25, 0.22, 0.18, 0.1], coat, me)
    return s.carve(CUBE, turn=turn)
