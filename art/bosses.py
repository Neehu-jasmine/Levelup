"""The three weekly bosses. Each one is a way of not training, grown large."""

import math

from mentors import eye, light, on
from studio import Sculpt, group, scatter


def claws(s, at, side, color, parent, reach=0.34):
    for n in (-1, 0, 1):
        x, y, z = at[0] + n * 0.36, at[1] + 0.35, at[2]
        s.tube([(x, y, z), (x + side * 0.05, y + reach, z - 0.12), (x + side * 0.08, y + reach + 0.2, z - 0.4)], [0.2, 0.16, 0.0], color, parent)


def sofa_oni():
    """An ogre that has sat for so long that the sofa grew on."""
    light()
    pick = scatter(5)
    skin, low, cloth, seam, horn, hair = "#d8483a", "#a32c33", "#3f7a68", "#2b5a50", "#f6e3b4", "#2b1d36"
    s, me = Sculpt(), group((0, 0, 0), 162)
    # The sofa: a back, two arms and a seat that sags.
    s.tube([(-3.2, -1.2, 0.2), (-2.6, -1.4, 3.1), (0, -1.5, 3.6), (2.6, -1.4, 3.1), (3.2, -1.2, 0.2)], [0.9] * 5, cloth, me)
    s.tube([(-2.4, -1.3, 0.2), (-2.0, -1.4, 2.4), (2.0, -1.4, 2.4), (2.4, -1.3, 0.2)], [1.2] * 4, seam, me)
    for side in (-1, 1):
        s.tube([(side * 3.5, -1.0, 0.4), (side * 3.5, 1.5, 0.4)], [1.0, 1.0], cloth, me)
        s.tube([(side * 3.5, -1.0, -0.9), (side * 3.5, 1.4, -0.9)], [0.85, 0.85], seam, me)
        s.ball((side * 3.5, 2.3, 0.4), (0.62, 0.2, 0.62), "#f2b64a", me)
        s.tube([(side * 3.3, 1.4, -1.6), (side * 3.4, 1.5, -2.3)], [0.32, 0.22], "#6b3d24", me)
    s.tube([(-2.6, 0.7, -0.9), (2.6, 0.7, -0.9)], [1.15, 1.15], cloth, me)
    # The ogre in it.
    s.ball((0, 0.5, 1.0), (2.2, 1.75, 1.75), skin, me)
    s.ball((0, 1.25, 0.8), (1.55, 1.2, 1.25), "#f0846a", me)
    s.tube([(-2.0, 1.0, -0.3), (0, 2.0, -0.55), (2.0, 1.0, -0.3)], [0.55, 0.6, 0.55], "#f2b64a", me)
    for x in (-1.1, 0.0, 1.1):
        s.tube([(x, 2.05, -0.1), (x + 0.25, 2.2, -0.95)], [0.2, 0.05], "#2b1d36", me)
    for side in (-1, 1):
        s.tube([(side * 1.9, 0.5, 1.7), (side * 2.9, 1.2, 1.3), (side * 3.3, 2.0, 1.45)], [0.72, 0.6, 0.62], skin, me)
        claws(s, (side * 3.3, 2.2, 1.45), side, horn, me)
        s.tube([(side * 1.0, 1.2, -0.7), (side * 1.5, 2.7, -0.9), (side * 1.5, 2.9, -2.0)], [0.75, 0.66, 0.6], skin, me)
        s.ball((side * 1.5, 3.25, -2.2), (0.72, 0.9, 0.42), low, me)
        claws(s, (side * 1.5, 3.5, -2.2), side, horn, me, 0.3)
    s.tube([(3.3, 2.75, 1.2), (3.3, 2.9, 2.3)], [0.24, 0.24], "#22243a", me)  # the remote
    for z, color in ((2.25, "#ff5a4a"), (1.95, "#fff6e2"), (1.7, "#fff6e2")):
        s.ball((3.3, 3.12, z), 0.09, color, me, kind="glow")
    head = group((0, 0.75, 3.3), 0, 1.15)
    head.parent = me
    s.ball((0, 0, 0.1), (1.5, 1.4, 1.35), skin, head)
    s.ball((0, 0.45, -0.6), (1.35, 1.05, 0.8), skin, head)
    for side in (-1, 1):
        eye(s, head, side, "#ffb01f", 0.36, 6, 0.62)
        s.tube([on(side * 7, 13, 1.62), on(side * 22, 20, 1.62), on(side * 40, 30, 1.5)], [0.24, 0.22, 0.05], hair, head)
        s.tube([on(side * 26, 48, 1.4), (side * 1.0, 0.7, 2.0), (side * 1.25, 0.6, 2.75)], [0.42, 0.3, 0.0], horn, head)
        s.tube([(side * 0.6, 1.5, -0.95), (side * 0.7, 1.75, -0.35)], [0.19, 0.0], "#fffaf0", head)
        s.ball((side * 1.5, -0.1, 0.0), (0.4, 0.3, 0.42), low, head)
    s.tube([on(-24, -36, 1.62), on(0, -30, 1.72), on(24, -36, 1.62)], [0.1, 0.13, 0.1], "#5e1420", head)
    s.ball((0, 1.55, -0.15), (0.36, 0.28, 0.24), low, head)
    for n in range(26):
        around = 70 + n / 25 * 220 + pick.uniform(-6, 6)
        a = on(around, pick.uniform(5, 60), 1.35)
        s.tube([a, (a[0] * 1.25, a[1] * 1.2, a[2] + 0.3), (a[0] * 1.55, a[1] * 1.5 - 0.1, a[2] + 0.05)], [0.4, 0.3, 0.0], hair if n % 4 else "#5a3a4a", head)
    s.carve(0.1, turn=162)


def snooze_nine():
    """A towering alarm clock that only knows one word."""
    light()
    shell, seam, black, amber, red = "#c2d2df", "#6f8ba0", "#121a2c", "#ff9a14", "#ff5a4a"
    s, me = Sculpt(), group((0, 0, 0), 162)
    s.tube([(0, -0.9, 1.0), (0, 1.0, 1.0)], [2.7, 2.7], shell, me)
    s.ball((0, 1.75, 1.0), (2.3, 0.6, 2.3), black, me)
    ring = [(math.sin(n * math.pi / 14) * 2.42, 1.75, 1.0 + math.cos(n * math.pi / 14) * 2.42) for n in range(29)]
    s.tube(ring, [0.3] * 29, "#2f6bdc", me)
    for n in range(12):
        a = n * math.pi / 6
        s.ball((math.sin(a) * 1.85, 2.2, 1.0 + math.cos(a) * 1.85), 0.13 if n % 3 else 0.2, amber, me, kind="glow")
    # Eyes that are nearly shut, and a mouth that says five more minutes.
    for side in (-1, 1):
        s.tube([(side * 0.35, 2.4, 1.38), (side * 0.85, 2.38, 1.55), (side * 1.3, 2.3, 1.42)], [0.17, 0.2, 0.13], red, me, kind="glow")
        s.tube([(side * 0.25, 2.42, 1.62), (side * 0.85, 2.42, 1.86), (side * 1.4, 2.3, 1.95)], [0.16, 0.18, 0.1], shell, me)
        # Bells, arms and legs.
        s.ball((side * 1.55, 0, 3.75), (1.05, 1.0, 0.85), "#f2b64a", me, kind="metal")
        s.tube([(side * 1.55, 0, 4.4), (side * 1.55, 0, 4.75)], [0.2, 0.26], seam, me)
        s.tube([(side * 1.1, 0, 3.0), (side * 1.4, 0, 3.4)], [0.25, 0.25], seam, me)
        s.ball((side * 2.85, 0, 1.4), 0.75, seam, me)
        s.tube([(side * 2.9, 0, 1.4), (side * 3.9, 0.4, 0.4), (side * 3.8, 1.6, -0.2)], [0.42, 0.4, 0.5], black, me)
        s.ball((side * 3.8, 1.9, -0.2), (0.85, 0.8, 0.8), shell, me)
        for n in (-1, 0, 1):
            s.tube([(side * 3.8 + n * 0.45, 2.4, 0.0), (side * 3.8 + n * 0.5, 2.95, -0.25)], [0.24, 0.16], seam, me)
        s.tube([(side * 1.3, 0, -1.3), (side * 1.6, 0.2, -2.4)], [0.55, 0.5], black, me)
        s.ball((side * 1.65, 0.7, -2.7), (0.85, 1.25, 0.5), shell, me)
        s.ball((side * 1.65, 1.75, -2.7), (0.45, 0.15, 0.22), amber, me, kind="glow")
    s.tube([(-0.55, 2.4, 0.2), (-0.2, 2.42, 0.42), (0.2, 2.42, 0.18), (0.55, 2.4, 0.4)], [0.11] * 4, amber, me, kind="glow")
    s.tube([(0, 0, 3.6), (0, 0, 4.9)], [0.16, 0.16], black, me)
    s.ball((0, 0, 5.0), (0.55, 0.45, 0.4), red, me, kind="glow")  # the button everybody presses
    s.carve(0.1, turn=162)


def duvet_dragon():
    """Warm, heavy, and it never lets anybody get up."""
    light()
    pick = scatter(9)
    scale, belly, quilt, patch, trim, horn = "#7d5bd6", "#e9c8f2", "#2f6f9e", "#e0a53c", "#fff1d6", "#f6e3b4"
    s, me = Sculpt(), group((0, 0, 0), 200)
    s.ball((0, 0, 0.6), (2.5, 2.1, 2.4), scale, me)
    s.ball((0, 1.0, 0.4), (1.7, 1.45, 1.9), belly, me)
    # The quilt over its shoulders, sewn from squares.
    for n in range(17):
        a = math.radians(62 + n * 14.75)
        for k in range(6):
            far, z = 2.35 + k * 0.17, 2.55 - k * 0.72
            color = (quilt, patch, "#c24d6d", "#3f8f7a")[(n // 2 + k * 3) % 4]
            s.ball((math.sin(a) * far, math.cos(a) * far * 0.95, z), (0.58, 0.5, 0.52), color, me)
        s.ball((math.sin(a) * 3.35, math.cos(a) * 3.2, -1.55 + pick.uniform(-0.15, 0.1)), 0.36, trim, me)
    for side in (-1, 1):
        s.tube([(side * 2.3, 1.1, 2.4), (side * 1.4, 1.9, 1.9), (side * 0.5, 2.3, 1.55)], [0.62, 0.6, 0.5], quilt if side < 0 else patch, me)
        s.tube([(side * 1.0, 2.2, 1.2), (side * 0.6, 2.6, 1.35)], [0.5, 0.42], scale, me)
        claws(s, (side * 0.75, 2.4, 1.3), side, horn, me, 0.26)
        s.ball((side * 1.5, 1.7, -1.6), (0.95, 1.25, 0.62), scale, me)
        claws(s, (side * 1.5, 2.5, -1.7), side, horn, me, 0.3)
    s.tube([(1.6, -0.6, -1.4), (3.4, 0.4, -1.75), (4.1, 1.9, -1.7), (3.3, 3.0, -1.6)], [0.85, 0.7, 0.45, 0.12], scale, me)
    s.tube([(3.4, 2.9, -1.5), (3.0, 3.4, -1.1), (2.6, 3.2, -1.5)], [0.1, 0.4, 0.0], patch, me)
    head = group((0, 0.7, 3.75), 0, 1.15)
    head.parent = me
    s.ball((0, 0, 0.1), (1.55, 1.45, 1.35), scale, head)
    s.ball((0, 1.25, -0.4), (1.1, 1.05, 0.75), belly, head)
    s.tube([(-0.85, 1.9, -0.55), (0, 2.28, -0.7), (0.85, 1.9, -0.55)], [0.08, 0.1, 0.08], "#4a2f7a", head)
    for side in (-1, 1):
        s.ball((side * 0.42, 2.12, -0.1), 0.16, "#4a2f7a", head)
        # Half closed, and quite sure that it is still night.
        eye(s, head, side, "#ffb01f", 0.42, 12, 0.8, 32)
        s.tube([on(side * 14, 21, 1.6), on(side * 32, 25, 1.66), on(side * 50, 18, 1.55)], [0.2, 0.25, 0.14], "#6646b8", head)
        s.tube([on(side * 45, 45, 1.4), (side * 1.55, -0.3, 1.6), (side * 1.5, -0.5, 2.35)], [0.36, 0.26, 0.0], horn, head)
        s.tube([(side * 1.4, -0.2, 0.2), (side * 2.1, -0.4, 0.6), (side * 2.5, -0.5, 0.2)], [0.35, 0.3, 0.0], "#c24d6d", head)
    # A nightcap.
    s.tube([(-1.2, 0.35, 1.05), (0, 0.8, 1.3), (1.2, 0.35, 1.05), (0, -0.7, 1.1), (-1.2, 0.35, 1.05)], [0.32] * 5, trim, head)
    s.tube([(0, 0, 1.2), (0.1, -0.1, 2.0), (0.9, 0.0, 2.6), (1.9, 0.2, 2.1)], [1.05, 0.8, 0.5, 0.2], "#c24d6d", head)
    s.ball((2.05, 0.25, 1.85), 0.36, trim, head)
    s.carve(0.1, turn=200)


def kal_se_kraken():
    """Every arm holds a different "from tomorrow". It takes a whole squad to pull them all off."""
    light()
    pick = scatter(13)
    skin, low, belly, sucker, glow, horn = "#1fa39a", "#0f6470", "#8ff0cf", "#ffd6b8", "#ffc13d", "#f6e3b4"
    s, me = Sculpt(), group((0, 0, 0), 172)
    s.ball((0, -0.3, 2.9), (2.15, 1.95, 2.25), skin, me)
    s.ball((0, -0.75, 4.3), (1.6, 1.5, 1.35), skin, me)
    s.ball((0, 0.55, 1.6), (1.75, 1.3, 1.1), skin, me)
    s.ball((0, 1.25, 1.55), (1.15, 0.7, 0.7), belly, me)
    for n in range(24):  # spots
        a, z = pick.uniform(100, 440), pick.uniform(2.4, 5.0)
        far = 1.95 if z < 3.6 else 1.6
        s.ball((math.cos(math.radians(a)) * far, -0.5 + math.sin(math.radians(a)) * far * 0.9, z), pick.uniform(0.18, 0.36), low, me)
    # A crown of coral, because it thinks that it rules the group chat.
    for x, height in ((-1.1, 0.8), (-0.4, 1.2), (0.4, 1.0), (1.1, 1.4)):
        s.tube([(x, -0.5, 5.2), (x * 1.15, -0.5, 5.4 + height * 0.6), (x * 1.3, -0.45, 5.4 + height)], [0.3, 0.24, 0.1], "#ff7a59", me)
        s.ball((x * 1.32, -0.45, 5.45 + height), 0.17, glow, me, kind="glow")
    for side in (-1, 1):
        s.ball((side * 0.95, 1.25, 2.95), (0.72, 0.5, 0.72), "#fff6d8", me)
        s.ball((side * 0.88, 1.66, 2.85), (0.36, 0.22, 0.42), glow, me, kind="glow")
        s.ball((side * 0.86, 1.86, 2.85), (0.13, 0.12, 0.32), "#10202c", me)
        s.tube([(side * 0.15, 1.75, 3.35), (side * 0.9, 1.72, 3.62), (side * 1.75, 1.2, 3.95)], [0.2, 0.3, 0.14], low, me)
        s.tube([(side * 0.5, 1.95, 1.75), (side * 0.55, 2.05, 1.3)], [0.17, 0.02], "#fffaf0", me)
    s.tube([(-0.95, 1.85, 1.8), (0, 2.02, 1.98), (0.95, 1.85, 1.8)], [0.13, 0.16, 0.13], "#4a1420", me)
    ways = [
        # Up high at the back, then wide, then low in front.
        [(1.3, -1.0, 1.3), (3.4, -1.3, 1.6), (4.5, -1.1, 3.4), (3.8, -0.8, 5.1), (3.0, -0.5, 4.6)],
        [(1.6, -0.2, 0.8), (3.6, 0.2, 0.2), (5.0, 0.6, 1.1), (4.7, 0.9, 2.6), (3.9, 1.0, 2.5)],
        [(1.4, 0.6, 0.4), (2.9, 1.6, -0.9), (4.4, 2.0, -0.9), (4.9, 2.1, 0.3), (4.1, 2.2, 0.6)],
        [(0.7, 1.0, 0.4), (1.3, 2.4, -1.1), (2.3, 3.1, -0.9), (2.2, 3.1, 0.3), (1.4, 3.0, 0.2)],
    ]
    for side in (-1, 1):
        for n, way in enumerate(ways):
            path = [(side * x, y, z + (0.35 if side < 0 and n % 2 else 0)) for x, y, z in way]
            s.tube(path, [0.85, 0.72, 0.56, 0.42, 0.22], skin, me)
            for (ax, ay, az), (bx, by, bz) in zip(path, path[1:]):
                for k in (0.25, 0.7):
                    x, y, z = ax + (bx - ax) * k, ay + (by - ay) * k, az + (bz - az) * k
                    s.ball((x, y + 0.55, z), 0.2, sucker, me)
            x, y, z = path[-1]
            if n == 0 and side > 0:  # an alarm clock
                s.tube([(x, y - 0.1, z), (x, y + 0.45, z)], [0.75, 0.75], "#ff5a4a", me)
                s.ball((x, y + 0.6, z), (0.56, 0.16, 0.56), "#fffaf0", me)
                s.tube([(x, y + 0.8, z), (x, y + 0.8, z + 0.42)], [0.07, 0.07], "#10202c", me)
                s.tube([(x, y + 0.8, z), (x + 0.3, y + 0.8, z)], [0.07, 0.07], "#10202c", me)
            elif n == 0:  # a calendar whose page never turns
                for h in range(5):
                    s.tube([(x - 0.65, y + 0.3, z - 0.6 + h * 0.3), (x + 0.65, y + 0.3, z - 0.6 + h * 0.3)], [0.17, 0.17], "#e0483a" if h == 4 else "#fff6e2", me)
                s.ball((x, y + 0.55, z - 0.1), (0.24, 0.1, 0.24), "#e0483a", me)
            elif n == 1 and side > 0:  # a pillow
                s.ball((x, y + 0.4, z), (0.95, 0.42, 0.62), "#fff1d6", me)
                for c in (-1, 1):
                    s.ball((x + c * 0.8, y + 0.4, z + 0.42), 0.22, "#5aa9e6", me)
                    s.ball((x + c * 0.8, y + 0.4, z - 0.42), 0.22, "#5aa9e6", me)
            elif n == 1:  # a phone
                s.tube([(x, y + 0.4, z - 0.5), (x, y + 0.4, z + 0.55)], [0.42, 0.42], "#1b2036", me)
                s.tube([(x, y + 0.62, z - 0.35), (x, y + 0.62, z + 0.4)], [0.28, 0.28], "#8fe3ff", me, kind="glow")
    s.carve(0.1, turn=172)
