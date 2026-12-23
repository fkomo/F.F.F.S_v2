"""Boss ideas, one per stage: each drawn in the hard-surface style (tools/hs.py) over its stage, in the middle of its
attack, with its part map and two steps of being shot apart.
run: python tools/stage_boss_sketches.py [stage | final_1..5 ...] -> docs/todo/sketches/boss_<name>.png; without names
all of them and the overviews, boss_ideas.png and boss_finals.png (five to choose from for the last stage). The ideas are in docs/todo/bosses.md. Sketches only: nothing here is used by the game."""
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
def trident():
    c = Cv(560, 292)
    C = c.c
    c.part("keel")
    bridge = c.part("bridge", parent="keel", critical=.5)
    foil, aft = c.pair("foil", parent="keel"), c.pair("aft_foil", parent="keel")
    hull = c.pair("hull", parent="foil_", lift=.3, thrust=.3)
    fin = c.pair("fin", parent="hull_")
    fuel, fuel2 = c.pair("tank", parent="hull_", explosive=16), c.pair("keel_tank", parent="keel", explosive=14)
    bow, prow = c.pair("bow", parent="hull_", armor=5), c.part("prow", parent="keel", armor=5)
    X = C - 176
    # two curved foils carry the outer hulls; the lower one is the joint
    c.add("poly", curve([(C, 92), (C - 90, 96), (X, 142)], 14) + curve([(X, 168), (C - 90, 128), (C, 132)], 14), "gunmetal", 5, 8, "bevel", True, foil, 1, True)
    c.add("line", curve([(C, 112), (C - 90, 112), (X, 155)], 14), "gold", 1.5, 1, "flat", False, None, 3, True)
    c.add("line", curve([(C, 58), (C - 90, 62), (X, 104)], 14), "steel", 4, 3, "bevel", True, aft, 9, True)
    c.add("poly", [(X, 116), (X - 60, 92), (4, 58), (14, 88), (X - 54, 132), (X, 152)], "teal", 4, 6, "bevel", True, fin, 1, True)
    c.add("line", [(X - 12, 128), (16, 72)], "plasma", 0, 1, "flat", False, None, 2, True)

    def ship(x, y0, y1, w, part, prow_part, mir):
        n = y1 - y0
        c.add("poly", [(x, y1), (x - w * .5, y0 + n * .8), (x - w, y0 + n * .5), (x - w * .9, y0 + n * .12), (x - w * .5, y0), (x + w * .5, y0), (x + w * .9, y0 + n * .12), (x + w, y0 + n * .5), (x + w * .5, y0 + n * .8)],
              "teal", 7, w * .5, "bevel", True, part, 1, mir)
        c.add("poly", [(x, y1 - 26), (x - w * .52, y0 + n * .5), (x - w * .42, y0 + 12), (x + w * .42, y0 + 12), (x + w * .52, y0 + n * .5)], "steel", 3, 3, "bevel", False, None, 1, mir)
        c.add("poly", [(x, y1), (x - w * .5, y0 + n * .8), (x - w * .3, y0 + n * .74), (x, y0 + n * .84), (x + w * .3, y0 + n * .74), (x + w * .5, y0 + n * .8)], "ivory", 4, 5, "ridge", True, prow_part, 1, mir)
        for k in range(5):
            c.groove([(x - w * .45, y0 + 22 + k * n * .09), (x + w * .45, y0 + 22 + k * n * .09)], 1.2, 1, mir)
        c.glow("rect", box(x, y0 + 3, w * .4, 3), "plasma", mir)
    ship(C, 6, 290, 40, None, prow, False)
    ship(X, 62, 256, 29, hull, bow, True)
    c.tank(X, 120, 9, 16, "ember", fuel, True)
    c.tank(C - 24, 88, 7, 14, "ember", fuel2, True)
    c.add("poly", [(C, 192), (C - 21, 166), (C - 17, 134), (C + 17, 134), (C + 21, 166)], "gunmetal", 7, 6, "bevel", True, bridge)
    c.add("poly", [(C, 184), (C - 13, 165), (C - 10, 150), (C + 10, 150), (C + 13, 165)], "glass", 3, 5, "dome", False)
    c.gun(C, 206, 18, c.part("bow_gun", parent="keel"), False, 9, "gold")
    c.gun(C, 44, 14, c.part("stern_gun", parent="keel"), False, 8)
    c.gun(X, 164, 20, c.pair("deck_gun", parent="hull_"), True, 9, "gold")
    for d in (-17, 17):  # torpedo tubes beside the bow
        c.add("rect", box(X + d, 186, 5, 14), "obsidian", 5, 4, "dome", True, hull, 1, True)
        c.glow("ellipse", box(X + d, 195, 2.5), "red", True)
        c.guns += [(X + d, 200), (c.w - 1 - X - d, 200)]
    return c.done()


def sunder():
    c = Cv(540, 300)
    C = c.c
    c.part("breech")
    heart = c.part("chamber", parent="breech", critical=.45)
    wing = c.pair("wing", parent="breech", lift=.35)
    pod = c.pair("pod", parent="wing_", lift=.1, thrust=.5)
    rail = c.pair("rail", parent="breech")
    end = c.pair("muzzle", parent="rail_")
    cap, cap2 = c.pair("capacitor", parent="breech", explosive=17), c.pair("wing_cell", parent="wing_", explosive=15)
    jacket, lip = c.pair("jacket", parent="rail_", armor=5), c.pair("wing_plate", parent="wing_", armor=5)
    c.add("poly", [(C - 52, 40), (C - 150, 54), (C - 226, 96), (C - 236, 132), (C - 206, 142), (C - 140, 112), (C - 56, 118)], "gunmetal", 5, 9, "bevel", True, wing, 1, True)
    c.add("poly", [(C - 62, 54), (C - 146, 66), (C - 200, 98), (C - 140, 92), (C - 62, 96)], "crimson", 3, 4, "bevel", False, None, 1, True)
    for k in range(6):  # radiator slots
        x = C - 78 - k * 17
        c.add("line", [(x, 62 + k * 2), (x - 7, 90 + k * 2)], "ember" if k % 2 else "obsidian", -.8, 1, "flat", False, None, 3, True)
    c.add("poly", [(C - 62, 121), (C - 140, 115), (C - 204, 146), (C - 200, 158), (C - 138, 130), (C - 62, 135)], "steel", 4, 4, "bevel", True, lip, 1, True)
    c.add("poly", [(C - 208, 66), (C - 242, 78), (C - 264, 120), (C - 258, 186), (C - 244, 208), (C - 228, 184), (C - 214, 128)], "steel", 7, 9, "bevel", True, pod, 1, True)
    c.paint("poly", [(C - 262, 128), (C - 215, 128), (C - 218, 142), (C - 262, 142)], "crimson", True)
    c.glow("line", [(C - 243, 150), (C - 244, 190)], "ember", True, 3)
    c.glow("line", [(C - 236, 80), (C - 212, 71)], "ember", True, 4)
    c.gun(C - 236, 112, 22, c.pair("pod_gun", parent="pod_"), True, 9, "gold")
    c.gun(C - 118, 96, 26, c.pair("flak", parent="wing_"), True, 9)
    c.tank(C - 172, 98, 12, 8, "ember", cap2, True)
    # the two rails, with driver coils along the inside
    c.add("poly", [(C - 14, 100), (C - 48, 100), (C - 46, 220), (C - 14, 220)], "gunmetal", 7, 7, "bevel", True, rail, 1, True)
    c.add("poly", [(C - 14, 218), (C - 46, 218), (C - 40, 262), (C - 18, 298), (C - 14, 282)], "steel", 7, 7, "bevel", True, end, 1, True)
    for k in range(9):
        y = 128 + k * 17
        c.add("rect", box(C - 24, y, 11, 5), "gold", 4, 3, "bevel", False, None, 1, True)
        c.glow("rect", box(C - 16.5, y, 2.5, 3), "ember", True)
    for k in range(3):
        y = 136 + k * 30
        c.add("poly", [(C - 42, y - 12), (C - 55, y - 8), (C - 55, y + 10), (C - 42, y + 14)], "steel", 5, 4, "bevel", True, jacket, 1, True)
    c.guns += [(C - 17, 292), (C + 17, 292)]
    c.add("poly", [(C - 34, 4), (C - 58, 24), (C - 70, 70), (C - 60, 122), (C - 32, 138), (C + 32, 138), (C + 60, 122), (C + 70, 70), (C + 58, 24), (C + 34, 4)], "gunmetal", 7, 10)
    c.add("poly", [(C - 28, 12), (C - 48, 30), (C - 56, 68), (C - 40, 52), (C + 40, 52), (C + 56, 68), (C + 48, 30), (C + 28, 12)], "crimson", 3, 5, "bevel", False)
    for k in range(4):
        c.groove([(C - 26, 20 + k * 8), (C + 26, 20 + k * 8)], 1.6, 2)
    c.tank(C - 46, 90, 8, 15, "ember", cap, True)
    c.add("ellipse", box(C, 86, 29), "obsidian", -1, 2, "bevel", False, heart)
    c.add("ring", box(C, 86, 26), "gold", 5, 2, "bevel", False, None, 6)
    c.glow("ellipse", box(C, 86, 14), "ember")
    c.add("rect", (C - 9, 114, C + 9, 140), "obsidian", -4, 2, "bevel", False)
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


def splinter():
    c = Cv(570, 300)
    C, cy, n = c.c, 144, 14
    c.part("core")
    eye = c.part("eye", parent="core", critical=.45)
    fuel = [c.part("cell_%d" % k, parent="core", explosive=12) for k in range(4)]
    for k in range(n):  # blades all round, long and short in turn; each on a thin stem
        t = 2 * math.pi * (k + .5) / n
        ux, uy = math.cos(t), math.sin(t)
        reach = 1 if k % 2 else .76
        tip = (C + ux * 282 * reach, cy + uy * 142 * (reach if abs(uy) < .9 else 1))
        d = (tip[0] - C, tip[1] - cy)
        far = math.hypot(*d)
        u, w = (d[0] / far, d[1] / far), 15 + far * .035
        v = (-u[1], u[0])

        def at(q, e=0.0):
            return C + u[0] * q + v[0] * e, cy + u[1] * q + v[1] * e
        sh = c.part("blade_%d" % k, parent="core", lift=1 / n, thrust=1 / n)
        a, m, b = 60, 60 + (far - 60) * .34, far
        c.add("line", [at(34), at(74)], "gunmetal", 3, 2, "bevel", True, sh, 6)
        for e in (-1, 1):  # a lit and a shaded facet
            c.add("poly", [at(a), at(m, w * e), at(b), at(m)], "ivory" if (v[0] * e * -.45 + v[1] * e * -.62) > 0 else "teal", 6, 9, "ridge", True, sh)
        c.add("line", [at(a + 10), at(b - 16)], "obsidian", .5, 1, "flat", False, None, 4)
        c.glow("line", [at(a + 12), at(b - 22)], "acid", False, 2)
        c.add("poly", [at(a - 6, -7), at(a + 10, -9), at(a + 10, 9), at(a - 6, 7)], "gold", 5, 3, "bevel", True, sh)
        c.guns.append(tip)
    c.add("poly", [pol(C, cy, 50, 15 + k * 30) for k in range(12)], "obsidian", 8, 9)
    c.add("ring", box(C, cy, 42), "gold", 4, 2, "bevel", False, None, 5)
    for k in range(4):
        c.tank(*pol(C, cy, 39, 45 + k * 90), 7, 7, "ember", fuel[k])
    c.add("ellipse", box(C, cy, 28), "teal", 5, 14, "dome", False, eye)
    c.glow("poly", [(C, cy - 20), (C - 10, cy), (C, cy + 20), (C + 10, cy)], "acid")
    return c.done()


def revolver():
    c = Cv(600, 316)
    C, cy = c.c, 138
    c.part("yoke")
    pin = c.part("firing_pin", parent="yoke", critical=.45)
    drum = c.part("drum", parent="yoke")
    cham = [c.part("chamber_%d" % k, parent="drum", explosive=13) for k in range(6)]
    wing, tip = c.pair("wing", parent="yoke", lift=.35, thrust=.2), c.pair("wingtip", parent="wing_", lift=.15, thrust=.3)
    brl, lip = c.part("barrel", parent="yoke"), c.pair("cheek", parent="yoke", armor=5)
    edge = c.pair("wing_plate", parent="wing_", armor=5)
    c.add("poly", [(C - 100, 62), (C - 190, 44), (C - 296, 84), (C - 286, 116), (C - 206, 122), (C - 104, 176)], "gunmetal", 5, 9, "bevel", True, wing, 1, True)
    c.add("poly", [(C - 112, 78), (C - 188, 62), (C - 250, 84), (C - 200, 100), (C - 114, 136)], "crimson", 3, 5, "bevel", False, None, 1, True)
    for k in range(5):
        c.groove([(C - 126 - k * 24, 68 + k), (C - 134 - k * 24, 132 - k * 7)], 1.3, 1, True)
    c.add("poly", [(C - 112, 184), (C - 206, 132), (C - 272, 124), (C - 268, 138), (C - 204, 150), (C - 114, 200)], "steel", 4, 4, "bevel", True, edge, 1, True)
    c.add("poly", [(C - 262, 52), (C - 288, 66), (C - 298, 120), (C - 288, 190), (C - 274, 214), (C - 260, 186), (C - 254, 112)], "steel", 7, 9, "bevel", True, tip, 1, True)
    c.glow("line", [(C - 284, 66), (C - 262, 57)], "ember", True, 4)
    c.glow("line", [(C - 275, 140), (C - 275, 192)], "red", True, 3)
    c.gun(C - 170, 104, 26, c.pair("wing_gun", parent="wing_"), True, 9, "gold")
    c.guns += [(C - 274, 212), (C + 274, 212)]
    c.add("ellipse", box(C, cy, 134), "gunmetal", 5, 8)  # yoke, with the drum turning inside
    for k in range(24):
        c.groove([pol(C, cy, 121, k * 15), pol(C, cy, 133, k * 15)], 1.3)
    c.add("poly", [(C - 34, 250), (C + 34, 250), (C + 28, 300), (C + 36, 302), (C + 36, 314), (C - 36, 314), (C - 36, 302), (C - 28, 300)], "steel", 7, 8, "bevel", True, brl)
    c.add("rect", (C - 14, 252, C + 14, 316), "obsidian", -5, 2, "bevel", False)
    c.guns += [(C - 20, 312), (C + 20, 312)]
    c.add("poly", arc_poly(116, 140, 100, 140, C, cy), "steel", 5, 4, "bevel", True, lip, 1, True)
    c.add("ellipse", box(C, cy, 117), "obsidian", -3, 2, "bevel", False)
    c.add("ellipse", box(C, cy, 112), "steel", 10, 18, "dome", False, drum)
    for k in range(6):
        a = 90 + k * 60
        x, y = pol(C, cy, 113, a + 30)  # flutes between the chambers
        c.add("ellipse", box(x, y, 19), "obsidian", -4, 5, "bevel", False)
        x, y = pol(C, cy, 71, a)
        c.add("ellipse", box(x, y, 31), "gold", 2, 3, "bevel", False, cham[k])
        c.add("ellipse", box(x, y, 26), "obsidian", -4, 3, "bevel", False)
        mat = ("red", "plasma", "ember", "acid", "magenta", "ember")[k]
        c.glow("ring", box(x, y, 21), mat, False, 3)
        for i in range((1, 3, 6, 5, 2, 4)[k]):  # what is loaded: one to six rounds
            n = (1, 3, 6, 5, 2, 4)[k]
            c.glow("ellipse", box(*pol(x, y, 0 if n == 1 else 11, a + i * 360 / n), 8 if n == 1 else 3.6), mat)
    c.add("poly", [pol(C, cy, 37, k * 60) for k in range(6)], "gunmetal", 5, 5, "bevel", False, pin)
    c.add("ellipse", box(C, cy, 24), "crimson", 6, 12, "dome", False)
    c.glow("ellipse", box(C, cy, 9), "ember")
    return c.done()


def vise():
    c = Cv(800, 318)
    C = c.c
    c.part("engine")
    heart = c.part("heart", parent="engine", critical=.45)
    pis = [c.pair("piston_%d" % k, parent="engine") for k in range(2)]
    jaw = c.pair("jaw", parent="piston_0_", lift=.4, thrust=.4)
    end = c.pair("jaw_end", parent="jaw_", lift=.1, thrust=.1)
    teeth, back = [c.pair("tooth_%d" % k, parent="jaw_" if k < 3 else "jaw_end_", armor=5) for k in range(5)], c.pair("jaw_back", parent="jaw_", armor=5)
    oil, pack = c.pair("oil", parent="engine", explosive=15), c.pair("cell", parent="jaw_", explosive=20)
    for k, y in enumerate((52, 112)):  # polished rods in their cylinders
        c.add("rect", (C - 270, y - 7, C - 60, y + 7), "ivory", 7, 7, "dome", True, pis[k], 1, True)
        c.add("rect", (C - 172, y - 14, C - 60, y + 14), "gunmetal", 7, 12, "dome", True, pis[k], 1, True)
        for x in (C - 168, C - 130, C - 92):
            c.add("rect", (x - 4, y - 16, x + 4, y + 16), "crimson", 3, 2, "bevel", True, pis[k], 1, True)
    c.add("poly", [(C - 250, 14), (C - 352, 8), (C - 396, 62), (C - 396, 214), (C - 358, 312), (C - 300, 316), (C - 262, 270), (C - 250, 180)], "gunmetal", 8, 14, "bevel", True, jaw, 1, True)
    c.post += [("rect", (0, 214, C - 230, 318), end[0], 1), ("rect", (C + 230, 214, c.w, 318), end[1], 1)]
    c.add("poly", [(C - 268, 32), (C - 344, 28), (C - 374, 72), (C - 374, 196), (C - 336, 282), (C - 300, 284), (C - 276, 250), (C - 268, 176)], "crimson", 3, 6, "bevel", False, None, 1, True)
    c.add("poly", [(C - 284, 48), (C - 336, 44), (C - 356, 80), (C - 356, 190), (C - 326, 262), (C - 304, 262), (C - 288, 236), (C - 284, 170)], "gunmetal", 3, 6, "bevel", False, None, 1, True)
    for k in range(6):
        c.add("line", [(C - 350, 172 + k * 11), (C - 294, 172 + k * 11)], "ember" if k % 2 else "obsidian", -1, 1, "flat", False, None, 4, True)
    c.add("poly", [(C - 386, 74), (C - 400, 86), (C - 400, 196), (C - 386, 206)], "steel", 5, 4, "bevel", True, back, 1, True)
    for k in range(5):  # teeth
        y = 34 + k * 56
        c.add("poly", [(C - 262, y - 6), (C - 236, y + 2), (C - 214, y + 24), (C - 236, y + 46), (C - 262, y + 50)], "steel", 7, 8, "ridge", True, teeth[k], 1, True)
    c.tank(C - 320, 108, 16, 26, "ember", pack, True)
    c.gun(C - 330, 276, 24, c.pair("claw_gun", parent="jaw_end_"), True, 10, "gold")
    c.gun(C - 306, 62, 18, c.pair("jaw_gun", parent="jaw_"), True, 8)
    c.add("poly", [(C - 48, 6), (C - 78, 30), (C - 82, 128), (C - 50, 172), (C + 50, 172), (C + 82, 128), (C + 78, 30), (C + 48, 6)], "gunmetal", 9, 11)
    c.add("poly", [(C - 40, 16), (C - 62, 36), (C - 64, 74), (C + 64, 74), (C + 62, 36), (C + 40, 16)], "crimson", 3, 5, "bevel", False)
    for x in (C - 28, C, C + 28):
        c.glow("rect", box(x, 12, 9, 3), "ember")
    for k in range(4):
        c.groove([(C - 44, 32 + k * 9), (C + 44, 32 + k * 9)], 1.6, 2)
    c.tank(C - 56, 110, 8, 18, "ember", oil, True)
    c.add("ellipse", box(C, 122, 36), "obsidian", 1, 3, "bevel", False, heart)
    c.add("ring", box(C, 122, 32), "gold", 4, 2, "bevel", False, None, 5)
    c.glow("ellipse", box(C, 122, 19), "red")
    c.paint("line", [(C - 32, 122), (C + 32, 122)], "obsidian", False, 3)
    c.paint("line", [(C, 90), (C, 154)], "obsidian", False, 3)
    return c.done()


def pendulum():
    c = Cv(640, 400)
    C, py = c.c, 72
    c.part("mount")
    piv = c.part("bearing", parent="mount", critical=.45)
    wing, pod = c.pair("wing", parent="mount", lift=.35), c.pair("engine", parent="wing_", lift=.15, thrust=.5)
    arm = [c.part("arm_%d" % k, parent="bearing" if k == 0 else "arm_%d" % (k - 1)) for k in range(4)]
    head, edge = c.part("blade", parent="arm_3"), c.part("edge", parent="blade", armor=6)
    guard, fuel, cell = c.pair("guard", parent="mount", armor=5), c.pair("tank", parent="wing_", explosive=17), c.part("blade_cell", parent="blade", explosive=20)
    A = 118.0  # where the swing is, deg

    def at(d, e=0.0):
        a = math.radians(A)
        return C + math.cos(a) * d - math.sin(a) * e, py + math.sin(a) * d + math.cos(a) * e
    c.add("poly", [(C - 40, 34), (C - 150, 22), (C - 252, 54), (C - 262, 82), (C - 150, 92), (C - 40, 116)], "teal", 5, 9, "bevel", True, wing, 1, True)
    c.add("poly", [(C - 50, 46), (C - 150, 34), (C - 226, 58), (C - 150, 66), (C - 50, 76)], "gunmetal", 3, 4, "bevel", False, None, 1, True)
    for k in range(7):
        c.groove([(C - 74 - k * 22, 40), (C - 80 - k * 22, 88)], 1.2, 1, True)
    c.add("poly", [(C - 236, 26), (C - 262, 30), (C - 282, 70), (C - 274, 124), (C - 258, 144), (C - 244, 120), (C - 236, 76)], "steel", 7, 9, "bevel", True, pod, 1, True)
    c.glow("line", [(C - 260, 32), (C - 238, 29)], "plasma", True, 4)
    c.guns += [(C - 258, 142), (C + 258, 142)]
    c.gun(C - 196, 76, 24, c.pair("wing_gun", parent="wing_"), True, 9, "gold")
    c.tank(C - 118, 60, 16, 10, "ember", fuel, True)
    c.add("poly", [(C - 34, 4), (C - 58, 30), (C - 62, 96), (C - 36, 122), (C + 36, 122), (C + 62, 96), (C + 58, 30), (C + 34, 4)], "gunmetal", 7, 10)
    for x in (C - 18, C + 18):
        c.glow("rect", box(x, 8, 9, 3), "plasma")
    c.add("poly", arc_poly(44, 60, 150, 205, C, py), "steel", 6, 5, "bevel", True, guard, 1, True)
    for k in range(4):  # the arm: a girder of four links, each a place to cut it
        d0, d1 = 26 + k * 50, 80 + k * 50
        for e in (-9, 9):
            c.add("line", [at(d0, e), at(d1, e)], "steel", 6, 3, "bevel", True, arm[k], 7)
        for i in range(4):
            c.add("line", [at(d0 + 4 + i * 13, -9), at(d0 + 16 + i * 13, 9)], "gunmetal", 3, 2, "bevel", True, arm[k], 4)
        if k:
            c.add("ellipse", box(*at(d0 + 2), 14), "gold", 6, 7, "dome", True, arm[k])
            c.glow("ellipse", box(*at(d0 + 2), 4), "red")
    c.add("ellipse", box(C, py, 40), "obsidian", 2, 3, "bevel", False, piv)
    c.add("ellipse", box(C, py, 35), "gold", 6, 6, "bevel", False)
    for k in range(8):
        c.bolt(*pol(C, py, 29, k * 45))
    c.add("ellipse", box(C, py, 21), "obsidian", -2, 2, "bevel", False)
    c.glow("ellipse", box(C, py, 13), "plasma")
    # the blade: a great axe head, its edge along the circle it swings on
    c.add("poly", [at(214, -16), at(222, -40), at(232, -96), at(246, -128)] + [at(math.cos(t) * 304, math.sin(t) * 304) for t in [math.radians(-26 + k * 4) for k in range(14)]] + [at(246, 128), at(232, 96), at(222, 40), at(214, 16)], "teal", 8, 16, "bevel", True, head)
    c.add("poly", [at(230, -34), at(244, -88), at(262, -84)] + [at(math.cos(t) * 284, math.sin(t) * 284) for t in [math.radians(-15 + k * 3) for k in range(11)]] + [at(262, 84), at(244, 88), at(230, 34)], "gunmetal", 3, 5, "bevel", False)
    rim = [math.radians(-26 + k * 4) for k in range(14)]
    c.add("poly", [at(math.cos(t) * 306, math.sin(t) * 306) for t in rim] + [at(math.cos(t) * 292, math.sin(t) * 292) for t in reversed(rim)], "ivory", 5, 5, "ridge", True, edge)
    c.glow("line", [at(math.cos(t) * 288, math.sin(t) * 288) for t in rim[1:-1]], "plasma", False, 3)
    c.tank(*at(256), 14, 14, "ember", cell)
    c.guns += [at(254, -92), at(254, 92)]
    return c.done()


def husk():
    c = Cv(620, 318)
    C = c.c
    c.part("fighter")
    pit = c.part("cockpit", parent="fighter", critical=.5)
    fw = c.pair("fighter_wing", parent="fighter", lift=.5, thrust=.5)
    mid = c.pair("cruiser", parent="fighter")
    mw, mf, mp = c.pair("cruiser_wing", parent="cruiser_"), c.pair("cruiser_tank", parent="cruiser_", explosive=13), c.pair("cruiser_plate", parent="cruiser_wing_", armor=5)
    out = c.pair("hull", parent="cruiser_")
    ow, ot = c.pair("hull_wing", parent="hull_"), c.pair("hull_tip", parent="hull_wing_")
    of, op, bow = c.pair("hull_tank", parent="hull_wing_", explosive=19), c.pair("hull_plate", parent="hull_wing_", armor=5), c.pair("bow_plate", parent="hull_", armor=6)
    # the dreadnought
    c.add("poly", [(C - 96, 40), (C - 210, 70), (C - 300, 140), (C - 306, 196), (C - 270, 214), (C - 190, 190), (C - 96, 226)], "gunmetal", 6, 12, "bevel", True, ow, 1, True)
    c.post += [("rect", (0, 0, C - 228, 318), ot[0], 1), ("rect", (C + 228, 0, c.w, 318), ot[1], 1)]
    c.add("poly", [(C - 104, 60), (C - 206, 88), (C - 278, 146), (C - 200, 150), (C - 104, 176)], "steel", 3, 6, "bevel", False, None, 1, True)
    for k in range(6):
        c.groove([(C - 118 - k * 24, 66 + k * 9), (C - 122 - k * 24, 172 - k * 5)], 1.3, 1, True)
    c.add("poly", [(C - 106, 232), (C - 190, 200), (C - 266, 224), (C - 262, 238), (C - 188, 220), (C - 104, 256)], "steel", 5, 5, "bevel", True, op, 1, True)
    c.add("poly", [(C, 8), (C - 60, 4), (C - 104, 34), (C - 112, 220), (C - 60, 290), (C, 316), (C + 60, 290), (C + 112, 220), (C + 104, 34), (C + 60, 4)], "gunmetal", 9, 12, "bevel")
    c.post += [("rect", (C - 112, 0, C, 318), out[0], 1), ("rect", (C, 0, C + 112, 318), out[1], 1)]
    for x in (C - 78, C - 46):
        c.glow("rect", box(x, 14, 10, 4), "ember", True)
    c.add("poly", [(C, 316), (C - 60, 290), (C - 88, 252), (C - 60, 262), (C, 292)], "steel", 5, 6, "bevel", True, bow, 1, True)
    c.tank(C - 160, 128, 20, 13, "ember", of, True)
    c.gun(C - 214, 146, 28, c.pair("great_gun", parent="hull_wing_"), True, 12, "gold")
    c.gun(C - 128, 196, 26, c.pair("hull_gun", parent="hull_wing_"), True, 10, "gold")
    c.gun(C - 280, 178, 22, c.pair("tip_gun", parent="hull_tip_"), True, 8)
    # the cruiser docked in it
    c.add("poly", [(C, 30), (C - 78, 44), (C - 92, 120), (C - 84, 210), (C, 276), (C + 84, 210), (C + 92, 120), (C + 78, 44)], "obsidian", -7, 3, "bevel", False)
    c.add("poly", [(C - 30, 62), (C - 70, 66), (C - 84, 124), (C - 76, 196), (C - 62, 200), (C - 50, 160), (C - 30, 176)], "teal", 9, 8, "bevel", True, mw, 1, True)
    c.add("poly", [(C - 74, 126), (C - 79, 150), (C - 72, 190), (C - 64, 190), (C - 64, 126)], "ivory", 3, 3, "bevel", True, mp, 1, True)
    c.add("poly", [(C, 38), (C - 34, 48), (C - 42, 120), (C - 36, 220), (C, 266), (C + 36, 220), (C + 42, 120), (C + 34, 48)], "teal", 10, 9, "bevel", True)
    c.post += [("poly", [(C, 38), (C - 34, 48), (C - 42, 120), (C - 36, 220), (C, 266)], mid[0], 1), ("poly", [(C, 38), (C + 34, 48), (C + 42, 120), (C + 36, 220), (C, 266)], mid[1], 1)]
    for x in (C - 16, C + 16):
        c.glow("rect", box(x, 50, 9, 3), "plasma")
    c.tank(C - 60, 94, 8, 13, "ember", mf, True)
    c.gun(C - 27, 218, 20, c.pair("cruiser_gun", parent="cruiser_"), True, 6, "ivory")
    # and the fighter in that
    c.add("poly", [(C, 84), (C - 27, 92), (C - 34, 150), (C - 26, 196), (C, 214), (C + 26, 196), (C + 34, 150), (C + 27, 92)], "obsidian", -8, 3, "bevel", False)
    c.add("poly", [(C - 6, 104), (C - 28, 98), (C - 31, 140), (C - 20, 176), (C - 6, 160)], "crimson", 9, 5, "bevel", True, fw, 1, True)
    c.add("poly", [(C, 92), (C - 10, 100), (C - 12, 150), (C, 208), (C + 12, 150), (C + 10, 100)], "crimson", 13, 7, "bevel", True)
    c.post.append(("poly", [(C, 92), (C - 10, 100), (C - 12, 150), (C, 208), (C + 12, 150), (C + 10, 100)], 1, 1))
    c.add("ellipse", box(C, 152, 6, 14), "glass", 4, 5, "dome", True, pit)
    c.glow("rect", box(C, 98, 6, 3), "red")
    c.glow("line", [(C - 25, 104), (C - 27, 140)], "red", True, 2)
    c.guns += [(C - 20, 174), (C + 20, 174)]
    return c.done()


def blacksun():
    c = Cv(420, 318)
    C, cy = c.c, 158
    c.part("cage")
    heart = c.part("heart", parent="cage", critical=.4)
    shell = [c.part("shell_%d" % k, parent="cage") for k in range(12)] + [c.part("cap_%d" % k, parent="shell_%d" % (k * 2)) for k in range(6)]
    claw = [c.part("flare_%d" % k, parent="cage", lift=1 / 8, thrust=1 / 8) for k in range(8)]
    plate, fuel = [c.part("hood_%d" % k, parent="flare_%d" % k, armor=5) for k in range(8)], [c.part("cell_%d" % k, parent="cage", explosive=12) for k in range(4)]
    R = 112
    for k in range(8):  # flares: hooked arms round the sun, all bent the same way
        a = 22.5 + k * 45
        sx = 1.42 if k in (0, 3, 4, 7) else 1.05
        q = [pol(0, 0, R + d, a + b) for d, b in ((-6, 0), (14, 1), (30, 5), (42, 12), (48, 22))]
        q = curve([(C + (x - 0) * (1 + (sx - 1) * i / 4), cy + y * (1 if i < 3 else .97)) for i, (x, y) in enumerate(q)], 24)
        for i, (x, y) in enumerate(q):
            c.add("ellipse", box(x, y, 13 - i * .47), "steel", .5 if i else 4, 12 - i * .45, "dome", True, claw[k])
        c.glow("line", q[3:20], "ember", False, 3)
        c.add("poly", arc_poly(R + 2, R + 17, a - 10, a + 9, C, cy), "gunmetal", 7, 5, "bevel", True, plate[k])
        c.guns.append(q[-2])
    c.add("ellipse", box(C, cy, R + 7), "gunmetal", 6, 6)
    for k in range(36):
        c.groove([pol(C, cy, R, k * 10), pol(C, cy, R + 7, k * 10)], 1.2)
    c.glow("ellipse", box(C, cy, R - 1), "ember")
    c.add("ellipse", box(C, cy, R - 3), "obsidian", 20, R * .95, "dome", False)
    for k in range(12):
        c.post.append(("poly", arc_poly(60, R - 1, k * 30, k * 30 + 30, C, cy), shell[k], 1))
        c.groove([pol(C, cy, 61, k * 30), pol(C, cy, R - 4, k * 30)], 3, 2)
        c.add("poly", arc_poly(70, R - 13, k * 30 + 6, k * 30 + 24, C, cy), "gunmetal", 1.5, 3, "bevel", False)
    for k in range(6):
        c.post.append(("poly", arc_poly(24, 60, k * 60, k * 60 + 60, C, cy), shell[12 + k], 1))
        c.groove([pol(C, cy, 25, k * 60), pol(C, cy, 59, k * 60)], 3, 2)
        c.add("poly", arc_poly(32, 52, k * 60 + 10, k * 60 + 50, C, cy), "gunmetal", 1.5, 3, "bevel", False)
    c.add("ring", box(C, cy, 62), None, -4, 1, "flat", False, None, 3)
    for k in range(4):
        c.tank(*pol(C, cy, R + 4, k * 90), 8, 8, "ember", fuel[k])
    c.add("ellipse", box(C, cy, 24), "crimson", 2, 4, "bevel", False, heart)
    c.add("ellipse", box(C, cy, 18), "obsidian", -2, 2, "bevel", False)
    c.glow("ellipse", box(C, cy, 11), "ember")
    # what shows where the shell is gone: the fire inside
    un = Image.new("RGBA", (c.w, c.h), (0, 0, 0, 0))
    px, ramp = un.load(), [hs.hexc(v) for v in hs.GLOWS["ember"]]
    for y in range(c.h):
        for x in range(c.w):
            d = math.hypot(x - C, y - cy)
            if d < R - 1:
                w = 4.6 - 3 * d / R + .45 * (math.sin(x * .13 + 1.7 * math.sin(y * .071)) + math.sin(y * .11 + 1.9 * math.sin(x * .057 + 1))) + (hs.BAYER[y % 4][x % 4] / 16 - .5)
                px[x, y] = ramp[max(1, min(4, round(w)))] + (255,)
    c.under = un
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
        x0, y0, x1, y1 = x0 - 10, y0 - 10, x1 + 10, y1 + 10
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
    def wake(d):  # each hull cuts its own wake
        for x, y, w in ((304, 215, 1), (480, 235, 1.4), (656, 215, 1)):
            for _ in range(int(420 * w)):
                t = s.rng.random()
                e = s.rng.choice((-1, 1)) * (16 * w + t * 62 * w) + s.rng.gauss(0, 5)
                d.rectangle(box(x + e, y - t * 215, s.rng.choice((1, 1, 2))), fill=s.rng.choice(SPLASH) + (int(210 * (1 - t * .7)),))
    s.layer(wake)
    s.sprite(boss, 480, 158, .6)
    for x, y, x0 in ((262, 372, 288), (350, 420, 322), (612, 398, 638), (706, 350, 672)):  # torpedoes run under the surface
        for k in range(26):
            t = k / 26
            s.disc(x0 + (x - x0) * t + s.rng.gauss(0, 2), 230 + (y - 230) * t, 2 + 3 * t, 3, (196, 232, 242), int(40 + 130 * t))
        s.disc(x, y, 7, 15, (6, 18, 32), 220, 1)
        s.disc(x, y + 7, 3, 4, SHOT, 255)
        s.ring(x, y + 8, 14, 14, SHOT, 190, 1)
    for x, y, r in ((430, 372, 40),):  # one has just come up
        s.disc(x, y, r * .6, r * .5, (225, 242, 248), 190, 5)
        s.ring(x, y, r, r * .8, (220, 240, 248), 180, 3)
        s.spray(x, y, r * 1.5, SPLASH, 170)
    s.sprite(me, 520, 452, .6)
    for x, y in ((470, 330), (490, 356), (560, 318)):
        s.shot(x, y, .1, 1)


def s_earth(s, boss, me):
    rng = s.rng

    def trench(d):  # the last slug's furrow, straight across the land
        for y in range(150, SH, 2):
            x, w = 268 - (y - 150) * .16, 21 + rng.randint(-4, 4)
            d.rectangle((x - w - 8, y, x + w + 8, y + 2), fill=(92, 70, 48, 220))
            d.rectangle((x - w, y, x + w, y + 2), fill=rng.choice(((36, 25, 20), (46, 32, 24), (28, 20, 18))) + (255,))
            if rng.random() < .5:
                q = x + rng.randint(-12, 12)
                d.rectangle((q, y, q + 3, y + 2), fill=rng.choice(((255, 150, 50), (232, 84, 28), (255, 208, 110))) + (255,))
    s.layer(trench)
    for y in range(170, SH, 46):
        s.disc(268 - (y - 150) * .16, y, 24, 18, (255, 120, 30), 60, 8)
        s.disc(284 - (y - 150) * .16, y - 14, 20, 14, (30, 28, 30), 90, 7)
    s.sprite(boss, 480, 156)
    gold = (255, 176, 70)
    s.layer(lambda d: d.polygon([(466, 320), (494, 320), (500, SH), (460, SH)], fill=gold + (52,)))
    for x in (460, 500):  # where the next one goes
        s.layer(lambda d: [d.line([(x, k), (x, k + 8)], fill=SHOT + (230,), width=2) for k in range(322, SH, 16)])
    for y in (138, 168, 202, 238):  # the slug climbing the coils, faster and faster
        s.disc(480, y, 9, 5, gold, 120, 2)
    s.line([(480, 210), (480, 290)], gold, 6, 9)
    s.disc(480, 288, 12, 18, (255, 246, 214), 255, 1)
    for k in range(8):
        s.bolt((468, 150 + k * 18), (492, 154 + k * 18), gold, 4, 1)
    s.sprite(me, 562, 458)
    for x, y, vx in ((372, 262, -.2), (356, 330, -.25), (600, 300, .1), (606, 362, .1), (716, 300, 0), (244, 286, 0)):
        s.shot(x, y, vx, 1)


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
    c, acid = boss.cv, (180, 255, 106)
    away = ("blade_2", "blade_4", "blade_6")
    s.sprite(without(c, boss, away), 480, 150, 0)
    for name, x, y in zip(away, (612, 385, 285), (385, 395, 345)):  # blades thrown down marked lines
        p = [i for i, q in enumerate(c.parts) if q["name"] == name][0] + 1
        cells = [(i, j) for j in range(c.h) for i in range(c.w) if c.P[j][i] == p]
        x0, y0 = min(q[0] for q in cells), min(q[1] for q in cells)
        im = without(c, boss, {q["name"] for q in c.parts} - {name}).crop((x0, y0, max(q[0] for q in cells) + 1, max(q[1] for q in cells) + 1))
        tip = c.guns[int(name[6:])]
        ang = math.degrees(math.atan2(tip[1] - 144, tip[0] - c.c))
        aim = math.degrees(math.atan2(y - 150, x - 480)) * .35 + 90 * .65
        im = im.rotate(ang - aim, Image.NEAREST, expand=True)
        u = pol(0, 0, 1, aim)
        s.layer(lambda d: [d.line([(x + u[0] * k, y + u[1] * k), (x + u[0] * (k + 8), y + u[1] * (k + 8))], fill=SHOT + (210,), width=2) for k in range(60, 420, 16)])
        s.line([(x - u[0] * 120, y - u[1] * 120), (x, y)], acid, 3, 8)
        s.sprite(im, x, y, 0)
        q = (x + u[0] * 62, y + u[1] * 62)  # glowing with the heat of the fall
        s.layer(lambda d: d.arc(box(*q, 20), aim - 80, aim + 80, fill=(255, 190, 110, 230), width=3))
    s.sprite(me, 488, 458, 0)
    for x, y in ((452, 330), (520, 345), (690, 300), (742, 262), (218, 262)):
        s.shot(x, y)


def s_wastes(s, boss, me):
    s.sprite(boss, 480, 150)
    for i, x in enumerate((285, 372, 455, 505, 588, 675)):
        for k in range(3):
            s.shot(x + (480 - x) * (.12 + k * .13), 290 + k * 62 + abs(i - 2.5) * 9, (480 - x) / 420, 1)
    s.sprite(me, 560, 462)


def s_revolver(s, boss, me):
    s.sprite(boss, 480, 160)
    s.layer(lambda d: [d.arc(box(480, 140, 152), a, a + 9, fill=(255, 196, 92, 230), width=3) for a in range(196, 262, 15)])  # it turns a chamber on
    s.layer(lambda d: d.polygon([pol(480, 140, 162, 274), pol(480, 140, 142, 274), pol(480, 140, 152, 284)], fill=(255, 196, 92, 255)))
    s.disc(480, 322, 40, 26, (255, 120, 70), 190, 9)  # a single great shell out of the barrel, and the case it left
    s.line([(480, 322), (480, 392)], (255, 150, 80), 12, 14)
    s.disc(480, 400, 17, 24, (232, 42, 36), 255, 1)
    s.disc(480, 398, 9, 15, (255, 224, 208), 255, 1)
    s.layer(lambda d: [d.line([(x, k), (x, k + 8)], fill=SHOT + (220,), width=2) for x in (444, 516) for k in range(330, SH, 16)])
    for x, y, vx in ((305, 270, -.1), (322, 330, -.1), (655, 270, .1), (640, 330, .1), (206, 300, 0), (754, 300, 0)):
        s.shot(x, y, vx, 1)
    s.sprite(me, 590, 455)


def s_vise(s, boss, me):
    s.layer(lambda d: d.rectangle((246, 180, 714, SH), fill=SHOT + (26,)))
    for m in (-1, 1):  # the jaws rush in from the sides
        for k in range(9):
            y, x = 60 + k * 30, 480 + m * 398
            s.layer(lambda d: d.line([(x, y), (x + m * s.rng.randint(24, 74), y)], fill=(210, 224, 244, 130), width=2))
        for k in range(3):
            x = 480 + m * (188 - k * 26)
            s.layer(lambda d: d.line([(x, 262), (x - m * 13, 276), (x, 290)], fill=SHOT + (240 - k * 60,), width=4))
    s.sprite(boss, 480, 160)
    for x, y in ((398, 330), (562, 330), (440, 385), (520, 385)):
        s.shot(x, y)
    for x, y in ((165, 370), (178, 440), (782, 370), (795, 440)):
        s.shot(x, y)
    s.sprite(me, 480, 455)
    s.line([(480, 422), (480, 156)], (120, 220, 255), 2, 3)  # between the jaws the way to the heart is open
    s.spray(480, 150, 16, [(255, 255, 255), (255, 190, 120)], 40)


def s_pendulum(s, boss, me):
    px, py = 480, 72
    for k in range(16):  # the swing behind the blade
        a = 112 - k * 3.6
        s.layer(lambda d: d.arc(box(px, py, 300), a - 27, a + 22, fill=(110, 215, 255, 100 - k * 6), width=16))
    s.layer(lambda d: [d.arc(box(px, py, 306), a, a + 2.4, fill=SHOT + (220,), width=3) for a in range(148, 184, 5)])
    s.sprite(boss, 480, 200)
    for x, y in ((222, 215), (222, 270), (738, 215), (738, 270), (676, 190), (690, 330)):
        s.shot(x, y)
    s.sprite(me, 640, 448)


def s_husk(s, boss, me):
    s.sprite(boss, 480, 162)
    for x, y in ((266, 210), (270, 262), (276, 322), (350, 262), (360, 322), (372, 390), (610, 262), (600, 322), (588, 390), (694, 210), (690, 262), (684, 322), (200, 240), (760, 240), (453, 330), (507, 330)):
        s.shot(x, y, (480 - x) / 900, 1)
    s.sprite(me, 480, 455)


def s_blacksun(s, boss, me):
    c = boss.cv
    s.im = Image.blend(s.im, Image.new("RGBA", s.im.size, (2, 2, 7, 255)), .8)  # it has put the city's lights out
    hot, gone = (255, 176, 84), ("shell_2", "shell_3", "shell_7", "cap_1", "shell_11")
    lit = background("alien_city")
    shafts = Image.new("L", (SW, SH), 0)
    d = ImageDraw.Draw(shafts)
    for a0, a1 in ((60, 120), (210, 240), (330, 360)):  # every hole you make in it lets light out
        d.polygon([(480, 164)] + [pol(480, 164, 620, a) for a in range(a0 + 3, a1 - 2, 3)], fill=190)
    d.ellipse(box(480, 164, 190), fill=90)
    shafts = shafts.filter(ImageFilter.GaussianBlur(7))
    s.im.paste(Image.blend(lit, Image.new("RGBA", lit.size, hot + (255,)), .34), (0, 0), shafts)
    s.disc(480, 164, 150, 142, hot, 110, 22)
    im = c.under.copy()
    im.alpha_composite(without(c, boss, gone))
    s.sprite(im, 480, 164, 0)
    for x, y in ((150, 330), (232, 424), (318, 300), (742, 300), (806, 420), (690, 452), (420, 340), (548, 360)):
        s.shot(x, y)
    s.sprite(me, 505, 452, .6)


BOSSES = {  # stage: name, line, drawing, scene, parts lost at each step (with their children), what the steps are
    "ocean": ("TRIDENT", "Three warships on one pair of foils. Its torpedoes run under the water: watch the wakes, they surface beside you.", trident, s_ocean,
              ("hull_l", "tank_r"), ("foil_l", "hull_r", "keel_tank_l", "aft_foil_l"),
              "Cut a foil and that hull sails on alone, ramming", "The middle ship is left, fast, with its bridge bare"),
    "earth": ("SUNDER", "A gun with a ship around it. The coils light up one by one, then the slug ploughs a burning trench through the land.", sunder, s_earth,
              ("muzzle_l", "wing_cell_r", "pod_r"), ("rail_l", "rail_r", "wing_l", "pod_r", "capacitor_r", "wing_cell_r"),
              "With one rail short, the slugs fly crooked", "No rails: the chamber lies open and overheats"),
    "clouds": ("THUNDERHEAD", "Five gas cells and four storm coils. Lightning falls from each coil; one gap is safe.", thunderhead, s_clouds,
               ("cell_out_l", "coil_in_r"), ("cell_in_l", "cell_out_r", "coil_in_r"),
               "Each cell lost sinks it deeper into the clouds", "Few coils left: it strikes faster, listing"),
    "edge_of_space": ("HELIOS", "Six mirror sails feed sunlight to one lens. The beam sweeps; the sails glance your rounds away.", helios, s_edge,
                      ("sail_0_l", "sail_2_r"), ("sail_0_l", "sail_1_l", "sail_2_l", "sail_2_r", "sail_0_r", "tank_l"),
                      "Cut sails at the hub: each makes the beam thinner", "With one sail left it burns blindly around itself"),
    "space": ("ORRERY", "Two rings turning against each other. Shoot the heart when their gaps line up; it flings asteroids.", orrery, s_space,
              ("outer_0", "moon_2", "inner_1"), ("outer_0", "outer_1", "outer_2", "inner_1", "cell_0"),
              "Pieces of ring drift off as new cover, and hazards", "A bare heart pulls you and your shots in"),
    "alien_descent": ("SPLINTER", "Fourteen blades round an eye. It throws them down marked lines and calls them back; until then its side is open.", splinter, s_descent,
                      ("blade_1", "blade_3", "blade_4", "blade_9", "cell_0"), tuple("blade_%d" % k for k in (0, 1, 2, 3, 4, 6, 8, 9, 10, 12)) + ("cell_0", "cell_2"),
                      "Blades shot on the way never come back", "Few blades: it folds them into a spear and dives"),
    "alien_wastes": ("CRESCENT", "", None, s_wastes, (), (), "", ""),  # in the game already: only its scene, no sheet
}
FINALS = {  # five to choose from for the last stage, the alien city; the same columns
    "final_1": ("REVOLVER", "Six chambers, six weapons. The drum clicks round and whatever sits at the barrel fires next.", revolver, s_revolver,
                ("chamber_1", "chamber_4", "wingtip_r"), ("chamber_1", "chamber_2", "chamber_4", "chamber_5", "wing_l", "wing_plate_r"),
                "Blow a chamber: that turn is a click, and a breather", "Last rounds: it spins and fires without aiming"),
    "final_2": ("VISE", "Two jaws as tall as half the screen slam together on you. Only while they are open is the heart in reach.", vise, s_vise,
                ("tooth_1_l", "tooth_2_l", "cell_r", "tooth_3_r"), ("piston_0_l", "piston_1_l", "tooth_1_r", "cell_r"),
                "Knock teeth out and there is a gap to stand in", "One jaw off its pistons: the other swings wild"),
    "final_3": ("PENDULUM", "A blade on a long arm swings back and forth, and with every hit faster and lower. Find the rhythm.", pendulum, s_pendulum,
                ("engine_l", "tank_r", "edge"), ("blade", "wing_l", "arm_3"),
                "Without its edge the blade shoves, but can't cut", "Cut the arm mid-swing: the blade flies off, ahead"),
    "final_4": ("HUSK", "A dreadnought. Inside it a cruiser. Inside that a fighter as quick as you, with your own weapons.", husk, s_husk,
                ("hull_l", "hull_r"), ("cruiser_l", "cruiser_r"),
                "The wreck breaks open and the cruiser flies out", "Last phase, a duel: one small red ship against you"),
    "final_5": ("BLACK SUN", "It puts out the light: the screen goes dark. Every hole you shoot in its shell lets a beam of light out.", blacksun, s_blacksun,
                ("shell_2", "shell_3", "cap_1", "flare_1", "shell_8"), tuple("shell_%d" % k for k in (0, 1, 2, 3, 5, 6, 8, 9, 10)) + ("cap_2", "cap_4", "flare_1", "flare_6", "flare_4"),
                "The more you hit it, the more you can see", "Its fire is loose: now it's the light that burns"),
}


def without(c, img, lost):
    """The sprite with these parts simply missing."""
    ids = {i + 1 for i, p in enumerate(c.parts) if p["name"] in lost}
    im = img.copy()
    px = im.load()
    for y in range(c.h):
        for x in range(c.w):
            if max(c.P[y][x], 1) in ids:
                px[x, y] = (0, 0, 0, 0)
    return im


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
    if hasattr(c, "under"):
        im = c.under.copy()
        im.alpha_composite(out)
        return im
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
    place = "alien_city" if stage in FINALS else stage
    name, line, draw, scene, lost1, lost2, say1, say2 = (BOSSES | FINALS)[stage]
    if not draw:
        s = Scene(place, 5)
        scene(s, picture("enemies/crescent/sprite.png"), picture("player/sprite.png"))
        return s.im.convert("RGB").tobytes()
    c = draw()
    img = c.render()
    img.cv = c  # the scenes that show a part missing need it
    s = Scene(place, 5)
    scene(s, img, picture("player/sprite.png"))
    sheet = Image.new("RGBA", (SW, SH + 56 + 232), INK + (255,))
    sheet.paste(s.im, (0, 56))
    d = ImageDraw.Draw(sheet)
    f = {n: ImageFont.load_default(n) for n in (24, 15, 13)}
    d.text((14, 5), name, PAPER, f[24])
    d.text((946, 12), (place + "  " + stage[6:] if place != stage else place).replace("_", " ").upper(), DIM, f[15], anchor="ra")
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


def overview(path, titles, scenes):
    rows = (len(scenes) + 1) // 2
    im = Image.new("RGB", (SW * 2 + 8, (SH + 34) * rows), INK)
    d = ImageDraw.Draw(im)
    for i, (t, b) in enumerate(zip(titles, scenes)):
        x, y = i % 2 * (SW + 8), i // 2 * (SH + 34)
        d.text((x + 10, y + 5), t, PAPER, ImageFont.load_default(20))
        im.paste(Image.frombytes("RGB", (SW, SH), b), (x, y + 34))
    im.save(os.path.join(OUT, path), optimize=True)


if __name__ == "__main__":
    names = sys.argv[1:] or list(BOSSES) + list(FINALS)
    with Pool() as pool:
        scenes = pool.map(build, names, 1)
    if not sys.argv[1:]:
        n = len(BOSSES)
        overview("boss_ideas.png", ["%d  %s: %s" % (i + 1, k.replace("_", " ").upper(), BOSSES[k][0]) for i, k in enumerate(BOSSES)], scenes[:n])
        overview("boss_finals.png", ["%s  %s" % (k[6:], FINALS[k][0]) for k in FINALS], scenes[n:])
