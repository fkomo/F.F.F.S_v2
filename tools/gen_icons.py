"""Icons of the weapons and power-ups -> icons/large.png and icons/small.png (reimport them afterwards). With a file name as
argument it also draws a preview.

Each is a piece of hardware seen from above, its muzzle up, out of the same renderer and metals as the ships (hs.py): dark
steel, little paint, and light only where the thing is live. Drawn once on a field of 60 x 60 units and rendered for each
size on its own, since a small one needs fewer and thicker parts (a.big says which).
A new one: a function that lays its parts from back to front, an entry in DRAW, and its name in PICS in pixui.gd.
"""
import math
import os
import re
import sys

from PIL import Image

import hs

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SIZES = {"large": 64, "small": 30}  # px: the cards after a boss; the HUD and the cheat-wheel
hs.RAMPS["copper"] = ["#140805", "#34140b", "#5e2814", "#8c4322", "#b9653a", "#dc8f5e", "#f3bf94", "#ffe8d2"]
hs.RAMPS["void"] = ["#030208"] * 8
hs.RAMPS["pit"] = ["#05060c", "#080a13", "#0c0f1b", "#111524", "#171c2e", "#1f263b", "#2b344d", "#3d4966"]  # dark glass, the inside of things
hs.GLOWS["rift"] = ["#2a0a5a", "#6a24c8", "#a04bff", "#d3a6ff", "#f8f0ff"]
FIRE = ["5a1404", "9a2c06", "d9540e", "f58a1f", "ffbe4d", "ffe79a", "ffffff"]
ICE = ["0c3c66", "1670a8", "2ab0e8", "73e4ff", "c8f8ff", "ffffff"]
RED = ["6a0a14", "b81a26", "f0463c", "ff9a80", "fff0e4"]


class Art:
    """A stack of layers; the parts of one layer grow together, the next one lies on top and throws a shadow on it."""

    def __init__(self, n):
        self.n, self.k, self.big = n, n / 60.0, n > 45
        self.im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        self.c = None
        self.flush()

    def flush(self):
        if self.c:
            top = self.c.render()
            t, o = top.load(), self.im.load()
            for y in range(self.n):
                for x in range(self.n):
                    if o[x, y][3] and not t[x, y][3]:
                        for d, dim in ((1, 0.5), (2, 0.72)):
                            if x >= d and y >= d and t[x - d, y - d][3]:
                                r, g, b, al = o[x, y]
                                o[x, y] = (int(r * dim), int(g * dim), int(b * dim), al)
                                break
            self.im.alpha_composite(top)
        self.c = hs.Canvas(self.n, self.n)

    # --- parts: h is how high it stands, bevel how wide its edge is, both in units -------------------
    def poly(self, pts, mat, h=3.0, bevel=2.0, profile="bevel", solid=True):
        q = [(x * self.k - 0.5, y * self.k - 0.5) for x, y in pts]
        self.c.add("poly", q, mat, h * max(self.k, 0.7), max(1.0, bevel * self.k), profile, solid=solid)

    def box(self, x0, y0, x1, y1, mat, h=3.0, bevel=2.0, profile="bevel", solid=True):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat, h, bevel, profile, solid)

    def sym(self, left, mat, *a, **k):
        """Mirrored about the middle, from its left half, top to bottom."""
        self.poly([*left, *[(60 - x, y) for x, y in reversed(left)]], mat, *a, **k)

    def sym_at(self, x, right, *a, **k):
        """The same about x, from offsets."""
        self.poly([*[(x + u, y) for u, y in right], *[(x - u, y) for u, y in reversed(right)]], *a, **k)

    def disc(self, x, y, r, mat, h=3.0, bevel=2.0, profile="bevel", solid=True):
        self.poly([(x + r * math.cos(i * math.tau / 40), y + r * math.sin(i * math.tau / 40)) for i in range(40)], mat, h, bevel, profile, solid)

    def paint(self, x0, y0, x1, y1, mat):
        """Colour only, on what is there."""
        self.box(x0, y0, x1, y1, mat, 0, 1, "flat", False)

    def cut(self, x0, y0, x1, y1, depth=1.6):
        """A groove: at least one pixel wide."""
        x1, y1 = max(x1, x0 + 1.01 / self.k), max(y1, y0 + 1.01 / self.k)
        self.box(x0, y0, x1, y1, None, -depth, 1, "flat", False)

    def lamp(self, x0, y0, x1, y1, glow):
        self.box(x0, y0, x1, y1, glow, 0, 1, "flat", False)

    def eye(self, x, y, r, glow):
        self.disc(x, y, r, glow, 0, 1, "flat", False)

    def bolts(self, *at):
        if self.big:
            for x, y in at:
                self.c.bolt(x * self.k - 0.5, y * self.k - 0.5)

    def light(self, f, ramp, lo=0.0):
        """Fire, beams and sparks over everything so far: f(x, y) is 0 .. 1, from dark to white."""
        self.flush()
        o, m = self.im.load(), len(ramp)
        for y in range(self.n):
            for x in range(self.n):
                v = f((x + 0.5) / self.k, (y + 0.5) / self.k)
                if v > lo:
                    i = int(round(v * (m - 1) + (hs.BAYER[y % 4][x % 4] / 16 - 0.5) * 0.5))
                    o[x, y] = hs.hexc(ramp[max(0, min(m - 1, i))]) + (255,)

    def done(self):
        self.flush()
        return self.im


def around(x, y, turn):
    """A frame at x, y that looks along turn (degrees, 0 = up): (ahead, to the right) -> point."""
    c, s = math.cos(math.radians(turn - 90)), math.sin(math.radians(turn - 90))
    return lambda u, w: (x + u * c - w * s, y + u * s + w * c)


def jet(x, y, dx, dy, length, width):
    """Fire out of a muzzle at x, y."""
    def f(px, py):
        u = (px - x) * dx + (py - y) * dy
        w = abs((px - x) * dy - (py - y) * dx)
        if u < -0.5 or u > length:
            return 0.0
        k = u / length
        return 1.25 * (1 - k) ** 0.8 * (1 - (w / (width * (0.45 + 1.5 * k) * (1 - k) ** 0.6 + 0.4)) ** 2)
    return f


# --- the weapons ---------------------------------------------------------------------------------
def gun(a):
    a.box(43, 30, 50, 34, "gunmetal", 3, 2)  # the belt, up to the breech
    for i in range(5 if a.big else 3):
        h = 4.6 if a.big else 7
        a.box(44, 33.5 + i * h, 56, 33.5 + i * h + h - 1.7, "gold", 3, 2, "dome")
        a.paint(52, 33.5 + i * h, 56, 33.5 + i * h + h, "copper")
    a.flush()
    r = 4 if a.big else 3.2
    for x in (19, 41, 30):  # its barrels
        a.box(x - r, 2, x + r, 34, "steel" if x == 30 or not a.big else "gunmetal", 5, r, "dome")
        if a.big:
            a.box(x - 1.7, 2, x + 1.7, 4.6, "void", 0, 1, "flat", False)
            a.flush()
    for y in (9, 23) if a.big else (12,):
        a.box(13, y, 47, y + (4.5 if a.big else 6), "steel" if a.big else "gunmetal", 4, 2)
        a.bolts((16, y + 2), (44, y + 2))
    a.flush()
    a.sym([(17, 33), (12, 37), (12, 53), (17, 58)], "gunmetal", 5, 3)
    a.sym([(20, 37), (18, 39), (18, 46), (20, 48)], "steel", 2.5, 2)
    if a.big:
        for y in (39.8, 42, 44.2):
            a.cut(22, y, 38, y + 0.9)
        a.bolts((15, 38), (45, 38), (15, 54), (45, 54))
    a.lamp(23, 51, 37, 53.6, "ember")


def missile(a, x, y, r, length):
    """Nose at x, y; r half as wide as it is thick."""
    e = y + length
    for s in (-1, 1):
        a.poly([(x + s * r * 0.7, e - 17), (x + s * r * 2.45, e - 8), (x + s * r * 2.45, e - 1), (x + s * r * 0.7, e - 3)], "steel", 2, 1.3)
        a.poly([(x + s * r * 0.7, y + 15), (x + s * r * 1.95, y + 20.5), (x + s * r * 1.95, y + 23), (x + s * r * 0.7, y + 23)], "steel", 2, 1.3)
    a.box(x - r * 0.7, e - 3, x + r * 0.7, e + 1, "obsidian", 3, 3, "dome")
    a.flush()
    nose = [(x - r, y + 11), (x - r * 0.88, y + 7), (x - r * 0.55, y + 3), (x, y), (x + r * 0.55, y + 3), (x + r * 0.88, y + 7), (x + r, y + 11)]
    a.poly([*nose, (x + r, e - 2), (x - r, e - 2)], "white", 5, r, "dome")
    a.paint(x - r, y - 1, x + r, y + 6.4, "gunmetal")  # the seeker
    a.paint(x - r, y + 11, x + r, y + 13.4, "canary")
    a.paint(x - r, e - 17, x + r, e - 14.6, "crimson")
    if a.big:
        for q in (7.6, 25, length - 8):
            a.cut(x - r, y + q, x + r, y + q + 0.9, 1.2)
        a.box(x - 0.6, e - 13, x + 0.6, e - 3, "steel", 1.5, 1, "flat", False)  # the fin towards us
    a.flush()


def rocket(a):
    r = 4.3 if a.big else 4.6
    for x in (12.5, 47.5):
        missile(a, x, 11, r * 0.94, 42)
        a.light(jet(x, 53.5, 0, 1, 6, 2.2), FIRE, 0.1)
    missile(a, 30, 1, r * 1.12, 48)
    a.light(jet(30, 50, 0, 1, 10, 2.9), FIRE, 0.1)


def laser(a):
    a.sym([(13, 47), (9, 51), (9, 58)], "gunmetal", 5, 3)
    a.lamp(24, 52, 36, 55, "plasma")
    a.bolts((13, 55), (47, 55))
    a.flush()
    a.sym([(17, 32), (13, 36), (12, 49)], "steel", 5, 3)  # a block of cooling fins
    for i in range(3 if a.big else 2):
        a.cut(10, 36.4 + i * (4 if a.big else 6), 50, 37.8 + i * (4 if a.big else 6), 3.5)
    a.flush()
    a.sym([(25, 30), (23, 33), (23, 47), (25, 49)], "gunmetal", 4, 2)
    a.flush()
    for s in (-1, 1):  # the claws that hold the lens
        a.poly([(30 + s * 6, 34), (30 + s * 15, 34), (30 + s * 16.5, 24), (30 + s * 12.5, 14), (30 + s * 8, 14), (30 + s * 10, 24)], "steel", 4, 2.4)
    a.lamp(25, 26, 35, 30, "plasma")
    a.light(lambda x, y: max(1.25 - abs(x - 30) / 4.6 if y < 26 else 0.0, 1.35 - math.hypot((x - 30) * 0.75, (y - 25.5) * 1.5) / 7.5), ICE, 0.16)


def flamer(a):
    for s in (-1, 1):  # tanks
        x = 30 + s * 15.5
        a.box(x - 7.6, 28, x + 7.6, 57, "crimson", 7, 7.5, "dome")
        a.box(x - 7.6, 33, x + 7.6, 36, "gunmetal", 1, 1, "flat", False)
        a.box(x - 7.6, 49, x + 7.6, 52, "gunmetal", 1, 1, "flat", False)
        a.box(x - 2.4, 24.5, x + 2.4, 29, "steel", 3, 2)
        a.flush()
        a.poly([(x - 1.6, 24), (x + 1.6, 24), (30 + s * 5, 34), (30 + s * 5, 38)], "copper", 3, 1.6, "dome")  # and their pipes
    a.flush()
    a.box(24, 30, 36, 58, "gunmetal", 5, 3)
    a.lamp(27, 50, 33, 53.4, "ember")
    a.box(25.6, 38, 34.4, 46, "steel", 2, 2)
    a.flush()
    a.sym([(24.4, 22), (22.4, 26), (22.4, 33)], "steel", 5, 4, "dome")
    a.cut(22.4, 28.4, 37.6, 29.4)

    def fire(x, y):
        u = (24 - y) / 23.0
        if not 0 <= u <= 1:
            return 0.0
        sway = 1.7 * math.sin(u * 7.5) * u
        w = 3.6 + 7.2 * math.sin(min(1.0, u * 1.25) * math.pi * 0.62) - 8.6 * max(0.0, u - 0.42) + 1.5 * math.sin(u * 13 + (2.0 if x > 30 else 0.0))
        return max(0.0, 1.22 - 0.5 * u - (abs(x - 30 - sway) / max(w, 0.5)) ** 1.6 * 0.95)
    a.light(fire, FIRE, 0.1)


def railgun(a):
    a.box(26, 3, 34, 48, "violet", 0, 1, "flat")
    a.box(26, 3, 34, 48, "void", 0, 1, "flat")
    a.flush()
    for s in (-1, 1):  # the rails
        a.poly([(30 + s * 4, 1), (30 + s * 8, 1), (30 + s * 10.5, 5), (30 + s * 10.5, 48), (30 + s * 4, 48)], "steel", 5, 2.6)
    a.flush()
    for y in ((8, 19, 30) if a.big else (7, 21)):  # the coils round them
        for s in (-1, 1):
            a.poly([(30 + s * 7.5, y), (30 + s * 17, y), (30 + s * 19, y + 2), (30 + s * 19, y + 5), (30 + s * 17, y + 7), (30 + s * 7.5, y + 7)], "gunmetal", 5, 2.2)
            a.lamp(30 + min(s * 11, s * 16), y + 2.4, 30 + max(s * 11, s * 16), y + 4.6, "rift")
    a.flush()
    a.sym([(17, 40), (12, 44), (12, 54), (16, 58)], "gunmetal", 5, 3)
    a.sym([(22, 44), (22, 53)], "steel", 2.5, 2)
    a.lamp(26, 46, 34, 51, "rift")
    a.bolts((16, 46), (44, 46), (16, 54), (44, 54))
    beam = ["1c0a40", "4a18a0", "8a3cf0", "bd86ff", "ecd8ff", "ffffff"]
    a.light(lambda x, y: (1.15 - abs(x - 30) / 4.4) * (0.55 + 0.45 * min(1.0, (42 - y) / 26.0)) if y < 40 and abs(x - 30) < 4 else 0.0, beam, 0.1)


def bolt(points, r):
    def f(x, y):
        best = 9.0
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = x1 - x0, y1 - y0
            u = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - x0 - u * dx, y - y0 - u * dy))
        return 1.15 - best / r
    return f


def arc(a):
    a.sym([(14, 48), (10, 51), (10, 58)], "gunmetal", 5, 3)
    a.lamp(25, 52.4, 35, 55.2, "plasma")
    a.flush()
    for s in (-1, 1):  # the horns
        a.poly([(30 + s * 2, 48), (30 + s * 12, 48), (30 + s * 23.5, 34), (30 + s * 23.5, 14), (30 + s * 15, 14), (30 + s * 15, 29), (30 + s * 6, 38)], "steel", 5, 3.4)
    a.flush()
    a.box(20, 34.5, 40, 49.6, "copper", 5, 4)  # the winding between them
    for i in range(3 if a.big else 2):
        a.cut(18, 37.6 + i * (3.8 if a.big else 5.4), 42, 38.6 + i * (3.8 if a.big else 5.4), 3)
    a.flush()
    for s in (-1, 1):
        a.disc(30 + s * 19.4, 12, 8, "steel", 7, 7, "dome")
    a.light(bolt([(15.5, 12), (20, 16.5), (24, 7), (29, 17), (34, 7.5), (39, 16), (44.5, 12)], 3.0 if a.big else 3.8), ICE, 0.14)
    if a.big:
        a.light(bolt([(29, 17), (27, 22), (31, 25), (29, 30)], 1.9), ICE, 0.3)


def flak(a):
    for x in (18.5, 41.5):  # two short, fat barrels
        a.box(x - 6.4, 10, x + 6.4, 42, "steel", 7, 6.4, "dome")
        for y in (24, 28.4, 32.8) if a.big else (27,):
            a.cut(x - 7, y, x + 7, y + 1.4, 2.4)
        a.flush()
        a.sym_at(x, [(6, 2), (9, 5), (9, 14), (6, 18)], "gunmetal", 6, 4)
        for y in (6, 11):  # the slots of its brake
            a.box(x - 6, y, x + 6, y + 2.6, "pit", -3, 1, "flat", False)
        a.box(x - 1.6, 2, x + 1.6, 18, "gunmetal", 1.5, 1, "flat", False)
        a.flush()
    a.sym([(11, 36), (5, 41), (5, 53), (11, 58)], "gunmetal", 6, 3.4)
    a.bolts((10, 42), (50, 42), (10, 53), (50, 53))
    a.flush()
    a.sym([(20, 37), (17, 40), (17, 51), (20, 54)], "steel", 4, 2.6)
    a.lamp(24, 44, 36, 48, "ember")


def gravity(a):
    for k in range(3):
        f = around(30, 31, k * 120)
        a.poly([f(29, -8), f(29, 8), f(15, 5), f(15, -5)], "gunmetal", 6, 3.4)
    a.flush()
    a.disc(30, 31, 22, "steel", 5, 3.4, "dome")
    a.disc(30, 31, 16, "void", 0, 1, "flat")
    a.flush()

    def well(x, y):
        dx, dy = x - 30, y - 31
        d, t = math.hypot(dx, dy), math.atan2(dy, dx)
        if d > 15.6 or d < 5:
            return 0.0
        arm = 0.5 + 0.5 * math.cos(2 * t + d * 0.62)
        return max(1.5 - (d - 5) / 2.6, 0.85 * arm * (1 - (d - 5) / 11.5) + 0.14)
    a.light(well, ["12062a", "2c0f66", "5a22b8", "9546f0", "cf9bff", "ffffff"], 0.0)
    for k in range(3):  # what holds it
        f = around(30, 31, k * 120)
        a.poly([f(26, -4), f(26, 4), f(12, 1.7), f(12, -1.7)], "steel", 5, 2.4)
        p, q = f(22.5, -1.6), f(22.5, 1.6)
        a.eye((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 1.8, "rift")


def broadside(a):
    for y in ((9.5, 25, 40.5) if a.big else (9, 34)):
        h = 10 if a.big else 14
        for s in (-1, 1):
            a.box(30 + min(s * 8, s * 25), y + h * 0.16, 30 + max(s * 8, s * 25), y + h * 0.84, "steel", 6, 3.4, "dome")
            a.flush()
            a.box(30 + min(s * 21, s * 27), y, 30 + max(s * 21, s * 27), y + h, "gunmetal", 5, 2.4)
            a.box(30 + min(s * 27, s * 29), y + h * 0.24, 30 + max(s * 27, s * 29), y + h * 0.76, "ember", 0, 1, "flat")
            a.flush()
    a.sym([(30, 0.6), (21, 9), (17, 18), (17, 50), (23, 59.4)], "gunmetal", 6, 4)  # the spine they are on
    a.flush()
    a.sym([(26.4, 13), (24, 17), (24, 47), (26.4, 51)], "steel", 3, 2.2)
    for y in ((16, 30.4, 44.4) if a.big else (17, 39)):
        a.lamp(27, y, 33, y + 3.2, "ember")


def tailgun(a):
    a.sym([(20, 0.6), (15, 5), (2, 11), (2, 20), (17, 25), (20, 30)], "gunmetal", 5, 3.4)  # the end of the hull, with its tail
    a.box(27.6, 0.6, 32.4, 10, "crimson", 3, 1.8)
    a.lamp(5, 14.4, 11, 17, "ember")
    a.lamp(49, 14.4, 55, 17, "ember")
    a.bolts((17, 9), (43, 9))
    a.flush()
    for x in (26, 34):  # it looks back: its barrels point down
        a.box(x - 3.2, 26, x + 3.2, 53, "steel", 5, 3.2, "dome")
    a.flush()
    a.sym([(23, 40), (21, 42), (21, 45), (23, 47)], "gunmetal", 5, 2.4)
    a.flush()
    a.disc(30, 23, 14.6, "steel", 5, 3)
    a.disc(30, 23, 10.4, "pit", -3, 1, "flat")
    a.disc(30, 23, 9.4, "glass", 6, 9, "dome")
    a.flush()
    a.box(28.9, 13, 31.1, 33, "steel", 2, 1)  # the frame of its dome
    a.box(20, 22, 40, 24.2, "steel", 2, 1)
    for x in (26, 34):
        a.light(jet(x, 53, 0, 1, 7, 2.6), FIRE, 0.1)


def mines(a):
    for k in range(8):
        f = around(30, 30, k * 45)
        a.poly([f(15, -2.2), f(15, 2.2), f(24, 2.2), f(24, -2.2)], "steel", 3, 2, "dome")
        a.poly([f(22.6, -3.6), f(22.6, 3.6), f(28.6, 2.2), f(28.6, -2.2)], "crimson", 4, 2.4)
    a.flush()
    a.disc(30, 30, 19.6, "gunmetal", 10, 17, "dome")
    if a.big:
        for k in range(8):
            f = around(30, 30, k * 45 + 22.5)
            p = f(15.6, 0)
            a.c.groove([tuple(v * a.k - 0.5 for v in f(11, 0)), tuple(v * a.k - 0.5 for v in f(19, 0))], 1.3)
    a.flush()
    a.disc(30, 30, 10.4, "steel", 3, 2.2)
    a.disc(30, 30, 7, "void", 0, 1, "flat")
    a.light(lambda x, y: 1.35 - math.hypot(x - 29.6, y - 29.6) / 5.0 if math.hypot(x - 30, y - 30) < 5.6 else 0.0, RED, 0.0)


def nova(a):
    n = 8 if a.big else 6
    a.disc(30, 30, 25.5, "void", 0, 1, "flat")
    a.light(lambda x, y: 0.95 - math.hypot(x - 30, y - 30) / 38.0 if math.hypot(x - 30, y - 30) < 25.5 else 0.0, ICE, 0.0)
    for k in range(n):  # plates that let the wave out between them
        f = around(30, 30, (k + 0.5) * 360 / n)
        w = math.tan(math.pi / n)
        g = 1.5 if a.big else 2.2
        a.poly([f(11, -11 * w + g), f(11, 11 * w - g), f(23, 23 * w - g), f(28.6, 23 * w - g - 4), f(28.6, -23 * w + g + 4), f(23, -23 * w + g)], "gunmetal", 5, 2.6)
        a.poly([f(16.5, -3), f(16.5, 3), f(24, 4), f(24, -4)], "steel", 2.5, 1.8)
    a.flush()
    a.disc(30, 30, 10.6, "steel", 4, 2.6)
    a.light(lambda x, y: 1.5 - math.hypot(x - 30, y - 30) / 7.4 if math.hypot(x - 30, y - 30) < 7.4 else 0.0, ICE, 0.0)


def drones(a):
    for s in (-1, 1):  # arms and pods
        a.poly([(30 + s * 8, 21), (30 + s * 22, 17), (30 + s * 22, 26), (30 + s * 8, 30)], "steel", 4, 2.4)
        a.poly([(30 + s * 8, 33), (30 + s * 22, 29), (30 + s * 22, 35), (30 + s * 8, 41)], "steel", 4, 2.4)
        a.flush()
        a.poly([(30 + s * 17, 17), (30 + s * 21, 12), (30 + s * 26, 14), (30 + s * 28.5, 21), (30 + s * 28.5, 34), (30 + s * 24, 42), (30 + s * 18, 38)], "gunmetal", 5, 3)
        a.lamp(30 + min(s * 21, s * 25), 34, 30 + max(s * 21, s * 25), 37.4, "plasma")
        a.box(30 + s * 5 - 1.8, 3, 30 + s * 5 + 1.8, 20, "steel", 4, 2, "dome")
    a.flush()
    a.sym([(24, 12), (17, 21), (17, 38), (23, 49), (26, 52)], "gunmetal", 6, 4)
    a.sym([(26, 52), (25, 55)], "obsidian", 3, 2)
    a.flush()
    a.disc(30, 29, 9.6, "steel", 4, 2.4)
    a.disc(30, 29, 6.8, "void", 0, 1, "flat")
    a.light(lambda x, y: 1.3 - math.hypot(x - 29.2, y - 28.2) / 7.0 if math.hypot(x - 30, y - 29) < 5.8 else 0.0, ICE, 0.0)
    a.light(jet(30, 54, 0, 1, 6, 3.0), ICE, 0.12)
    if a.big:
        for x in (22.6, 37.4):
            a.box(x - 1, 40, x + 1, 44, "ember", 0, 1, "flat")


def gamble(a):
    """A sealed case: what is in it, nobody knows."""
    a.sym([(10, 4), (4, 10), (4, 50), (10, 56)], "gunmetal", 6, 3)
    for x in (13, 47):
        a.box(x - 3, 4, x + 3, 56, "steel", 3, 2)
    a.flush()
    a.sym([(19, 9), (16, 12), (16, 48), (19, 51)], "pit", 3, 2)
    a.bolts((13, 8), (47, 8), (13, 52), (47, 52), (13, 30), (47, 30))
    q = [(22, 22), (22, 18.5), (25.5, 15), (34.5, 15), (38, 18.5), (38, 24.5), (30, 30.5), (30, 36)]

    def mark(x, y):
        d = bolt(q, 1.0)(x, y) - 1.15  # minus the distance to its line
        return max(1.5 + d / 2.3, 1.5 - max(abs(x - 30), abs(y - 43.4)) / 2.3)
    a.light(mark, ["2a0a5a", "6a24c8", "a04bff", "c890ff", "f0dcff"], 0.06)


# --- the power-ups -------------------------------------------------------------------------------
def pointer(a):
    a.disc(30, 30, 21, "steel", 5, 3, "dome")
    a.c.erase("ellipse", tuple(v * a.k - 0.5 for v in (15, 15, 45, 45)))
    for k in range(4):
        f = around(30, 30, k * 90)
        a.poly([f(29, -3.4), f(29, 3.4), f(11, 1.8), f(11, -1.8)], "gunmetal", 5, 2.4)
        a.poly([f(17, -0.9), f(17, 0.9), f(12, 0.9), f(12, -0.9)], "red", 0, 1, "flat", False)
    a.light(lambda x, y: 1.4 - math.hypot(x - 30, y - 30) / 5.0, RED, 0.15)


def invulnerable(a):
    a.sym([(30, 1), (22, 6), (7, 8), (7, 30), (13, 46), (30, 59)], "steel", 5, 3)
    a.flush()
    a.sym([(30, 8), (23, 12), (13, 14), (13, 30), (18, 42), (30, 51)], "gold", 8, 15, "ridge")
    a.bolts((10, 12), (50, 12), (10, 28), (50, 28))


def slow_time(a):
    for k in range(4):
        f = around(30, 30, k * 90 + 45)
        a.poly([f(28.6, -4), f(28.6, 4), f(20, 4), f(20, -4)], "gunmetal", 4, 2)
    a.flush()
    a.disc(30, 30, 25, "steel", 5, 3.4, "dome")
    a.disc(30, 30, 18.4, "pit", -3, 1, "flat")
    a.flush()

    def dial(x, y):
        dx, dy = x - 30, y - 30
        d = math.hypot(dx, dy)
        ticks = 0.62 if 14 < d < 17.4 and min(abs(dx), abs(dy)) < 1.5 else 0.0
        return max(ticks, 1.5 - max(0.0, abs(dx)) / 2.0 if -14 < dy < 1.5 else 0.0, 1.5 - abs(dy) / 2.0 if -1.5 < dx < 10.5 else 0.0)
    a.light(dial, ICE, 0.35)


def magnet(a):
    def u(r0, r1, top):
        arcs = [(30 + r1 * math.cos(t), 34 + r1 * math.sin(t)) for t in [math.pi * i / 20 for i in range(21)]]
        back = [(30 + r0 * math.cos(t), 34 + r0 * math.sin(t)) for t in [math.pi * i / 20 for i in range(20, -1, -1)]]
        return [(30 + r1, top), *arcs, (30 - r1, top), (30 - r0, top), *back, (30 + r0, top)]
    a.poly(u(10, 24, 10), "violet", 6, 5, "dome")
    a.box(4, 10, 21, 18, "steel", 2, 2, "flat", False)
    a.box(39, 10, 56, 18, "steel", 2, 2, "flat", False)
    if a.big:
        a.flush()
    for y in ((24, 29.4, 34.8) if a.big else (24, 32)):  # its windings
        for x in (13, 47):
            a.box(x - 8.4, y, x + 8.4, y + 3.6, "copper", 4, 2, "dome")
    a.light(bolt([(14, 6), (20, 3), (25, 8), (32, 2.6), (38, 7.6), (46, 5)], 2.2 if a.big else 3), ["2a0a5a", "6a24c8", "a04bff", "d3a6ff", "ffffff"], 0.2)


def reflector(a):
    a.box(25, 38, 35, 58, "gunmetal", 5, 2.6)
    a.flush()
    dish = [(30 + r * math.cos(t), 74 + r * math.sin(t)) for r, turn in ((40, 1), (31, -1)) for t in [math.pi * (1.25 + 0.5 * (i if turn > 0 else 20 - i) / 20) for i in range(21)]]
    a.poly(dish, "steel", 5, 2.6)
    a.flush()
    dish = [(30 + r * math.cos(t), 74 + r * math.sin(t)) for r, turn in ((39, 1), (35.6, -1)) for t in [math.pi * (1.27 + 0.46 * (i if turn > 0 else 20 - i) / 20) for i in range(21)]]
    a.poly(dish, "glass", 3, 3, "dome")
    a.light(bolt([(6, 3), (29, 33)], 3.0), RED, 0.2)
    a.light(bolt([(31, 33), (54, 3)], 3.0), ICE, 0.2)
    a.light(lambda x, y: 1.5 - math.hypot(x - 30, y - 34) / 4.6, ICE, 0.3)


DRAW = {"Gun": gun, "Rocket": rocket, "Laser": laser, "Flamer": flamer, "Railgun": railgun, "Arc": arc, "Flak": flak, "Gravity": gravity,
        "Broadside": broadside, "Tailgun": tailgun, "Mines": mines, "Nova": nova, "Drones": drones, "gamble": gamble,
        "POINTER": pointer, "INVULNERABLE": invulnerable, "SLOW TIME": slow_time, "MAGNET": magnet, "REFLECTOR": reflector}


def render(name, n):
    a = Art(n)
    DRAW[name](a)
    return a.done()


def sheet(n):
    """One row of icons, in the order of PICS in pixui.gd."""
    names = re.findall(r'"([^"]+)"', re.search(r"const PICS := \[(.*?)\]", open(os.path.join(REPO, "pixui.gd"), encoding="utf-8").read(), re.S).group(1))
    im = Image.new("RGBA", (n * len(names), n), (0, 0, 0, 0))
    for i, name in enumerate(names):
        im.paste(render(name, n), (i * n, 0))
    return im


def preview(path):
    """All icons as big as on a 1920 x 1080 screen, times 1.5: large, and small under it."""
    cols, w = 7, 64 * 3 + 12
    im = Image.new("RGB", (cols * w + 12, -(-len(DRAW) // cols) * (w + 30 * 3 + 6) + 12), (12, 14, 24))
    for i, name in enumerate(DRAW):
        x, y = 12 + i % cols * w, 12 + i // cols * (w + 30 * 3 + 6)
        for n, oy in ((64, 0), (30, 64 * 3 + 6)):
            big = render(name, n).resize((n * 3, n * 3), Image.NEAREST)
            im.paste(big, (x, y + oy), big)
    im.save(path)


if __name__ == "__main__":
    for part, px in SIZES.items():
        sheet(px).save(os.path.join(REPO, "icons", part + ".png"), optimize=True)
    if len(sys.argv) > 1:
        preview(sys.argv[1])
