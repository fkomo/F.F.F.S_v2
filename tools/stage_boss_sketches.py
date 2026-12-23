"""Boss ideas, one per stage: each drawn in the hard-surface style (tools/hs.py) over its stage, in the middle of its
attack, with its part map and two steps of being shot apart.
run: python tools/stage_boss_sketches.py [stage ...] -> docs/todo/sketches/boss_<stage>.png; without names all of them
and the overview, boss_ideas.png. The ideas are in docs/todo/bosses.md. Sketches only: nothing here is used by the game."""
import colorsys
import math
import os
import random
import sys
from multiprocessing import Pool

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import hs
from gen_ships import arc_poly, box, pol

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(REPO, "docs", "todo", "sketches")
SW, SH = 960, 540  # the game's screen
INK, PAPER, DIM = (14, 16, 26), (240, 236, 220), (150, 160, 178)
SHOT = (255, 77, 109)  # enemy fire


class Cv(hs.Canvas):
    """hs.Canvas for big sprites: works only inside each shape's bounds, with part shapes assigned last."""

    def __init__(self, w=560, h=250):
        super().__init__(w, h)
        self.c = (w - 1) / 2
        self.post, self.guns = [], []

    def _crop(self, kind, g, width):
        im = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(im)
        if kind == "poly":
            d.polygon(g, fill=255)
        elif kind == "ellipse":
            d.ellipse(g, fill=255)
        elif kind == "rect":
            d.rectangle(g, fill=255)
        elif kind == "line":
            d.line(g, fill=255, width=width)
        elif kind == "ring":
            d.ellipse(g, outline=255, width=width)
        bb = im.getbbox()
        if not bb:
            return 0, 0, []
        px = im.load()
        return bb[0], bb[1], [[px[x, y] > 0 for x in range(bb[0], bb[2])] for y in range(bb[1], bb[3])]

    def add(self, kind, g, mat=None, h=2.0, bevel=2.0, profile="bevel", solid=True, part=None, width=1, mirror=False):
        for k, geom in enumerate([g] + ([self._mirror(kind, g)] if mirror else [])):
            x0, y0, m = self._crop(kind, geom, width)
            if not m:
                continue
            big = (self.w, self.h)
            self.w, self.h = len(m[0]), len(m)
            d = self._dist(m)
            self.w, self.h = big
            for j, row in enumerate(m):
                for i, on in enumerate(row):
                    x, y = x0 + i, y0 + j
                    if not on or (not solid and not self.S[y][x]):
                        continue
                    t = d[j][i]
                    u = min(t / bevel, 1.0)
                    p = {"bevel": u, "dome": math.sqrt(1 - (1 - u) ** 2), "ridge": t / bevel}.get(profile, 1.0)
                    self.H[y][x] += h * p
                    self.S[y][x] = True
                    if mat:
                        self.M[y][x] = mat
            if part:
                self.post.append((kind, geom, part[k] if isinstance(part, list) else part, width))

    def paint(self, kind, g, mat, mirror=False, width=1):
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            x0, y0, m = self._crop(kind, geom, width)
            for j, row in enumerate(m):
                for i, on in enumerate(row):
                    if on and self.S[y0 + j][x0 + i]:
                        self.M[y0 + j][x0 + i] = mat

    def pair(self, name, **p):
        """The left and the right one of a mirrored part; a parent ending in _ is that side's."""
        out = []
        for s in "lr":
            q = dict(p)
            if q.get("parent", "").endswith("_"):
                q["parent"] += s
            out.append(self.part(name + "_" + s, **q))
        return out

    def glow(self, kind, g, mat, mirror=False, width=1, part=None):
        self.add(kind, g, mat, 0.4, 1, "flat", False, part, width, mirror)

    def gun(self, x, y, length=14, part=None, mirror=False, r=7, mat="steel", twin=True):
        self.add("ellipse", box(x, y, r + 1.5), "obsidian", 1, 1, "flat", True, part, 1, mirror)
        self.add("ellipse", box(x, y, r), mat, 4, r * .6, "dome", False, None, 1, mirror)
        for dx in ((-3, 3) if twin else (0,)):
            self.add("line", [(x + dx, y), (x + dx, y + length)], "gunmetal", 5, 1, "flat", True, part, 3, mirror)
            self.guns += [(x + dx, y + length)] + ([(self.w - 1 - x - dx, y + length)] if mirror else [])

    def tank(self, x, y, rx, ry, mat, part, mirror=False):
        self.add("ellipse", box(x, y, rx + 3, ry + 3), "obsidian", 1, 1, "flat", True, part, 1, mirror)
        self.add("ellipse", box(x, y, rx, ry), mat, 1, 2, "dome", False, None, 1, mirror)
        for k in (-1, 1):
            q = [(x + k * rx * .4, y - ry), (x + k * rx * .4, y + ry)] if rx >= ry else [(x - rx, y + k * ry * .4), (x + rx, y + k * ry * .4)]
            self.paint("line", q, "obsidian", mirror, 2)

    def done(self):
        for kind, g, p, width in self.post:
            x0, y0, m = self._crop(kind, g, width)
            for j, row in enumerate(m):
                for i, on in enumerate(row):
                    if on and self.S[y0 + j][x0 + i]:
                        self.P[y0 + j][x0 + i] = p
        return self


def curve(pts, n):
    """n + 1 points evenly along a smooth line through pts."""
    q, fine = [pts[0]] + list(pts) + [pts[-1]], []
    for i in range(1, len(q) - 2):
        for k in range(24):
            t = k / 24
            fine.append(tuple(.5 * (2 * q[i][a] + (q[i + 1][a] - q[i - 1][a]) * t + (2 * q[i - 1][a] - 5 * q[i][a] + 4 * q[i + 1][a] - q[i + 2][a]) * t * t
                                    + (3 * q[i][a] - q[i - 1][a] - 3 * q[i + 1][a] + q[i + 2][a]) * t ** 3) for a in (0, 1)))
    fine.append(pts[-1])
    far = [0]
    for a, b in zip(fine, fine[1:]):
        far.append(far[-1] + math.dist(a, b))
    return [fine[min(range(len(fine)), key=lambda j: abs(far[j] - far[-1] * k / n))] for k in range(n + 1)]


# --- the bosses (front = bottom) -------------------------------------------------------------------
def kraken():
    c = Cv(560, 300)
    C = c.c
    c.part("mantle")
    beak = c.part("beak", parent="mantle", critical=.4)
    ink = c.pair("ink", parent="mantle", explosive=18) + c.pair("ink2", parent="mantle", explosive=16)
    paths = [[(C - 62, 100), (C - 130, 62), (C - 205, 70), (C - 258, 125), (C - 246, 190), (C - 262, 232)],
             [(C - 52, 128), (C - 112, 132), (C - 168, 168), (C - 160, 226), (C - 196, 276)],
             [(C - 26, 146), (C - 52, 178), (C - 98, 208), (C - 84, 254), (C - 46, 288)]]
    for t, pts in enumerate(paths):
        q, n = curve(pts, 44), 44
        seg = [c.pair("arm%d_%d" % (t, k), parent="mantle" if k == 0 else "arm%d_%d_" % (t, k - 1), lift=.04) for k in range(4)]
        for k, (x, y) in enumerate(q):  # rings of armour from root to tip
            r = 17 - 12.5 * k / n
            p = seg[min(3, k * 4 // n)]
            c.add("ellipse", box(x, y, r), "crimson" if k % 4 else "obsidian", .5 if k else 3, r * .8, "dome", True, p, 1, True)
        for k in range(2, n, 4):
            x, y = q[k]
            c.glow("ellipse", box(x, y, 2.4 - k / n), "ember", True)
        x, y = q[-1]
        c.add("poly", [(x - 6, y - 4), (x + 6, y - 4), (x, y + 11)], "ivory", 4, 3, "ridge", True, seg[3], 1, True)
        c.guns += [(x, y + 8), (c.w - 1 - x, y + 8)]
    c.add("poly", [(C, 0), (C - 44, 22), (C - 88, 62), (C - 82, 110), (C - 44, 150), (C + 44, 150), (C + 82, 110), (C + 88, 62), (C + 44, 22)], "crimson", 9, 26, "dome")
    pl = c.part("crown", parent="mantle", armor=5)
    for k in range(4):  # armoured crown down the back
        y = 16 + k * 22
        w = 14 + k * 5
        c.add("poly", [(C, y - 6), (C - w, y + 8), (C - w + 6, y + 20), (C, y + 14), (C + w - 6, y + 20), (C + w, y + 8)], "ivory", 3, 3, "bevel", True, pl)
    c.tank(C - 56, 62, 12, 15, "ember", ink[:2], True)
    c.tank(C - 60, 104, 9, 9, "ember", ink[2:], True)
    c.add("ellipse", box(C - 28, 122, 13, 9), "obsidian", 1, 1, "flat", False, None, 1, True)
    c.glow("ellipse", box(C - 28, 123, 10, 6), "acid", True)
    c.paint("line", [(C - 28, 116), (C - 28, 130)], "obsidian", True, 3)
    c.add("ellipse", box(C, 150, 19, 15), "obsidian", 2, 3, "bevel", True, beak)
    c.glow("ellipse", box(C, 150, 9, 7), "red")
    c.add("poly", [(C - 18, 146), (C - 3, 156), (C - 6, 174), (C - 16, 162)], "ivory", 4, 4, "ridge", True, beak, 1, True)
    return c.done()


def harvester():
    c = Cv(560, 250)
    C = c.c
    c.part("frame")
    cab = c.part("cab", parent="frame", critical=.5)
    arm = c.pair("arm", parent="frame", lift=.3)
    whl = c.pair("wheel", parent="arm_")
    hub = c.pair("hub", parent="wheel_", armor=5)
    drum = c.pair("drum", parent="frame")
    fur = c.pair("furnace", parent="frame", explosive=20)
    fuel = c.pair("fuel", parent="arm_", explosive=14)
    stk = c.pair("stack", parent="frame", thrust=.5)
    for x in (C - 26, C - 50):
        c.add("rect", box(x, 22, 8, 22), "gunmetal", 4, 5, "dome", True, stk, 1, True)
        c.glow("rect", box(x, 3, 5, 2), "ember", True)
    c.add("poly", [(C - 80, 64), (74, 74), (52, 100), (52, 128), (74, 140), (C - 80, 124)], "gold", 4, 6, "bevel", True, arm, 1, True)
    for x in range(100, 200, 16):
        c.paint("poly", [(x, 68), (x + 8, 68), (x - 2, 86), (x - 10, 86)], "obsidian", True)
        c.groove([(x, 92), (x, 132)], 1, 1, True)
    c.add("poly", [(C - 84, 36), (C - 98, 70), (C - 92, 150), (C - 62, 176), (C + 62, 176), (C + 92, 150), (C + 98, 70), (C + 84, 36)], "gunmetal", 5, 9)
    c.add("poly", [(C - 66, 44), (C - 78, 72), (C - 74, 104), (C + 74, 104), (C + 78, 72), (C + 66, 44)], "gold", 3, 5, "bevel", False)
    for y in range(54, 100, 8):
        c.groove([(C - 30, y), (C + 30, y)], 1.4, 2)
    c.tank(C - 56, 76, 11, 18, "ember", fur, True)
    c.tank(162, 108, 13, 9, "ember", fuel, True)
    c.add("rect", (C - 30, 112, C + 30, 178), "obsidian", -2, 2, "bevel", False)  # throat with its conveyor
    for k in range(6):
        c.add("line", [(C - 26, 116 + k * 11), (C, 122 + k * 11), (C + 26, 116 + k * 11)], "ember" if k < 3 else "steel", 1.4, 1, "flat", False, None, 3)
    for k in range(9):  # toothed drum along the front
        x = C - 116 + k * 12
        c.add("rect", box(x, 190, 6, 15), "steel" if k % 2 else "gunmetal", 5, 6, "dome", True, drum, 1, True)
        c.add("poly", [(x - 5, 202), (x + 5, 202), (x, 216)], "ivory", 4, 3, "ridge", True, drum, 1, True)
    c.add("rect", (C - 122, 172, C - 12, 178), "gunmetal", 3, 2, "bevel", True, None, 1, True)
    wx, wy = 72, 136
    for k in range(14):  # the great saw wheels
        a = k * 360 / 14
        c.add("poly", [pol(wx, wy, 52, a - 12), pol(wx, wy, 70, a + 5), pol(wx, wy, 52, a + 12)], "steel", 4, 4, "ridge", True, whl, 1, True)
    c.add("ellipse", box(wx, wy, 56), "gunmetal", 5, 6, "bevel", True, whl, 1, True)
    c.add("ellipse", box(wx, wy, 43), "obsidian", -3, 2, "bevel", False, None, 1, True)
    for k in range(6):
        c.add("line", [(wx, wy), pol(wx, wy, 43, k * 60 + 15)], "gold", 4, 1, "flat", False, None, 7, True)
    c.add("ellipse", box(wx, wy, 19), "steel", 5, 6, "dome", True, hub, 1, True)
    c.glow("ellipse", box(wx, wy, 6), "red", True)
    c.add("poly", [(C - 24, 128), (C + 24, 128), (C + 18, 154), (C - 18, 154)], "crimson", 6, 5, "bevel", True, cab)
    c.add("rect", (C - 15, 140, C + 15, 150), "glass", 2, 3, "dome", False)
    c.gun(C - 78, 146, 20, c.pair("turret", parent="frame"), True, 8)
    c.gun(150, 132, 14, c.pair("gun", parent="arm_"), True, 6)
    return c.done()


def thunderhead():
    c = Cv(560, 260)
    C = c.c
    c.part("keel")
    gon = c.part("gondola", parent="keel", critical=.5)
    mid = c.part("cell_mid", parent="keel", lift=.3, explosive=26)
    a, b = c.pair("cell_in", parent="keel", lift=.2, explosive=22), c.pair("cell_out", parent="cell_in_", lift=.15, explosive=18)
    ci, co = c.pair("coil_in", parent="keel"), c.pair("coil_out", parent="cell_in_")
    c.add("poly", [(C, 6), (C - 120, 26), (C - 250, 74), (C - 252, 92), (C - 120, 54), (C, 40), (C + 120, 54), (C + 252, 92), (C + 250, 74), (C + 120, 26)], "gunmetal", 3, 5)
    for x, y, rx, ry, p in ((C - 230, 112, 44, 52, b), (C - 134, 100, 58, 68, a), (C, 94, 84, 86, mid)):
        mir = x != C
        c.add("ellipse", box(x, y, rx, ry), "ivory", 14, rx * .95, "dome", True, p, 1, mir)
        for k in (-.72, -.38, .38, .72):  # ribs of the gas cell
            pts = [(x + rx * k * math.cos(t), y + ry * math.sin(t)) for t in [math.pi * (j / 12 - .5) for j in range(13)]]
            c.add("line", pts, "gold", 1.4, 1, "flat", False, None, 2, mir)
        c.add("ellipse", box(x, y, rx * .3, ry * .42), "obsidian", 1, 1, "flat", False, None, 1, mir)
        c.glow("ellipse", box(x, y, rx * .22, ry * .34), "plasma", mir)
        for k in (-1, 0, 1):
            c.paint("line", [(x - rx * .3, y + k * ry * .17), (x + rx * .3, y + k * ry * .17)], "obsidian", mir, 2)
        c.paint("poly", [(x - rx, y - ry * .62), (x + rx, y - ry * .62), (x + rx, y - ry * .48), (x - rx, y - ry * .48)], "violet", mir)
    for x, y, p in ((C - 186, 104, co), (C - 72, 116, ci)):  # storm coils between the cells
        c.add("rect", (x - 6, y - 60, x + 6, y + 92), "gunmetal", 7, 4, "bevel", True, p, 1, True)
        for k in range(6):
            c.add("rect", box(x, y + 18 + k * 11, 14 - k, 3), "gold", 5, 2, "bevel", True, p, 1, True)
        c.add("ellipse", box(x, y + 96, 12), "obsidian", 5, 5, "dome", True, p, 1, True)
        c.glow("ellipse", box(x, y + 96, 7), "plasma", True)
        c.guns += [(x, y + 104), (c.w - 1 - x, y + 104)]
    c.add("poly", [(C - 34, 164), (C + 34, 164), (C + 42, 196), (C + 20, 232), (C - 20, 232), (C - 42, 196)], "steel", 7, 8, "bevel", True, gon)
    c.add("poly", [(C - 14, 204), (C + 14, 204), (C + 9, 226), (C - 9, 226)], "glass", 3, 5, "dome", False)
    c.paint("line", [(C - 36, 184), (C + 36, 184)], "violet", False, 5)
    c.gun(C - 34, 200, 16, c.pair("turret", parent="gondola"), True, 6)
    return c.done()


def helios():
    c = Cv(560, 270)
    C, cy = c.c, 92
    c.part("hub")
    eye = c.part("lens", parent="hub", critical=.4)
    fuel = c.pair("tank", parent="hub", explosive=16)
    for k, (ang, r1, half) in enumerate(((-13, 272, 33), (17, 270, 35), (48, 222, 34))):
        sail = c.pair("sail_%d" % k, parent="hub", lift=1 / 6, glass=[0, 1])
        node = c.pair("tip_%d" % k, parent="sail_%d_" % k, thrust=1 / 6)
        u = (-math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        v = (-u[1], u[0])

        def at(d, s):
            return C + u[0] * d + v[0] * s, cy + u[1] * d + v[1] * s
        c.add("line", [at(40, 0), at(r1 - 6, 0)], "gold", 4, 2, "bevel", True, sail, 7, True)
        c.add("poly", [at(84, -12), at(r1 - 12, -half), at(r1 - 4, 0), at(r1 - 12, half), at(84, 12)], "gold", 3, 3, "bevel", True, sail, 1, True)
        for j in range(5):  # mirror panes
            d0, d1 = 92 + (r1 - 110) * j / 5, 92 + (r1 - 110) * (j + 1) / 5 - 5
            w0, w1 = [12 + (half - 12) * (d - 84) / (r1 - 96) - 4 for d in (d0, d1)]
            for s in (-1, 1):
                c.add("poly", [at(d0, 3 * s), at(d1, 3 * s), at(d1, w1 * s), at(d0, w0 * s)], "glass", 1.5, 3, "ridge", False, None, 1, True)
                c.paint("line", [at(d0 + 4, (w0 - 2) * s), at(d1 - 4, 5 * s)], "steel", True, 2)
        c.add("ellipse", box(*at(r1 - 8, 0), 8), "obsidian", 4, 4, "dome", True, node, 1, True)
        c.glow("ellipse", box(*at(r1 - 8, 0), 4), "ember", True)
        c.guns += [at(r1 - 8, 0), (c.w - 1 - at(r1 - 8, 0)[0], at(r1 - 8, 0)[1])]
    c.add("poly", [(C - 22, 2), (C + 22, 2), (C + 34, 40), (C - 34, 40)], "gunmetal", 4, 5)
    for x in (C - 12, C + 12):
        c.glow("rect", box(x, 5, 6, 2), "ember")
    c.add("ellipse", box(C, cy, 60), "gunmetal", 5, 6)
    for k in range(12):
        c.add("poly", arc_poly(47, 59, k * 30 + 3, k * 30 + 27, C, cy), "gold", 3, 3, "bevel", False)
    c.tank(C - 47, cy - 32, 9, 9, "ember", fuel, True)
    c.add("ellipse", box(C, cy, 42), "obsidian", 1, 2, "bevel", False, eye)
    c.add("ellipse", box(C, cy, 35), "glass", 8, 28, "dome", False)
    c.glow("ellipse", box(C, cy, 17), "ember")
    pl = c.pair("jaw", parent="hub", armor=5)
    c.add("poly", [(C - 34, 134), (C - 10, 146), (C - 9, 178), (C - 22, 166)], "steel", 5, 5, "bevel", True, pl, 1, True)
    return c.done()


def orrery():
    c = Cv(330, 330)
    C = c.c
    c.part("heart")
    eye = c.part("eye", parent="heart", critical=.45)
    fuel = [c.part("cell_%d" % k, parent="heart", explosive=12) for k in range(3)]
    inner = [c.part("inner_%d" % k, parent="heart", lift=.2) for k in range(2)]
    outer = [c.part("outer_%d" % k, parent="heart", lift=.2) for k in range(3)]
    moon = [c.part("moon_%d" % k, parent="outer_%d" % k) for k in range(3)]
    for k in range(3):  # outer ring, three pieces and three gaps
        a = 90 + k * 120 + 25
        c.add("poly", arc_poly(126, 152, a, a + 70, C, C, 24), "ivory", 5, 7, "bevel", True, outer[k])
        c.add("poly", arc_poly(135, 143, a + 4, a + 66, C, C, 24), "obsidian", -2, 1, "bevel", False)
        for j in range(8):
            c.glow("ellipse", box(*pol(C, C, 139, a + 7 + j * 8), 2.2), "magenta")
            c.groove([pol(C, C, 126, a + 3 + j * 8), pol(C, C, 134, a + 3 + j * 8)], 1.5)
        x, y = pol(C, C, 139, a + 35)
        c.add("ellipse", box(x, y, 21), "steel", 8, 18, "dome", True, moon[k])
        c.add("ellipse", box(x, y, 9), "obsidian", -1, 1, "flat", False)
        c.glow("ellipse", box(x, y, 5), "magenta")
        c.guns.append(pol(C, C, 158, a + 35))
    for k in range(2):  # inner ring, two gaps
        a = 90 + k * 180 + 24
        c.add("poly", arc_poly(80, 101, a, a + 132, C, C, 30), "gold", 5, 6, "bevel", True, inner[k])
        c.add("poly", arc_poly(87, 93, a + 5, a + 127, C, C, 30), "violet", 2, 2, "bevel", False)
        for j in range(5):
            c.add("rect", box(*pol(C, C, 90, a + 14 + j * 26), 5), "steel", 3, 2, "bevel", False)
            c.guns.append(pol(C, C, 100, a + 14 + j * 26))
    c.add("poly", [pol(C, C, 58, k * 30) for k in range(12)], "steel", 6, 10)
    for k in range(12):
        c.groove([pol(C, C, 34, k * 30), pol(C, C, 56, k * 30)], 1.4)
    for k in range(3):
        c.tank(*pol(C, C, 45, 30 + k * 120), 8, 8, "ember", fuel[k])
    c.add("ellipse", box(C, C, 32), "obsidian", 2, 2, "bevel", False, eye)
    c.add("ellipse", box(C, C, 27), "violet", 7, 22, "dome", False)
    c.glow("ellipse", box(C, C, 13), "magenta")
    c.paint("ellipse", box(C, C, 5), "obsidian")
    return c.done()


def duskmoth():
    c = Cv(560, 270)
    C = c.c
    c.part("body")
    head = c.part("head", parent="body", critical=.5)
    hind, fore = c.pair("hind", parent="body", lift=.2, thrust=.25), c.pair("fore", parent="body", lift=.3, thrust=.25)
    tip = c.pair("wingtip", parent="fore_", lift=.1)
    spot, spot2 = c.pair("eyespot", parent="fore_", explosive=20), c.pair("eyespot2", parent="hind_", explosive=14)
    wings = [(hind, [(C - 8, 112), (C - 90, 98), (C - 168, 74), (C - 196, 46), (C - 184, 26), (C - 196, 6), (C - 150, 12), (C - 122, 2), (C - 84, 18), (C - 40, 44), (C - 8, 76)], (C - 10, 96)),
             (fore, [(C - 8, 112), (C - 90, 82), (C - 180, 58), (C - 276, 40), (C - 262, 70), (C - 270, 96), (C - 250, 112), (C - 252, 140), (C - 222, 152), (C - 212, 180), (C - 172, 186), (C - 144, 206), (C - 100, 196), (C - 50, 186), (C - 8, 166)], (C - 10, 136))]
    for p, g, root in wings:
        c.add("poly", g, "ivory", 3, 3, "bevel", True, p, 1, True)
        mid = (sum(q[0] for q in g) / len(g), sum(q[1] for q in g) / len(g))
        for k, mat in ((.93, "teal"), (.76, "obsidian"), (.71, "teal")):
            c.add("poly", [(mid[0] + (q[0] - mid[0]) * k, mid[1] + (q[1] - mid[1]) * k) for q in g], mat, 1.2, 3, "bevel", False, None, 1, True)
        for q in g[1:-1]:  # veins
            c.add("line", [root, q], "teal", 1.6, 1, "flat", False, None, 2, True)
    c.post.append(("poly", [(0, 30), (C - 212, 30), (C - 196, 200), (0, 200)], tip[0], 1))
    c.post.append(("poly", [(c.w, 30), (C + 212, 30), (C + 196, 200), (c.w, 200)], tip[1], 1))
    for x, y, r, p in ((C - 150, 128, 29, spot), (C - 122, 48, 17, spot2)):
        c.add("ellipse", box(x, y, r), "gold", 3, 3, "bevel", False, p, 1, True)
        c.add("ellipse", box(x, y, r * .8), "obsidian", -1, 1, "bevel", False, None, 1, True)
        c.glow("ellipse", box(x, y, r * .58), "ember", True)
        c.paint("ellipse", box(x, y, r * .2, r * .45), "obsidian", True)
    for y in range(20, 200, 13):  # furry, ringed body
        w = 9 + 13 * math.sin(math.pi * min(1, (y - 6) / 200)) + (6 if y > 100 else 0)
        c.add("ellipse", box(C, y, w, 11), "ivory" if (y // 13) % 2 else "gold", 4, 9, "dome")
    c.add("ellipse", box(C, 208, 26, 21), "obsidian", 7, 14, "dome", True, head)
    c.add("ellipse", box(C - 15, 212, 9, 11), "redglass", 4, 6, "dome", False, None, 1, True)
    c.glow("ellipse", box(C - 15, 214, 4, 5), "red", True)
    ant = c.pair("antenna", parent="head")
    q = curve([(C - 12, 222), (C - 40, 236), (C - 72, 234), (C - 98, 252)], 16)
    c.add("line", q, "gold", 4, 1, "flat", True, ant, 4, True)
    for k in range(3, 16):
        for d in (-1, 1):
            c.add("line", [q[k], (q[k][0] - 3, q[k][1] + d * (12 - k * .5))], "gold", 3, 1, "flat", True, ant, 2, True)
    c.guns += [(C - 98, 252), (C + 98, 252), (C - 8, 226), (C + 8, 226), (C - 212, 178), (C + 212, 178)]
    return c.done()


def queen():
    c = Cv(560, 290)
    C = c.c
    c.part("thorax")
    head, abd = c.part("head", parent="thorax", critical=.5), c.part("abdomen", parent="thorax")
    legs = [[(C - 34, 112), (C - 92, 60), (C - 158, 22), (C - 206, 8)], [(C - 40, 124), (C - 120, 92), (C - 206, 78), (C - 264, 40)],
            [(C - 40, 138), (C - 122, 138), (C - 200, 164), (C - 266, 142)], [(C - 34, 150), (C - 104, 182), (C - 166, 226), (C - 232, 238)]]
    for k, (hip, m, knee, foot) in enumerate(legs):
        up = c.pair("leg%d" % k, parent="thorax", lift=.125)
        low = c.pair("shin%d" % k, parent="leg%d_" % k)
        for (p, q, w0, w1, part) in ((hip, m, 9, 11, up), (m, knee, 10, 7, up), (knee, foot, 8, 1.5, low)):
            n = math.dist(p, q) or 1
            v = (-(q[1] - p[1]) / n, (q[0] - p[0]) / n)
            c.add("poly", [(p[0] + v[0] * w0, p[1] + v[1] * w0), (q[0] + v[0] * w1, q[1] + v[1] * w1), (q[0] - v[0] * w1, q[1] - v[1] * w1), (p[0] - v[0] * w0, p[1] - v[1] * w0)],
                  "chitin", 6, 8, "dome", True, part, 1, True)
            c.add("line", [p, q], "gold", 1, 1, "flat", False, None, 2, True)
        for q in (m, knee):
            c.add("ellipse", box(*q, 9), "gold", 4, 6, "dome", True, up, 1, True)
            c.glow("ellipse", box(*q, 2.5), "acid", True)
    c.add("ellipse", box(C, 58, 82, 56), "chitin", 12, 40, "dome", True, abd)
    for k in range(5):
        y = 16 + k * 19
        w = 78 * math.sqrt(max(.05, 1 - ((y - 58) / 58) ** 2))
        c.add("line", [(C - w, y + 4), (C, y - 5), (C + w, y + 4)], "gold", 2, 1, "flat", False, None, 3)
    for k, (x, y, r) in enumerate(((C - 50, 50, 15), (C - 38, 84, 11), (C - 18, 34, 10))):  # brood sacs
        c.tank(x, y, r, r, "acid", c.pair("sac%d" % k, parent="abdomen", explosive=r + 3), True)
    c.add("ellipse", box(C, 134, 48, 38), "chitin", 9, 24, "dome")
    pl = c.part("shield_plate", parent="thorax", armor=5)
    c.add("poly", [(C, 104), (C - 32, 118), (C - 28, 146), (C, 160), (C + 28, 146), (C + 32, 118)], "gold", 5, 8, "ridge", True, pl)
    jaw = c.pair("claw", parent="head")
    q = curve([(C - 22, 186), (C - 70, 190), (C - 98, 222), (C - 82, 262), (C - 42, 280)], 40)
    for k, (x, y) in enumerate(q):
        r = 12 + 5 * math.sin(math.pi * min(1, k / 26)) - 13 * max(0, k - 20) / 20
        c.add("ellipse", box(x, y, max(2, r)), "gold" if k > 14 else "chitin", .6 if k else 3, max(2, r), "dome", True, jaw, 1, True)
    for k in (22, 27, 32):
        x, y = q[k]
        c.add("poly", [(x + 2, y - 5), (x + 20, y - 2), (x + 2, y + 5)], "ivory", 4, 3, "ridge", True, jaw, 1, True)
    c.add("poly", [(C - 32, 166), (C + 32, 166), (C + 26, 198), (C, 218), (C - 26, 198)], "chitin", 8, 12, "bevel", True, head)
    for x, y, r in ((C - 17, 184, 6), (C - 8, 197, 4), (C - 24, 174, 3)):
        c.glow("ellipse", box(x, y, r), "acid", True)
    c.guns += [(C, 216), (C - 42, 280), (C + 42, 280)] + [(s, 236) for s in (C - 170, C + 170)]
    return c.done()


def acropolis():
    c = Cv(580, 300)
    C, cy, rng = c.c, 146, random.Random(8)
    c.part("keep")
    eye = c.part("eye", parent="keep", critical=.4)
    vault = [c.part("vault_%d" % k, parent="keep", explosive=14) for k in range(4)]

    def el(r, a):  # flat, wide city
        x, y = pol(0, 0, r, a)
        return C + x * 1.95, cy + y
    for k in range(8):
        a = k * 45 + 22.5
        c.add("line", [el(40, a), el(96, a)], "steel", 3, 2, "bevel", True, None, 9)
    for k in range(8):  # districts: blocks of towers on their own slab, one bridge each to the keep
        a = k * 45 + 22.5
        p = c.part("district_%d" % k, parent="keep", lift=1 / 8)
        lo = 73
        hi = 138 + (8 if k in (0, 3, 4, 7) else 0)
        g = [el(lo, a - 20), el(hi * .97, a - 20), el(hi, a - 7), el(hi, a + 7), el(hi * .97, a + 20), el(lo, a + 20), el(lo, a)]
        c.add("poly", g, "obsidian", 3, 4, "bevel", True, p)
        c.add("poly", [el(lo + 5, a - 17), el(hi - 8, a - 18), el(hi - 6, a), el(hi - 8, a + 18), el(lo + 5, a + 17)], "violet", 1.5, 2, "bevel", False)
        im = Image.new("L", (c.w, c.h), 0)
        ImageDraw.Draw(im).polygon([el(lo + 9, a - 15), el(hi - 12, a - 16), el(hi - 10, a), el(hi - 12, a + 16), el(lo + 9, a + 15)], fill=1)
        for y in range(6, c.h - 8, 15):
            for x in range(6, c.w - 8, 17):
                w, h = rng.randint(5, 7), rng.randint(4, 6)
                if all(im.getpixel(q) for q in ((x - w, y - h), (x + w, y - h), (x - w, y + h), (x + w, y + h))):
                    c.add("rect", box(x, y, w, h), rng.choice(["steel", "steel", "gunmetal", "ivory"]), rng.choice([3, 5, 8]), 2, "bevel", False)
                    c.add("rect", box(x, y, w - 3, h - 3), None, -1.2, 1, "flat", False)
                    if rng.random() < .45:
                        c.glow("rect", box(x, y, 1.5), rng.choice(["plasma", "plasma", "magenta"]))
        wall = c.part("wall_%d" % k, parent="district_%d" % k, armor=6)
        c.add("poly", [el(hi - 5, a - 14), el(hi + 3, a - 9), el(hi + 3, a + 9), el(hi - 5, a + 14)], "gold", 4, 3, "bevel", True, wall)
        t = c.part("tower_%d" % k, parent="district_%d" % k)
        x, y = el(hi - 10, a - 17)
        c.add("ellipse", box(x, y, 10), "gold", 7, 6, "dome", True, t)
        c.glow("ellipse", box(x, y, 4), "plasma")
        c.guns.append((x, y))
    c.add("poly", [el(60, k * 45 + 22.5) for k in range(8)], "gunmetal", 5, 6)
    c.add("poly", [el(52, k * 45 + 22.5) for k in range(8)], "plasma", 0, 1, "flat", False)
    c.add("poly", [el(48, k * 45 + 22.5) for k in range(8)], "violet", 5, 6, "bevel", False)
    c.add("poly", [el(37, k * 45 + 22.5) for k in range(8)], "gold", 5, 5, "bevel", False)
    for k in range(4):
        c.tank(*el(41, 45 + k * 90), 10, 7, "ember", vault[k])
    c.add("ellipse", box(C, cy, 48, 25), "obsidian", 3, 3, "bevel", False, eye)
    c.add("ellipse", box(C, cy, 41, 19), "ivory", 6, 16, "dome", False)
    c.glow("ellipse", box(C, cy, 16), "plasma")
    c.paint("ellipse", box(C, cy, 4, 12), "obsidian")
    return c.done()


# --- drawing over the stage --------------------------------------------------------------------------
def background(stage):
    if stage == "earth":  # the bare ground of the weapon sheets, widened by its own mirror image
        g = Image.open(os.path.join(REPO, "docs", "screens", "sketch_ground.png")).convert("RGB")
        im = Image.new("RGB", (SW, SH))
        im.paste(g.transpose(Image.FLIP_LEFT_RIGHT).crop((g.width - 220, 0, g.width, SH)), (0, 0))
        im.paste(g, (220, 0))
        return im.convert("RGBA")
    name = "ocean_mix" if stage == "ocean" else stage
    im = Image.open(os.path.join(OUT, "stage_%s.png" % name)).convert("RGB").resize((SW, SH), Image.NEAREST)
    clean = im.copy()
    for (x0, y0, x1, y1), dx, dy in (((190, 88, 350, 250), 0, 262), ((630, 62, 775, 190), 0, -62 + 398), ((462, 192, 590, 335), 128, 60),
                                     ((770, 262, 885, 400), 0, -262), ((440, 408, 520, 520), -112, 0)):  # ships in the picture: covered by ground from nearby
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).rectangle((12, 12, x1 - x0 - 13, y1 - y0 - 13), fill=255)
        clean.paste(im.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy)), (x0, y0), m.filter(ImageFilter.GaussianBlur(5)))
    return clean.convert("RGBA")


class Scene:
    def __init__(self, stage, seed):
        self.im, self.rng = background(stage), random.Random(seed)

    def layer(self, fn, blur=0):
        la = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
        fn(ImageDraw.Draw(la))
        self.im.alpha_composite(la.filter(ImageFilter.GaussianBlur(blur)) if blur else la)

    def line(self, pts, col, w=2, halo=4):
        pts = [tuple(p) for p in pts]
        if halo:
            self.layer(lambda d: d.line(pts, fill=col + (150,), width=w + halo * 2, joint="curve"), halo * .7)
        self.layer(lambda d: d.line(pts, fill=col + (255,), width=w, joint="curve"))
        self.layer(lambda d: d.line(pts, fill=(255, 255, 255, 210), width=max(1, w // 3)))

    def ring(self, x, y, rx, ry, col, alpha=200, w=2):
        self.layer(lambda d: d.ellipse(box(x, y, rx, ry), outline=col + (alpha,), width=w))

    def disc(self, x, y, rx, ry, col, alpha, blur=0):
        self.layer(lambda d: d.ellipse(box(x, y, rx, ry), fill=col + (alpha,)), blur)

    def shot(self, x, y, vx=0, vy=1, col=SHOT):
        self.line([(x - vx * 13, y - vy * 13), (x, y)], col, 2, 2)
        self.layer(lambda d: (d.ellipse(box(x, y, 4), fill=col + (255,)), d.ellipse(box(x, y, 2), fill=(255, 255, 255, 255))))

    def sprite(self, im, x, y, shadow=1.0):
        """Centred on x, y, with the game's shadow: 60 % of its size, off to the lower right."""
        if shadow:
            s = im.resize((int(im.width * .6), int(im.height * .6)), Image.NEAREST).getchannel("A").point(lambda v: 95 if v else 0)
            sh = Image.new("RGBA", s.size, (0, 0, 0, 255))
            sh.putalpha(s)
            self.im.alpha_composite(sh, (int(x - s.width / 2 + 26 * shadow), int(y - s.height / 2 + 44 * shadow)))
        self.im.alpha_composite(im, (int(x - im.width / 2), max(0, int(y - im.height / 2))))

    def spray(self, x, y, r, cols, n):
        def draw(d):
            for _ in range(n):
                q = pol(x, y, r * self.rng.random() ** .6, self.rng.random() * 360)
                s = self.rng.choice((0, 1, 1, 2))
                d.rectangle(box(*q, s), fill=self.rng.choice(cols) + (self.rng.randint(150, 255),))
        self.layer(draw)

    def bolt(self, p, q, col, jag=12, w=3):
        n = max(3, int(math.dist(p, q) / 16))
        pts = [(p[0] + (q[0] - p[0]) * k / n + (self.rng.uniform(-jag, jag) if 0 < k < n else 0), p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
        self.line(pts, col, w, 5)
        for k in range(2, n - 1, 4):
            a = pts[k]
            self.line([a, (a[0] + self.rng.uniform(-26, 26), a[1] + 13), (a[0] + self.rng.uniform(-40, 40), a[1] + 27)], col, 1, 2)


def picture(path, size=None):
    im = Image.open(os.path.join(REPO, *path.split("/"))).convert("RGBA")
    return im.resize(size, Image.NEAREST) if size else im


def rock(rng, r):
    im = Image.new("RGBA", (r * 2 + 6, r * 2 + 6), (0, 0, 0, 0))
    c = hs.Canvas(r * 2 + 6, r * 2 + 6)
    m = r + 2.5
    c.add("poly", [pol(m, m, r * rng.uniform(.75, 1), k * 36) for k in range(10)], "ivory", 9, r * .8, "dome")
    for _ in range(4):
        c.add("ellipse", box(*pol(m, m, r * .6 * rng.random(), rng.random() * 360), r * .18), "obsidian", -2, 2, "bevel", False)
    im = c.render()
    return Image.blend(im, Image.merge("RGBA", [Image.new("L", im.size, v) for v in (70, 58, 54)] + [im.getchannel("A")]), .45)


SPLASH = [(255, 255, 255), (190, 226, 240), (120, 180, 205)]


def s_ocean(s, boss, me):
    s.disc(480, 230, 330, 130, (3, 10, 22), 130, 24)  # ink in the water and the whirl it turns in
    for k in range(7):
        s.ring(480, 215, 210 + k * 34, 110 + k * 22, (170, 214, 230), 90 - k * 10, 2)
    lane = (215, 0, 305, 540)
    s.layer(lambda d: (d.rectangle(lane, fill=SHOT + (38,)), d.line([(215, 0), (215, 540)], fill=SHOT + (190,), width=2), d.line([(305, 0), (305, 540)], fill=SHOT + (190,), width=2)))
    s.sprite(boss, 480, 165, .6)
    for x, y, r in ((260, 330, 58), (255, 410, 46), (266, 480, 36)):
        s.disc(x, y, r * .6, r * .5, (225, 242, 248), 170, 5)
        s.ring(x, y, r, r * .8, (220, 240, 248), 170, 3)
        s.spray(x, y, r * 1.5, SPLASH, 160)
    s.sprite(me, 500, 455, .6)
    for x, y in ((455, 345), (520, 360), (610, 330), (690, 390), (745, 330)):
        s.shot(x, y, .1, 1)


def s_earth(s, boss, me):
    rng = s.rng

    def furrow(d):
        for x0, w in ((272, 118), (688, 118), (480, 226)):
            for y in range(150, SH, 3):
                a, b = x0 - w / 2 + rng.randint(-4, 4), x0 + w / 2 + rng.randint(-4, 4)
                d.rectangle((a, y, b, y + 3), fill=rng.choice(((66, 46, 32), (78, 55, 37), (54, 38, 28))) + (235,))
            for x in range(int(x0 - w / 2) + 8, int(x0 + w / 2), 12):
                d.line([(x, 150), (x, SH)], fill=(38, 27, 22, 200), width=3)
    ground = s.im.copy()
    s.layer(furrow)
    r, g, b, _ = ground.split()
    s.im.paste(ground, (0, 0), ImageChops.subtract(b, g).point(lambda v: 255 if v > 4 else 0))  # not through water
    s.sprite(boss, 480, 150)
    for x, y, r in ((330, 330, 14), (395, 392, 11), (640, 350, 16), (590, 430, 10), (240, 420, 12), (735, 445, 13)):  # earth and houses thrown down
        s.line([(x + (480 - x) * .25, y - 60), (x, y)], (200, 150, 90), 1, 3)
        h = Cv(r * 2 + 4, r * 2 + 4)
        m = r + 1.5
        if r % 2:
            h.add("poly", [pol(m, m, r, 20 + k * 90) for k in range(4)], "steel" if r > 11 else "crimson", 6, r * .7, "ridge")
        else:
            h.add("poly", [pol(m, m, r * rng.uniform(.7, 1), k * 40) for k in range(9)], "gold", 6, r * .8, "dome")
        s.sprite(h.render(), x, y, .8)
        s.spray(x, y - 16, 20, [(120, 88, 58), (84, 60, 40)], 24)
    for x in (270, 690):
        s.spray(x, 225, 64, [(255, 200, 110), (150, 110, 70), (90, 66, 44)], 130)
    s.sprite(me, 480, 462)


def s_clouds(s, boss, me):
    s.sprite(boss, 480, 150, .45)
    c = (110, 215, 255)
    x = [480 + d for d in (-186, -72, 72, 186)]
    y = [220, 232, 232, 220]
    s.bolt((x[0], y[0]), (x[1], y[1]), c, 9)
    s.bolt((x[2], y[2]), (x[3], y[3]), c, 9)
    s.bolt((x[0], y[0]), (x[0] - 20, SH), c)  # curtain with a gap to stand in
    s.bolt((x[1], y[1]), (x[1] - 18, SH), c)
    s.bolt((x[3], y[3]), (x[3] + 14, SH), c)
    s.layer(lambda d: [d.line([(x[2] + 8, k), (x[2] + 8, k + 7)], fill=c + (230,), width=2) for k in range(250, SH, 16)])  # next strike
    s.disc(x[2] + 8, 520, 12, 6, c, 120, 3)
    s.sprite(me, 490, 440, .45)


def s_edge(s, boss, me):
    s.disc(60, -30, 170, 130, (255, 214, 130), 150, 40)
    for q in ((235, 95), (258, 172), (330, 250)):
        s.layer(lambda d: d.polygon([(40, -10), (90, -10), (q[0] + 26, q[1]), (q[0] - 26, q[1])], fill=(255, 226, 150, 46)), 4)
    s.sprite(boss, 480, 145, 0)
    gold = (255, 196, 92)
    for dx, dy in ((-190, -38), (-190, 58), (-128, 120), (190, -38), (190, 58), (128, 120)):  # light gathered in the lens
        s.line([(480 + dx, 102 + dy), (480, 102)], gold, 1, 3)
    s.layer(lambda d: d.polygon([(470, 105), (490, 105), (640, SH), (580, SH)], fill=(255, 150, 40, 110)), 7)
    s.layer(lambda d: d.polygon([(476, 105), (484, 105), (624, SH), (596, SH)], fill=(255, 214, 120, 235)), 1)
    s.layer(lambda d: d.polygon([(479, 105), (481, 105), (614, SH), (606, SH)], fill=(255, 255, 240, 255)))
    s.layer(lambda d: d.arc((480 - 380, 102 - 380, 480 + 380, 102 + 380), 74, 108, fill=gold + (150,), width=2))
    s.sprite(me, 440, 452, 0)
    s.line([(424, 420), (372, 226), (300, 330)], (120, 220, 255), 2, 2)  # a round glancing off a sail
    s.shot(300, 330, -.6, .8, (120, 220, 255))


def s_space(s, boss, me):
    for k in range(3):
        s.ring(480, 172, 196 + k * 22, 196 + k * 22, (224, 80, 220), 70 - k * 18, 1)
    s.sprite(boss, 480, 172, 0)
    for a, r in ((168, 20), (205, 14), (340, 23), (12, 13), (35, 17), (140, 16)):  # rocks caught in its orbit
        x, y = pol(480, 172, 206, a)
        s.sprite(rock(s.rng, r), x, y, 0)
        s.layer(lambda d: d.arc(box(480, 172, 206), a - 26, a - 8, fill=(224, 80, 220, 170), width=2))
    for x, y, r, vx, vy in ((330, 405, 24, -.35, .9), (650, 430, 19, .4, .9), (560, 372, 14, .15, 1)):  # and flung
        s.line([(x - vx * 90, y - vy * 90), (x, y)], (224, 80, 220), 2, 7)
        s.sprite(rock(s.rng, r), x, y, 0)
    s.sprite(me, 480, 465, 0)
    s.line([(480, 430), (480, 208)], (120, 220, 255), 2, 3)  # both gaps in line: a shot at the heart
    s.spray(480, 206, 16, [(255, 255, 255), (255, 122, 232)], 40)


def s_descent(s, boss, me):
    s.sprite(boss, 480, 145, 0)
    for k in range(5):  # gusts off the wings
        for m in (-1, 1):
            x = 480 + m * 165
            s.layer(lambda d: d.arc(box(x, 175 + k * 46, 95 + k * 16, 34 + k * 5), 25, 155, fill=(255, 205, 190, 190 - k * 32), width=4 - k // 2))
    for k in range(70):  # burning scales
        x, y = s.rng.uniform(170, 790), s.rng.uniform(215, 520)
        if abs(x - 480) > 60:
            s.layer(lambda d: d.polygon([(x, y - 5), (x + 3, y), (x, y + 5), (x - 3, y)], fill=(255, 184, 96, s.rng.randint(150, 255))))
    for x0, y0, w, h in ((150, 70, 150, 60), (770, 110, 170, 70)):  # haze it hides in
        s.disc(x0, y0, w, h, (140, 36, 62), 200, 26)
    s.sprite(me, 480, 455, 0)
    for x, y in ((385, 330), (575, 330), (430, 380), (530, 385)):
        s.shot(x, y, 0, 1)


def s_wastes(s, boss, me):
    s.sprite(boss, 480, 160, .25)  # it walks: its shadow is right under it
    wasp = picture("enemies/hive/wasp.png")
    for x, y, a in ((320, 330, 20), (640, 345, -25), (255, 400, 35), (715, 415, -30)):
        s.line([(x + (480 - x) * .22, y - 40), (x, y)], (180, 255, 106), 1, 3)
        s.sprite(wasp.rotate(a, Image.NEAREST), x, y, .7)
    for x, y, r in ((395, 480, 34), (590, 470, 40), (170, 470, 30)):  # acid eats the ground
        s.disc(x, y, r + 8, r * .7 + 6, (30, 60, 10), 170, 4)
        s.disc(x, y, r, r * .66, (108, 216, 40), 200, 1)
        s.disc(x - 5, y - 4, r * .55, r * .3, (190, 255, 120), 220, 2)
        s.spray(x, y, r * 1.4, [(180, 255, 106), (108, 216, 40)], 40)
    for x, y in ((470, 330), (505, 372), (452, 398)):
        s.disc(x, y, 6, 8, (180, 255, 106), 255, 1)
    s.sprite(me, 490, 440)


def s_city(s, boss, me):
    cyan = (90, 225, 255)
    im = boss.copy()
    s.sprite(im, 480, 165)
    for x, y, x1 in ((275, 248, 215), (456, 288, 385), (638, 260, 655), (743, 174, 830)):  # searchlights that cut the field into streets
        s.line([(x, y), (x1, SH)], cyan, 4, 7)
    for y in (352, 470):
        s.layer(lambda d: [d.line([(k, y), (k + 8, y)], fill=SHOT + (210,), width=2) for k in range(0, SW, 18)])
    for x, y in ((430, 330), (480, 312), (530, 330), (460, 385), (520, 392)):
        s.shot(x, y)
    s.sprite(me, 480, 432)


BOSSES = {  # stage: name, line, drawing, scene, parts lost at each step (with their children), what the steps are
    "ocean": ("MAELSTROM", "A kraken low over the waves. It marks a lane, then slams two arms down it and leaves walls of water.", kraken, s_ocean,
              ("arm0_1_l", "arm1_2_l", "arm2_1_r", "ink_l"), ("arm0_0_l", "arm1_0_l", "arm2_0_l", "arm0_1_r", "arm1_0_r", "arm2_2_r", "ink_l", "ink_r", "ink2_r"),
              "Arms come off segment by segment; ink tanks blow", "Few arms left to hide the beak: it bites"),
    "earth": ("HARVESTER", "A strip miner that eats the land. It throws the earth and houses it digs up at you.", harvester, s_earth,
              ("wheel_l", "fuel_r"), ("arm_l", "wheel_r", "fuel_r", "drum_l", "furnace_r"),
              "A saw wheel cut off rolls down the screen", "Without the drum the throat lies open to the furnaces"),
    "clouds": ("THUNDERHEAD", "Five gas cells and four storm coils. Lightning falls from each coil; one gap is safe.", thunderhead, s_clouds,
               ("cell_out_l", "coil_in_r"), ("cell_in_l", "cell_out_r", "coil_in_r"),
               "Each cell lost sinks it deeper into the clouds", "Few coils left: it strikes faster, listing"),
    "edge_of_space": ("HELIOS", "Six mirror sails feed sunlight to one lens. The beam sweeps; the sails glance your rounds away.", helios, s_edge,
                      ("sail_0_l", "sail_2_r"), ("sail_0_l", "sail_1_l", "sail_2_l", "sail_2_r", "sail_0_r", "tank_l"),
                      "Cut sails at the hub: each makes the beam thinner", "With one sail left it burns blindly around itself"),
    "space": ("ORRERY", "Two rings turning against each other. Shoot the heart when their gaps line up; it flings asteroids.", orrery, s_space,
              ("outer_0", "moon_2", "inner_1"), ("outer_0", "outer_1", "outer_2", "inner_1", "cell_0"),
              "Pieces of ring drift off as new cover, and hazards", "A bare heart pulls you and your shots in"),
    "alien_descent": ("DUSKMOTH", "It dives beside you and fades into the haze. Wing beats push you and shed burning scales.", duskmoth, s_descent,
                      ("wingtip_l", "eyespot2_r", "eyespot_r"), ("fore_l", "hind_r", "wingtip_r", "eyespot_r"),
                      "Eyespots are the tanks, and glow through the haze", "Torn wings can't fade any more: it dives at you"),
    "alien_wastes": ("BROOD QUEEN", "The only boss that walks. Acid pools burn where you hover, and brood sacs hatch wasps.", queen, s_wastes,
                     ("leg1_l", "shin3_r", "sac0_r", "claw_l"), ("leg0_l", "leg1_l", "leg3_l", "leg2_r", "shin3_r", "sac0_r", "sac1_l", "sac2_l", "claw_l"),
                     "Legs off slow it; full sacs blow up, empty ones don't", "Lame, it drags itself and lunges with its claw"),
    "alien_city": ("ACROPOLIS", "The city itself takes off. Its towers cut the sky into streets of light, and the streets move.", acropolis, s_city,
                   ("district_3", "district_0", "district_6", "tower_1"), tuple("district_%d" % k for k in range(8)) + ("vault_1",),
                   "Districts cut loose fight on as ships of their own", "Last phase: the keep alone, fast, with its eye open"),
}


def shot_apart(c, img, lost, seed):
    """The sprite without these parts and what hangs on them, torn and charred along the break, with a few hits."""
    rng, names = random.Random(seed), {p["name"] for p in c.parts}
    assert set(lost) <= names, set(lost) - names
    gone = set(lost)
    while True:
        more = {p["name"] for p in c.parts if p.get("parent") in gone} - gone
        if not more:
            break
        gone |= more
    ids = {i + 1 for i, p in enumerate(c.parts) if p["name"] in gone}
    out, cut = img.copy(), Image.new("L", img.size, 0)
    m = cut.load()
    solid = [(x, y) for y in range(c.h) for x in range(c.w) if c.S[y][x]]
    for x, y in solid:
        if c.P[y][x] in ids:
            m[x, y] = 255
    d = ImageDraw.Draw(cut)
    for _ in range(9):
        x, y = rng.choice(solid)
        for _ in range(5):
            d.ellipse(box(x + rng.randint(-5, 5), y + rng.randint(-5, 5), rng.randint(2, 4)), fill=255)
    near = cut.filter(ImageFilter.MaxFilter(7))
    char = Image.blend(img, Image.new("RGBA", img.size, (16, 10, 10, 255)), .75)
    char.putalpha(img.getchannel("A"))
    out.paste(char, (0, 0), near)
    out.putalpha(ImageChops.subtract(img.getchannel("A"), cut))
    # nothing hangs in the air: whatever lost its hold on the biggest piece falls away too
    a, left, best = out.load(), set(), []
    left = {q for q in solid if a[q][3]}
    pieces = []
    while left:
        todo, piece = [left.pop()], []
        while todo:
            x, y = todo.pop()
            piece.append((x, y))
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
        pieces.append(piece)
    whole = c.parts[0]["name"] == "heart"  # the Orrery's rings are bodies of their own
    best = max(pieces, key=len)
    for piece in pieces:
        if piece is not best and not (whole and len(piece) > 400):
            for q in piece:
                a[q] = (0, 0, 0, 0)
    return out


def part_map(c):
    im = Image.new("RGBA", (c.w, c.h), (0, 0, 0, 0))
    px = im.load()
    for y in range(c.h):
        for x in range(c.w):
            if c.S[y][x]:
                i = max(c.P[y][x], 1) - 1
                p = c.parts[i]
                col = (235, 235, 235) if i == 0 else tuple(int(v * 255) for v in colorsys.hsv_to_rgb(.45 + (i * .381966) % 1 * .4, .55, .8))
                if p.get("armor"):
                    col = (128, 134, 146) if (x + y) % 6 < 3 else (84, 90, 102)
                if p.get("explosive"):
                    col = (255, 96, 30)
                if p.get("critical"):
                    col = (255, 226, 70)
                px[x, y] = col + (255,)
    d = ImageDraw.Draw(im)
    for x, y in c.guns:
        d.ellipse(box(x, y, 4), fill=(255, 40, 80, 255), outline=(255, 255, 255, 255))
    return im


def build(stage):
    name, line, draw, scene, lost1, lost2, say1, say2 = BOSSES[stage]
    c = draw()
    img = c.render()
    s = Scene(stage, 5)
    scene(s, img, picture("player/sprite.png"))
    sheet = Image.new("RGBA", (SW, SH + 56 + 232), INK + (255,))
    sheet.paste(s.im, (0, 56))
    d = ImageDraw.Draw(sheet)
    f = {n: ImageFont.load_default(n) for n in (24, 15, 13)}
    d.text((14, 5), name, PAPER, f[24])
    d.text((946, 12), stage.replace("_", " ").upper(), DIM, f[15], anchor="ra")
    d.text((14, 34), line, DIM, f[15])
    y0 = SH + 56
    tiles = ((part_map(c), "Yellow: weak point  orange: tanks  grey: armour  red: guns"), (shot_apart(c, img, lost1, 1), say1), (shot_apart(c, img, lost2, 2), say2))
    for k, (im, say) in enumerate(tiles):
        t = min(300 / im.width, 180 / im.height)
        im = im.convert("RGBa").resize((int(im.width * t), int(im.height * t)), Image.LANCZOS).convert("RGBA")
        x = 160 + k * 320
        d.rectangle((x - 156, y0 + 6, x + 156, y0 + 226), fill=(30, 35, 50, 255))
        sheet.alpha_composite(im, (x - im.width // 2, y0 + 104 - im.height // 2))
        size = 13
        while d.textlength(say, ImageFont.load_default(size)) > 304:
            size -= .5
        d.text((x, y0 + 214), say, PAPER, ImageFont.load_default(size), anchor="mm")
    sheet.convert("RGB").save(os.path.join(OUT, "boss_%s.png" % stage), optimize=True)
    solid = sum(map(sum, c.S))
    count = {k: sum(1 for p in c.parts if k in p) for k in ("explosive", "armor")}
    plated = sum(1 for y in range(c.h) for x in range(c.w) if c.S[y][x] and "armor" in c.parts[max(c.P[y][x], 1) - 1])
    print("%-14s %-12s %dx%d, %d parts, %d tanks, %d guns, %d %% plated" % (stage, name, c.w, c.h, len(c.parts), count["explosive"], len(c.guns), 100 * plated / solid))
    return s.im.convert("RGB").tobytes()


if __name__ == "__main__":
    names = sys.argv[1:] or list(BOSSES)
    with Pool() as pool:
        scenes = pool.map(build, names, 1)
    if names == list(BOSSES):
        im = Image.new("RGB", (SW * 2 + 8, (SH + 34) * 4), INK)
        d = ImageDraw.Draw(im)
        for i, (n, b) in enumerate(zip(names, scenes)):
            x, y = i % 2 * (SW + 8), i // 2 * (SH + 34)
            d.text((x + 10, y + 5), "%d  %s: %s" % (i + 1, n.replace("_", " ").upper(), BOSSES[n][0]), PAPER, ImageFont.load_default(20))
            im.paste(Image.frombytes("RGB", (SW, SH), b), (x, y + 34))
        im.save(os.path.join(OUT, "boss_ideas.png"), optimize=True)
