"""The player: the boy with the red headband from the avatar sheet, sitting with his training bag.

He is made of chunky, soft-edged blocks. He faces y, his right hand is on +x and z runs up.
"""

import math

from mathutils import Euler, Vector

from studio import group, scatter, solid

SKIN, SKIN_DARK = "#eaa673", "#c67c50"
HAIR = ("#231c2b", "#2b2233", "#382c3f", "#51394a")
HOODIE, HOODIE_DARK, RED, RED_DARK = "#f1eef0", "#cfc9d2", "#e2352f", "#b0221f"
TROUSERS, TROUSERS_DARK = "#35323d", "#25232c"
BAG, BAG_LIGHT, ROLL, ROLL_DARK = "#2d3038", "#444955", "#5c8052", "#3b5a39"
SOLE, INK = "#fbf8f4", "#1d1319"

BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def block(at, size, color, parent, turn=(0, 0, 0), taper=(1, 1), slide=(0, 0), soft=None, kind="smooth"):
    """A box whose bottom can be narrower than its top (`taper`) and moved sideways (`slide`)."""
    x, y, z = (n / 2 for n in size)
    low = [(a * x * taper[0] + slide[0], b * y * taper[1] + slide[1], -z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    high = [(a * x, b * y, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    way = Euler([math.radians(a) for a in turn]).to_matrix()
    corners = [way @ Vector(c) + Vector(at) for c in low + high]
    return solid(corners, BOX, color, parent, min(size) * 0.12 if soft is None else soft, kind)


def log(at, long, thick, color, parent):
    """An eight-sided roll lying along x."""
    ring = [(math.cos(a) * thick / 2, math.sin(a) * thick / 2) for a in ((n + 0.5) * math.tau / 8 for n in range(8))]
    corners = [(at[0] + side * long / 2, at[1] + y, at[2] + z) for side in (-1, 1) for y, z in ring]
    faces = [tuple(range(7, -1, -1)), tuple(range(8, 16))] + [(n, (n + 1) % 8, 8 + (n + 1) % 8, 8 + n) for n in range(8)]
    solid(corners, faces, color, parent, 0.03)


def beam(points, sizes, color, parent, side=(1, 0, 0), soft=0.05, kind="smooth"):
    """A square bar through some points. Each size is (across `side`, the other way)."""
    points = [Vector(p) for p in points]
    corners, last = [], len(points) - 1
    for n, (point, size) in enumerate(zip(points, sizes)):
        along = (points[min(n + 1, last)] - points[max(n - 1, 0)]).normalized()
        across = Vector(side) - along * along.dot(Vector(side))
        across = across.normalized() if across.length > 1e-3 else along.orthogonal().normalized()
        up = along.cross(across)
        corners += [point + across * a * size[0] / 2 + up * b * size[1] / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(3, 2, 1, 0), tuple(4 * last + n for n in range(4))]
    for n in range(last):
        faces += [(4 * n + k, 4 * n + (k + 1) % 4, 4 * n + 4 + (k + 1) % 4, 4 * n + 4 + k) for k in range(4)]
    return solid(corners, faces, color, parent, soft, kind)


def hair(head, seed=7):
    """Thick swept locks in rings from the crown down, longest at the back, and a fringe over the headband."""
    pick = scatter(seed)
    block((0, -0.12, 0.95), (2.86, 2.72, 1.0), HAIR[0], head, soft=0.3)
    block((0, -0.72, 0.1), (2.84, 1.55, 1.7), HAIR[0], head, soft=0.25)

    def lock(root, way, long, wide, drop=0.0, thick=0.62):
        root, way = Vector(root), Vector(way).normalized()
        spots = [root + way * long * t + Vector((0, 0, -drop * t * t)) for t in (0, 0.4, 0.75, 1)]
        sizes = [(wide * k, wide * k * thick) for k in (0.95, 1.12, 0.74, 0.1)]
        flat = Vector((way.y, -way.x, 0)) if abs(way.x) + abs(way.y) > 0.15 else Vector((1, 0, 0))
        beam(spots, sizes, pick.choice((HAIR[0], HAIR[1], HAIR[1], HAIR[2], HAIR[2], HAIR[3])), head, flat, 0.045)

    # (how high, how far out, how many, how long, how much they rise, how much they hang)
    for high, out, count, long, rise, drop in (
        (1.38, 0.2, 5, 1.6, 1.7, 0.0), (1.34, 0.65, 9, 1.6, 1.05, 0.12), (1.15, 1.05, 12, 1.5, 0.5, 0.25),
        (0.66, 1.2, 13, 1.4, 0.12, 0.45), (0.05, 1.2, 12, 1.15, -0.25, 0.4), (-0.45, 1.1, 11, 0.9, -0.65, 0.2),
    ):
        for n in range(count):
            a = (n + pick.uniform(-0.25, 0.25)) / count * math.tau
            x, y = math.sin(a), math.cos(a)
            if high < 1.0 and y > 0.05 or high < 0 and y > -0.3:
                continue
            lock((x * out, y * out * 0.95 - 0.1, high), (x * 0.95, y * 0.8 - 0.45, rise + pick.uniform(-0.12, 0.16)), long * pick.uniform(0.85, 1.25), pick.uniform(0.62, 0.86), drop)
    for x, lean, long in ((-1.15, -0.3, 0.95), (-0.75, -0.35, 0.8), (-0.34, 0.25, 0.92), (0.08, 0.4, 0.72), (0.5, 0.35, 0.95), (0.9, 0.3, 0.78), (1.22, 0.1, 1.0)):
        lock((x, 1.1, 1.18), (lean, 0.62, -0.62), long, 0.52, 0.22, 0.5)
    for side in (-1, 1):
        lock((side * 1.38, 0.72, 0.72), (side * 0.12, 0.1, -1), 1.15, 0.42, 0, 0.55)
        lock((side * 1.4, 0.3, 0.66), (side * 0.16, -0.1, -1), 0.95, 0.5, 0, 0.55)


def headband(head):
    for spot, size in (((0, 1.36, 0.62), (2.84, 0.12, 0.44)), ((0, -1.42, 0.62), (2.6, 0.12, 0.44)), ((1.42, 0, 0.62), (0.12, 2.76, 0.44)), ((-1.42, 0, 0.62), (0.12, 2.76, 0.44))):
        block(spot, size, RED, head, soft=0.03)
    # Two tails that fly out behind him on the wind.
    for color, way in ((RED, [(0.5, -1.4, 0.55), (0.75, -2.3, 0.95), (0.85, -3.2, 0.62), (0.95, -4.15, 1.05), (1.0, -4.9, 0.8)]), (RED_DARK, [(0.35, -1.4, 0.45), (0.5, -2.2, 0.2), (0.6, -3.0, 0.32), (0.7, -3.8, -0.16), (0.75, -4.3, -0.1)])):
        beam(way, [(0.14, 0.42), (0.15, 0.56), (0.15, 0.62), (0.15, 0.62), (0.14, 0.46)], color, head, (1, 0, 0), 0.03)


def face(head):
    front = 1.305

    def mark(x, z, wide, tall, color, out=0.0, turn=0):
        block((x, front + out, z), (wide, 0.05, tall), color, head, (0, turn, 0), soft=0)

    for side in (-1, 1):
        x = side * 0.62
        mark(x, -0.12, 0.7, 0.66, "#ffffff")
        mark(x - side * 0.03, -0.13, 0.46, 0.64, "#6b3320", 0.02)
        mark(x - side * 0.03, -0.28, 0.36, 0.26, "#b3622f", 0.035)
        mark(x - side * 0.03, -0.08, 0.24, 0.38, INK, 0.05)
        mark(x + 0.1, 0.07, 0.15, 0.16, "#ffffff", 0.065)
        mark(x, 0.23, 0.82, 0.13, INK, 0.06)
        mark(x + side * 0.38, 0.13, 0.12, 0.16, INK, 0.055)
        mark(x, 0.42, 0.78, 0.15, HAIR[0], 0.08, side * -7)
        mark(x + side * 0.3, -0.54, 0.28, 0.1, "#ee8f6c", -0.01)
    block((0, front + 0.05, -0.42), (0.2, 0.16, 0.2), SKIN, head, taper=(1.3, 1.4), soft=0.04)
    mark(0.02, -0.83, 0.56, 0.07, "#7b3527", 0.0)
    mark(0.32, -0.78, 0.09, 0.09, "#7b3527", 0.0)
    mark(-0.28, -0.79, 0.09, 0.08, "#7b3527", 0.0)
    block((0.86, front, -0.66), (0.42, 0.06, 0.17), "#ffe3c2", head, (0, -24, 0), soft=0.01)  # a plaster


def trainer(at, turn, parent, tilt=0):
    foot = group(at, turn)
    foot.rotation_euler.x = math.radians(tilt)
    foot.parent = parent
    block((0, 0, 0.62), (0.72, 0.82, 0.8), SKIN_DARK, foot)
    block((0, 0.42, 0.1), (1.0, 2.15, 0.2), SOLE, foot, soft=0.06)
    block((0, 1.3, 0.14), (0.94, 0.5, 0.3), SOLE, foot, (12, 0, 0), soft=0.08)
    block((0, 0.3, 0.38), (0.94, 1.8, 0.46), RED, foot, soft=0.12)
    block((0, 1.1, 0.35), (0.86, 0.6, 0.36), RED_DARK, foot, soft=0.1)
    block((0, -0.1, 0.78), (0.95, 1.05, 0.52), RED, foot, soft=0.1)
    block((0, 0.42, 0.8), (0.5, 0.55, 0.42), SOLE, foot, (-28, 0, 0), soft=0.05)
    for n in range(3):
        block((0, 0.5 + n * 0.22, 0.86 - n * 0.12), (0.78, 0.1, 0.09), SOLE, foot, soft=0.02)
    for side in (-1, 1):
        block((side * 0.48, 0.15, 0.42), (0.05, 0.62, 0.18), SOLE, foot, (18, 0, 0), soft=0)


def leg(hip, knee, ankle, parent, outside):
    """Baggy cargo trousers, gathered above the ankle."""
    hip, knee, ankle = Vector(hip), Vector(knee), Vector(ankle)
    beam([hip, hip.lerp(knee, 0.5), knee], [(1.3, 1.3), (1.5, 1.5), (1.3, 1.35)], TROUSERS, parent, soft=0.16, kind="paint")
    beam([knee + (knee - ankle) * 0.13, knee.lerp(ankle, 0.42), knee.lerp(ankle, 0.8)], [(1.28, 1.3), (1.4, 1.45), (1.12, 1.15)], TROUSERS, parent, soft=0.16, kind="paint")
    beam([knee.lerp(ankle, 0.76), knee.lerp(ankle, 0.94)], [(1.0, 1.02), (0.94, 0.96)], TROUSERS_DARK, parent, soft=0.08)
    middle, down = hip.lerp(knee, 0.58), (knee - hip).normalized()
    out = Vector((outside * 0.8, 0, 0))
    beam([middle + out - down * 0.5, middle + out + down * 0.5], [(0.24, 1.0), (0.24, 1.0)], TROUSERS_DARK, parent, soft=0.06)
    beam([middle + out * 1.1 - down * 0.55, middle + out * 1.1 - down * 0.25], [(0.24, 1.08), (0.24, 1.08)], TROUSERS, parent, soft=0.05)


def arm(shoulder, elbow, wrist, hand, parent):
    shoulder, elbow, wrist, hand = Vector(shoulder), Vector(elbow), Vector(wrist), Vector(hand)
    beam([shoulder + (shoulder - elbow) * 0.12, shoulder.lerp(elbow, 0.45), elbow], [(1.12, 1.2), (1.2, 1.28), (1.05, 1.1)], HOODIE, parent, soft=0.16)
    beam([shoulder.lerp(elbow, 0.82), elbow + (elbow - shoulder) * 0.12], [(1.2, 1.26), (1.18, 1.24)], HOODIE_DARK, parent, soft=0.09)
    beam([elbow, elbow.lerp(wrist, 0.35), wrist], [(0.8, 0.82), (0.86, 0.88), (0.62, 0.64)], SKIN, parent, soft=0.12)
    beam([elbow.lerp(wrist, 0.76), elbow.lerp(wrist, 1.02)], [(0.76, 0.78), (0.74, 0.76)], INK, parent, soft=0.06)
    beam([wrist, wrist.lerp(hand, 0.55)], [(0.66, 0.48), (0.8, 0.5)], SKIN, parent, soft=0.09)
    for n in range(4):
        side = Vector(((n - 1.5) * 0.2, 0, 0))
        a, b = wrist.lerp(hand, 0.5) + side, hand + side * 1.05
        beam([a, a.lerp(b, 0.6), b + Vector((0, 0, -0.16))], [(0.18, 0.26), (0.18, 0.24), (0.16, 0.2)], SKIN, parent, soft=0.03)


def backpack(parent):
    bag = group((0, -1.65, 2.55))
    bag.parent = parent
    block((0, 0, 0), (2.5, 1.35, 3.0), BAG, bag, soft=0.26, kind="paint")
    block((0, -0.12, 1.32), (2.58, 1.5, 0.75), BAG_LIGHT, bag, soft=0.18, kind="paint")
    block((0, -0.8, -0.55), (1.9, 0.5, 1.35), BAG_LIGHT, bag, soft=0.14, kind="paint")
    block((0, -1.08, -0.05), (1.96, 0.08, 0.14), RED, bag, soft=0)
    for side in (-1, 1):
        block((side * 1.32, -0.05, -0.55), (0.36, 0.95, 1.25), BAG_LIGHT, bag, soft=0.1, kind="paint")
        block((side * 1.52, -0.05, -0.12), (0.06, 0.98, 0.16), RED, bag, soft=0)
        block((side * 0.78, -0.7, 0.45), (0.22, 0.12, 0.95), RED, bag, soft=0.03)
        beam([(side * 0.95, 0.5, 1.5), (side * 1.0, 1.5, 1.95), (side * 1.0, 2.58, 1.3), (side * 1.05, 2.62, 0.1), (side * 1.3, 1.6, -0.9)], [(0.42, 0.18)] * 5, BAG_LIGHT, bag, soft=0.04)
    # A rolled mat strapped on top.
    for thick, half, color in ((1.12, 1.5, ROLL), (0.8, 1.54, ROLL_DARK), (0.5, 1.57, ROLL), (0.22, 1.6, ROLL_DARK)):
        log((0, -0.35, 2.16), half * 2, thick, color, bag)
    for x in (-0.85, 0.85):
        log((x, -0.35, 2.16), 0.24, 1.22, BAG, bag)



def boy(at=(0, 0, 0), turn=-70, look=-52, scale=1.0):
    """Sits with one knee up and an arm across it. `look` turns his head further than his body."""
    me = group(at, turn, scale)
    # Legs.
    leg((-0.72, 0.1, 0.85), (-1.75, 2.15, 1.05), (-0.35, 2.85, 0.62), me, -1)
    trainer((0.15, 3.05, 0.02), -70, me)
    leg((0.78, 0.1, 0.9), (1.05, 2.25, 3.05), (1.12, 2.85, 0.85), me, 1)
    trainer((1.12, 2.95, 0.02), -4, me)
    # Hoodie.
    block((0, 0, 0.95), (2.35, 1.75, 0.75), TROUSERS, me, soft=0.18, kind="paint")
    block((0, 0.05, 2.75), (2.62, 1.75, 3.05), HOODIE, me, (-4, 0, 0), taper=(0.92, 0.98), soft=0.24)
    block((0, 0, 1.42), (2.58, 1.86, 0.46), HOODIE_DARK, me, soft=0.1)
    block((0, 0.12, 4.22), (2.3, 1.5, 0.5), HOODIE, me, soft=0.18)
    block((0, 1.0, 2.05), (1.5, 0.22, 0.85), HOODIE_DARK, me, taper=(1.25, 1), soft=0.08)
    beam([(0, 0.15, 4.1), (0, 0.25, 5.1)], [(1.0, 1.0), (0.95, 0.95)], SKIN_DARK, me)
    # The hood lies open round his neck.
    for x, y, wide, deep, tall, spin in ((0, -0.72, 2.1, 0.75, 0.95, 0), (1.0, -0.1, 0.62, 1.55, 0.85, -8), (-1.0, -0.1, 0.62, 1.55, 0.85, 8), (0.62, 0.82, 0.95, 0.42, 0.6, -28), (-0.62, 0.82, 0.95, 0.42, 0.6, 28)):
        block((x, y, 4.62), (wide, deep, tall), HOODIE if y > 0.5 else HOODIE_DARK if y < -0.5 else HOODIE, me, (0, 0, spin), taper=(1.12, 1.12), soft=0.14)
    for side in (-1, 1):
        beam([(side * 0.36, 1.02, 4.35), (side * 0.42, 1.2, 3.6), (side * 0.38, 1.12, 2.95)], [(0.12, 0.12)] * 3, RED, me, soft=0.02)
        beam([(side * 0.38, 1.12, 2.98), (side * 0.38, 1.12, 2.7)], [(0.17, 0.17)] * 2, RED_DARK, me, soft=0.02)
    # One arm across the raised knee, the other hand on the grass behind him.
    arm((1.62, 0.1, 3.85), (1.95, 0.95, 2.95), (1.35, 2.55, 3.72), (1.12, 3.5, 3.45), me)
    arm((-1.62, 0.0, 3.85), (-2.1, -0.75, 2.6), (-2.2, -1.2, 0.85), (-2.2, -1.0, 0.12), me)
    # Two red arrows on his sleeve.
    down, over = Vector((0.26, 0.68, -0.72)).normalized(), Vector((0, 0.73, 0.69))
    for n in range(2):
        tip = Vector((2.3, 0.38, 3.58)) + down * (n * 0.34 - 0.2)
        beam([tip + down * 0.22 - over * 0.36, tip, tip + down * 0.22 + over * 0.36], [(0.12, 0.15)] * 3, RED, me, soft=0)
    head = group((0.05, 0.4, 6.35), look)
    head.rotation_euler.x = math.radians(5)
    head.parent = me
    block((0, 0, 0.3), (2.7, 2.58, 1.7), SKIN, head, soft=0.2)
    block((0, 0, -0.68), (2.7, 2.58, 1.0), SKIN, head, taper=(0.74, 0.86), slide=(0, 0.1), soft=0.1)
    for side in (-1, 1):
        block((side * 1.42, 0.0, -0.2), (0.28, 0.56, 0.72), SKIN, head, soft=0.08)
        block((side * 1.56, 0.02, -0.2), (0.06, 0.28, 0.4), SKIN_DARK, head, soft=0)
    face(head)
    hair(head)
    headband(head)
    backpack(me)
