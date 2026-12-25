"""The three mentors, head and shoulders, in the same style as the player."""

import math

from studio import ball, group, scatter, slab, sun, tube


def on(around, up, far=1.5):
    """A point on a head of radius `far`, `around` degrees from the nose and `up` degrees from its middle."""
    a, u = math.radians(around), math.radians(up)
    return (math.sin(a) * math.cos(u) * far, math.cos(a) * math.cos(u) * far, math.sin(u) * far)


def eye(head, side, iris, size=0.34, up=2, narrow=1.0, wide=23):
    around = side * wide
    ball(on(around, up, 1.36), (size, 0.2, size * 1.15 * narrow), "#fffaf0", head, turn=(0, 0, -around))
    ball(on(around - side * 2, up - 1, 1.5), (size * 0.62, 0.12, size * 0.8 * narrow), iris, head, turn=(0, 0, -around))
    ball(on(around - side * 2, up - 1, 1.56), (size * 0.34, 0.1, size * 0.5 * narrow), "#1c1430", head, turn=(0, 0, -around))
    ball(on(around + 4, up + 5, 1.66), (0.08, 0.05, 0.08), "#ffffff", head, glow=1)


def light():
    sun((0.25, 1.0, -0.5), "#ffe2c0", 1.6, 12)


def goro():
    """A battered captain: topknot, heavy brows, beard and a scar."""
    light()
    pick = scatter(3)
    skin, dark, hair, shine, robe = "#c98455", "#9c5a3c", "#2b1d36", "#5a3a4a", "#2d4684"
    me = group((0, 0, 0), 152)
    # Shoulders, crossed robe, red scarf.
    tube([(-2.7, 0, 0.1), (-1.5, 0, 1.25), (0, 0, 1.5), (1.5, 0, 1.25), (2.7, 0, 0.1)], [1.05, 1.15, 1.2, 1.15, 1.05], robe, me)
    tube([(0, 0, -1.4), (0, 0, 1.3)], [2.1, 1.7], robe, me)
    for side in (-1, 1):
        tube([(side * 3.0, 0, -1.4), (side * 2.8, 0, 0.0)], [0.98, 1.08], robe, me)
        ball((side * 2.72, 0, 0.05), 1.1, robe, me)
        tube([(side * 0.95, 0.9, 1.95), (side * 0.35, 1.75, 0.7), (-side * 0.5, 1.95, -0.7), (-side * 0.8, 1.9, -1.6)], [0.3] * 4, "#f0dfba" if side > 0 else "#e8d2a4", me)
    tube([(0, 0, 1.6), (0, 0.1, 2.8)], [0.85, 0.8], dark, me)
    ring = [(math.sin(n * math.pi / 6) * 1.15, math.cos(n * math.pi / 6) * 1.1 + 0.1, 1.9) for n in range(13)]
    tube(ring, [0.46] * 13, "#e2492f", me)
    tube([(-0.9, -0.8, 2.1), (-1.9, -1.2, 2.4), (-2.9, -1.4, 1.9), (-3.7, -1.5, 2.3)], [0.4, 0.42, 0.36, 0.05], "#e2492f", me)
    tube([(-0.9, -0.8, 1.9), (-1.8, -1.3, 1.6), (-2.9, -1.6, 1.1)], [0.36, 0.36, 0.05], "#b93324", me)
    head = group((0, 0.2, 4.05), 0, 1.12)
    head.parent = me
    ball((0, 0, 0.1), (1.45, 1.48, 1.5), skin, head)
    ball((0, 0.35, -0.75), (1.2, 1.12, 0.95), skin, head)
    for side in (-1, 1):
        ball((side * 1.46, -0.05, -0.1), (0.2, 0.36, 0.46), dark, head)
        eye(head, side, "#7a4526", 0.33, 1, 0.72)
        brow = [on(side * a, u, 1.62) for a, u in ((7, 10), (20, 16), (39, 21))]
        tube(brow, [0.2, 0.2, 0.06], hair, head)
        tube([on(side * 9, 7, 1.56), on(side * 24, 11, 1.58), on(side * 36, 8, 1.52)], [0.06, 0.09, 0.05], dark, head)
    tube([(0, 1.42, 0.05), (0, 1.75, -0.35)], [0.13, 0.24], skin, head)
    ball((0, 1.7, -0.42), (0.27, 0.22, 0.18), dark, head)
    # Beard, moustache and a mouth that disapproves.
    for down, count in ((-34, 13), (-48, 11), (-64, 8)):
        for n in range(count):
            around = -100 + 200 * n / (count - 1) + pick.uniform(-4, 4)
            if down == -34 and abs(around) < 42:
                continue
            a, b = on(around, down, 1.42), on(around * 0.96, down - 17, 1.82)
            tube([a, on(around, down - 9, 1.72), b], [0.36, 0.3, 0.0], shine if pick.random() < 0.3 else hair, head)
    for side in (-1, 1):
        tube([on(side * 2, -24, 1.62), on(side * 15, -27, 1.62), on(side * 27, -36, 1.62)], [0.14, 0.15, 0.04], hair, head)
    tube([on(-11, -37, 1.6), on(0, -34, 1.66), on(11, -37, 1.6)], [0.05, 0.07, 0.05], "#7a2a2a", head)
    ball(on(0, -47, 1.55), (0.7, 0.24, 0.24), shine, head)
    tube([on(33, 24, 1.52), on(30, 4, 1.58), on(35, -16, 1.5)], [0.05, 0.07, 0.04], "#f0b08a", head)  # scar
    # Swept back hair tied in a knot.
    ball((0, -0.2, 0.35), (1.55, 1.5, 1.45), hair, head)
    for down, count in ((62, 9), (40, 13), (20, 14)):
        for n in range(count):
            around = n / count * 360 + pick.uniform(-7, 7)
            ahead = math.cos(math.radians(around))
            if down < 30 and ahead > 0.2 or down < 50 and ahead > 0.88:
                continue
            a = on(around, down + 4, 1.45)
            b = (a[0] * 0.95, a[1] * 0.85 - 0.25, a[2] + 0.5)
            c = (a[0] * 0.75 + pick.uniform(-0.2, 0.2), a[1] * 0.5 - 0.8, a[2] + 0.85)
            tube([a, b, c], [0.36, 0.3, 0.0], shine if pick.random() < 0.35 else hair, head)
    tube([(0, -0.5, 1.7), (0, -0.7, 2.15)], [0.42, 0.36], "#e2492f", head)
    for n in range(12):
        a = n / 12 * 6.28
        tube([(0, -0.7, 2.1), (math.sin(a) * 0.5, -0.8 + math.cos(a) * 0.4, 2.6), (math.sin(a) * 1.0, -1.0 + math.cos(a) * 0.7, 2.75 + pick.uniform(0, 0.5))], [0.32, 0.28, 0.0], shine if n % 3 == 0 else hair, head)


def vanta():
    """A calm machine with one very attentive eye."""
    light()
    shell, seam, black, amber = "#c2d2df", "#6f8ba0", "#121a2c", "#ffb62e"
    me = group((0, 0, 0), 158)
    ball((0, 0, 0), (2.3, 2.3, 2.3), shell, me)
    ball((0, 0.62, 0), (1.72, 1.78, 1.72), black, me)
    for far, y, thick, color, glow in ((1.62, 1.62, 0.13, seam, 0), (1.08, 2.18, 0.1, amber, 0.5), (0.72, 2.34, 0.05, "#7fe3ff", 1.2)):
        circle = [(math.sin(n * math.pi / 12) * far, y, math.cos(n * math.pi / 12) * far) for n in range(25)]
        tube(circle, [thick] * 25, color, me, glow=glow)
    ball((0, 2.25, 0), (0.5, 0.2, 0.5), amber, me, glow=0.7)
    ball((0.05, 2.42, 0.08), (0.2, 0.08, 0.2), "#fff6d8", me, glow=2)
    # A heavy lid, so it always looks unimpressed.
    lid = [(math.sin(a) * 1.72, 1.55 + math.cos(a) * 0.55, 0.95 - abs(math.sin(a)) * 0.35) for a in (n * 0.24 - 1.44 for n in range(13))]
    tube(lid, [0.1, *[0.28] * 11, 0.1], shell, me)
    for turn in (55, -55, 125, -125, 180):
        a = math.radians(turn)
        tube([(math.sin(a) * 0.5, math.cos(a) * 0.5, 2.25), (math.sin(a) * 1.7, math.cos(a) * 1.7, 1.6), (math.sin(a) * 2.32, math.cos(a) * 2.32, 0.2)], [0.05] * 3, seam, me)
    for side in (-1, 1):
        ball((side * 2.25, -0.1, 0), (0.35, 0.8, 0.8), seam, me)
        ball((side * 2.5, -0.1, 0), (0.18, 0.45, 0.45), amber, me, glow=0.4)
    ring = group((0, 0, -0.3), 0)
    ring.parent, ring.rotation_euler.x = me, math.radians(-9)
    for n in range(12):
        points = [(math.sin(a) * 3.35, math.cos(a) * 3.35, 0) for a in ((n * 30 + k * 5) * math.pi / 180 for k in range(6))]
        bright = n % 3 == 0
        tube(points, [0.2] * 6, amber if bright else "#4a6680", ring, glow=0.4 if bright else 0)
    tube([(0, 0, 2.2), (0, 0, 2.75)], [0.42, 0.34], seam, me)
    tube([(0, 0, 2.7), (0, -0.1, 3.5)], [0.09, 0.07], black, me)
    ball((0, -0.1, 3.6), 0.2, "#ff5a4a", me, glow=1.4)


def quill():
    """A professor at the end of her patience: great round glasses, a bun and the pen stuck in it."""
    light()
    pick = scatter(8)
    skin, dark, hair, shine, robe = "#efbd95", "#d08a68", "#a9adc4", "#dfe2f0", "#9a2443"
    me = group((0, 0, 0), 205)
    tube([(-2.2, 0, 0.1), (-1.2, 0, 1.15), (0, 0, 1.35), (1.2, 0, 1.15), (2.2, 0, 0.1)], [0.85, 0.95, 1.0, 0.95, 0.85], robe, me)
    tube([(0, 0, -1.4), (0, 0, 1.2)], [1.9, 1.45], robe, me)
    for side in (-1, 1):
        tube([(side * 2.45, 0, -1.4), (side * 2.3, 0, 0.0)], [0.84, 0.9], robe, me)
        ball((side * 2.22, 0, 0.05), 0.92, robe, me)
        tube([(side * 0.9, 0.7, 1.95), (side * 0.95, 1.45, 0.7), (side * 0.5, 1.75, -1.5)], [0.3, 0.34, 0.3], "#6d1730", me)
        tube([(side * 0.3, 1.1, 1.9), (side * 0.75, 1.35, 1.45)], [0.36, 0.12], "#fff6e2", me)
    tube([(0, 1.3, 1.6), (0, 1.75, 0.6), (0, 1.85, -1.2)], [0.24, 0.42, 0.3], "#2f7a5c", me)
    ball((0, 1.55, 1.5), (0.26, 0.2, 0.26), "#ffd15c", me)
    tube([(0, 0, 1.5), (0, 0.1, 2.7)], [0.55, 0.52], dark, me)
    head = group((0, 0.15, 3.65), 0, 1.12)
    head.parent = me
    ball((0, 0, 0.1), (1.4, 1.42, 1.5), skin, head)
    ball((0, 0.4, -0.8), (0.95, 0.98, 0.85), skin, head)
    for side in (-1, 1):
        ball((side * 1.4, -0.05, -0.15), (0.18, 0.32, 0.42), dark, head)
        tube([(side * 1.45, -0.05, -0.55), (side * 1.47, -0.05, -0.85)], [0.1, 0.13], "#2f9a7c", head)
        eye(head, side, "#2f7a5c", 0.43, 2, 1.05, 25)
        # Glasses: a round frame standing just off the face.
        cx, cy, _ = on(side * 26, 0, 1.72)
        turn = -math.radians(side * 22)
        frame = [(cx + math.cos(a) * 0.6 * math.cos(turn), cy + math.cos(a) * 0.6 * math.sin(turn), 0.05 + math.sin(a) * 0.62) for a in (n * math.pi / 8 for n in range(17))]
        tube(frame, [0.085] * 17, "#ffc23d", head)
        tube([(cx + side * 0.55, cy - 0.25, 0.1), (side * 1.45, 0, 0.1)], [0.07, 0.07], "#ffc23d", head)
        tube([on(side * a, u, 1.56) for a, u in ((9, 34), (24, 39), (40, 31))], [0.07, 0.11, 0.04], "#7f84a0", head)
        ball(on(side * 38, -22, 1.36), (0.24, 0.12, 0.16), "#f29a86", head, turn=(0, 0, -side * 38))
    tube([(-0.2, 1.72, 0.1), (0.2, 1.72, 0.1)], [0.07, 0.07], "#ffc23d", head)
    tube([(0, 1.38, 0.0), (0, 1.72, -0.3)], [0.1, 0.17], skin, head)
    ball(on(0, -36, 1.46), (0.3, 0.14, 0.24), "#7a1a30", head)  # mid-complaint
    ball(on(0, -31, 1.52), (0.22, 0.1, 0.07), "#fffaf0", head)
    ball((0, -0.25, 0.35), (1.5, 1.42, 1.42), hair, head)
    for n in range(30):  # hair pulled up into the bun
        around = n / 30 * 360
        ahead = math.cos(math.radians(around))
        low = 34 if ahead > 0.35 else 4 if ahead > -0.2 else -28
        tube([on(around, low, 1.42), on(around, low * 0.4 + 45, 1.66), (0, -0.4, 1.75)], [0.22, 0.25, 0.2], shine if n % 3 == 0 else hair, head)
    for around, side in ((48, 1), (-50, -1), (160, 1)):  # strands that have given up
        a = on(around, 22, 1.5)
        tube([a, (a[0] * 1.2, a[1] * 1.05, a[2] - 0.5), (a[0] * 1.35 + side * 0.15, a[1], a[2] - 1.0)], [0.14, 0.12, 0.0], shine, head)
    ball((0, -0.45, 2.15), (0.85, 0.82, 0.72), hair, head)
    for n in range(9):
        a = n / 9 * 6.28
        points = [(math.sin(a + k * 0.5) * 0.8 * math.cos(k * 0.45 - 0.5), -0.45 + math.cos(a + k * 0.5) * 0.78 * math.cos(k * 0.45 - 0.5), 2.15 + math.sin(k * 0.45 - 0.5) * 0.72) for k in range(5)]
        tube(points, [0.13] * 5, shine if n % 2 else "#8d92ad", head)
    # The feather pen.
    tube([(-1.0, -0.2, 1.75), (0.4, -0.35, 2.4), (1.9, -0.5, 3.6)], [0.05, 0.07, 0.05], "#6b3d24", head)
    for k in range(13):
        t = k / 12
        x, z = 0.75 + t * 1.35, 2.62 + t * 1.25
        wide = 0.42 * math.sin(math.pi * min(1, t * 0.85 + 0.14)) + 0.05
        for side in (-1, 1):
            tube([(x, -0.45, z), (x - side * wide * 0.7 + 0.16, -0.45, z + side * wide * 0.7 + 0.18)], [0.09, 0.03], "#2f7a5c" if k in (3, 4, 8) else "#fff6e2", head)
