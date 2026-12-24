"""Concept art of the eight bosses in docs/todo/bosses-max.md: war machines in the hard-surface style of the fleet.
run: python tools/boss_max_sketches.py -> docs/todo/sketches/boss_concepts_max.png and boss_max_<name>.png
     python tools/boss_max_sketches.py vault phalanx out/ -> only those, into a folder of your own
Needs NumPy as well as Pillow. Hull lights a height map the way tools/hs.py does, with the same metals, but fast enough
for ships of 600 px. Everything is drawn at the game's true size (960x540), front = bottom; the grounds are screenshots of
the real stages without ships (docs/todo/sketches/ground_<stage>.png). Nothing here is used by the game."""
import contextlib
import functools
import math
import os
import random
import sys
import typing
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import hs
from weapon_sketches import CYAN, MIST, REPO, SLATE, WHITE, YELLOW, Ship, big, hexc, text
from weapon_sketches import a as see_through

SKETCHES = os.path.join(REPO, "docs", "todo", "sketches")
VW, VH = 960, 540  # the game's screen
F = np.float32
Y, X = (np.mgrid[0:VH, 0:VW] + 0.5).astype(F)  # pixel centres
SHOT = hexc("ff4d6d")  # enemy fire

METALS = list(hs.RAMPS) + list(hs.GLOWS)
NM = {k: i for i, k in enumerate(METALS)}
FIRST_GLOW = len(hs.RAMPS)
RGB = np.zeros((len(METALS), 8, 3), F)
for _k, _c in list(hs.RAMPS.items()) + list(hs.GLOWS.items()):
    RGB[NM[_k], :len(_c)] = [hs.hexc(c) for c in _c]
BAYER = np.tile(np.array(hs.BAYER, F) / 16, (VH // 4, VW // 4))
PAD, REACH = 20, 13  # empty rim while lighting; how far a shadow falls


# --- shapes: lists of points ---------------------------------------------------------------------
def rect(x0, y0, x1, y1, cut=0):
    """A box; cut: its corners cut off."""
    if not cut:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    c = cut
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def pol(x, y, r, deg):
    return x + math.cos(math.radians(deg)) * r, y + math.sin(math.radians(deg)) * r


def disc(x, y, r, ry=None):
    n, ry = max(12, int(r * 2.5)), ry or r
    return [(x + math.cos(k * math.tau / n) * r, y + math.sin(k * math.tau / n) * ry) for k in range(n)]


def ngon(x, y, r, n, turn=0):
    return [pol(x, y, r, turn + k * 360 / n) for k in range(n)]


def wedge(x, y, r0, r1, a0, a1):
    """A piece of a ring between two angles."""
    n = max(2, int(abs(a1 - a0) * r1 / 200) + 2)
    arc = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    return [pol(x, y, r1, d) for d in arc] + [pol(x, y, r0, d) for d in reversed(arc)]


def bar(p, q, w0, w1=None):
    """A straight beam from p to q, w0 wide at one end and w1 at the other."""
    w1 = w0 if w1 is None else w1
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = -dy / n / 2, dx / n / 2
    return [(p[0] + ux * w0, p[1] + uy * w0), (q[0] + ux * w1, q[1] + uy * w1),
            (q[0] - ux * w1, q[1] - uy * w1), (p[0] - ux * w0, p[1] - uy * w0)]


def curve(points, n=12):
    """A smooth line (Catmull-Rom) through the points."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for a0, a1, a2, a3 in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * a1 + (a2 - a0) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t * t + (3 * a1 - a0 - 3 * a2 + a3) * t ** 3)))
    return out + [tuple(p[-2])]


def along(p, q, n):
    """n points spread evenly from p to q."""
    return [(p[0] + (q[0] - p[0]) * k / (n - 1), p[1] + (q[1] - p[1]) * k / (n - 1)) for k in range(n)]


# --- a ship ----------------------------------------------------------------------------------------
def inset(m, n):
    """How far each pixel lies inside the mask, up to n px."""
    n = int(n)
    g = np.where(np.pad(m, 1), F(n + 1), F(0))
    for y in range(1, g.shape[0]):
        np.minimum(g[y], g[y - 1] + 1, out=g[y])
    for y in range(g.shape[0] - 2, -1, -1):
        np.minimum(g[y], g[y + 1] + 1, out=g[y])
    g = g[1:-1, 1:-1] ** 2
    d = g.copy()
    for k in range(1, min(n + 1, g.shape[1] + 1)):
        o = np.zeros_like(g)
        o[:, k:] = g[:, :-k]
        np.minimum(d, o + k * k, out=d)
        o[:] = 0
        o[:, :-k] = g[:, k:]
        np.minimum(d, o + k * k, out=d)
    return np.sqrt(d)


def soften(d, m):
    """Takes the steps of a slanted pixel edge out of the slope behind it."""
    n = m.astype(F)
    for _ in range(2):
        for ax in (0, 1):
            p, q = np.pad(d * n, 1), np.pad(n, 1)
            s = lambda v: (np.roll(v, 1, ax) + 2 * v + np.roll(v, -1, ax))[1:-1, 1:-1]
            d = np.where(m, s(p) / np.maximum(s(q), 1), 0)
    return d


class Hull:
    """A ship as a height map built up in layers, lit as tools/hs.py lights the game's ships. Points are px from the
    middle of the ship, y down; at() moves and turns what is drawn in it, and the light still comes from the top left."""

    def __init__(self, x=480, y=150):
        self.s, self.h = np.zeros((VH, VW), bool), np.zeros((VH, VW), F)
        self.m, self.t = np.zeros((VH, VW), np.int8), np.zeros((VH, VW), F)  # metal; panels a little lighter or darker
        self.go = (1, 0, 0, 1, x, y)
        self.muzzles = []

    @contextlib.contextmanager
    def at(self, x, y, turn=0, k=1, flip=False):
        """Inside, points count from (x, y), turned clockwise by turn degrees."""
        old = p, q, r, s, e, f = self.go
        c, d = math.cos(math.radians(turn)) * k, math.sin(math.radians(turn)) * k
        i, j, u, v = c, d, -d, c
        if flip:
            i, j = -i, -j
        self.go = (p * i + r * j, q * i + s * j, p * u + r * v, q * u + s * v, p * x + r * y + e, q * x + s * y + f)
        yield self
        self.go = old

    def pt(self, x, y):
        p, q, r, s, e, f = self.go
        return p * x + r * y + e, q * x + s * y + f

    def mask(self, pts, width=0):
        """Where a shape (or a line of that width) lies: its box on the screen, and the pixels in it."""
        q = np.array([self.pt(*p) for p in pts])
        lo = np.maximum(np.floor(q.min(0) - width / 2 - 1), 0).astype(int)
        hi = np.minimum(np.ceil(q.max(0) + width / 2 + 2), (VW, VH)).astype(int)
        w, h = np.maximum(hi - lo, 0)
        box = np.s_[lo[1]:lo[1] + h, lo[0]:lo[0] + w]
        if not w or not h:
            return np.s_[0:0, 0:0], np.zeros((0, 0), bool)
        if width == 1:  # clean one-pixel lines
            im = Image.new("1", (int(w), int(h)))
            ImageDraw.Draw(im).line([(int(x), int(y)) for x, y in np.floor(q - lo)], fill=1)
            return box, np.array(im)
        im, p = Image.new("1", (int(w) * 4, int(h) * 4)), [(float(x), float(y)) for x, y in (q - lo) * 4]
        if width:
            ImageDraw.Draw(im).line(p, fill=1, width=round(width * 4), joint="curve")
        else:
            ImageDraw.Draw(im).polygon(p, fill=1)
        return box, np.array(im)[2::4, 2::4]

    def add(self, pts, metal=None, h=2.0, bevel=2.0, form="bevel", z=None, solid=True, tone=None, width=0, clip=None):
        """Raises (h > 0) or sinks (h < 0) an area. z: a height of its own instead of on whatever is there; "top": flat on
        the highest point below it. solid: adds pixels; else only on what is there. form: bevel, dome, ridge or flat."""
        box, m = self.mask(pts, width)
        if not solid:
            m = m & self.s[box]
        if clip is not None:
            m = m & clip[box]
        if not m.any():
            return 0
        if form == "flat":
            p = 1.0
        else:
            d = inset(m, min(math.ceil(bevel) + 2, max(m.shape)) if form != "ridge" else max(m.shape) // 2 + 1)
            d = (soften(d, m) if bevel >= 4 else d)[m]
            u = np.minimum(d / bevel, 1)
            p = u if form == "bevel" else np.sqrt(1 - (1 - u) ** 2) if form == "dome" else d / bevel
        at = self.h[box]
        if z == "top":
            under = m & self.s[box]
            z = float(at[under].max()) if under.any() else 0.0
        at[m] = (at[m] if z is None else z) + h * p
        self.s[box] |= m
        if metal:
            self.m[box][m] = NM[metal]
        if tone is not None:
            self.t[box][m] = tone
        elif metal and solid:
            self.t[box][m] = 0
        return 0 if z is None else z + h

    def facet(self, pts, metal, z, gx, gy, tone=0, shade=None, fade=(0, 0)):
        """A flat face tilted by gx, gy (height per px), z high at its first point. shade: the step of the metal's ramp it
        should have (0-7) whatever the light says, changing by fade per px."""
        box, m = self.mask(pts)
        if not m.any():
            return
        p, q, r, s, e, f = self.go
        k = p * s - q * r
        x, y = X[box] - e, Y[box] - f
        u, v = (s * x - r * y) / k - pts[0][0], (p * y - q * x) / k - pts[0][1]
        self.h[box][m] = (z + u * gx + v * gy)[m]
        self.s[box] |= m
        self.m[box][m], self.t[box][m] = NM[metal], tone
        if shade is not None:
            nx, ny = -(s * gx - q * gy) / k, -(p * gy - r * gx) / k
            nl = math.sqrt(nx * nx + ny * ny + 1)
            lit = .28 + .72 * max(0, (nx * hs.L[0] + ny * hs.L[1] + hs.L[2]) / nl) + .55 * max(0, (nx * hs.HV[0] + ny * hs.HV[1] + hs.HV[2]) / nl) ** 28
            self.t[box][m] = (shade - lit * 6.4 + u * fade[0] + v * fade[1])[m]

    def level(self, x, y):
        """The height there."""
        i, j = self.pt(x, y)
        return float(self.h[min(VH - 1, max(0, int(j))), min(VW - 1, max(0, int(i)))])

    def paint(self, pts, metal=None, tone=None, width=0):
        box, m = self.mask(pts, width)
        m &= self.s[box]
        if metal:
            self.m[box][m] = NM[metal]
        if tone is not None:
            self.t[box][m] += tone

    def groove(self, pts, depth=1.2, width=1):
        self.add(pts, None, -depth, 1, "flat", solid=False, width=width)

    def erase(self, pts, width=0):
        box, m = self.mask(pts, width)
        self.s[box] &= ~m
        for q in (self.h, self.m, self.t):
            q[box][m] = 0

    def mirror(self):
        """The left half becomes the right half as well."""
        for q in (self.s, self.h, self.m, self.t):
            q[:, VW // 2:] = q[:, VW // 2 - 1::-1]

    def piece(self, pts, dx=0, dy=0, inside=True):
        """A ship of its own out of what lies inside a shape (screen px), moved by dx, dy."""
        n = Hull()
        m = np.zeros((VH, VW), bool)
        go, self.go = self.go, (1, 0, 0, 1, 0, 0)
        box, q = self.mask(pts)
        self.go = go
        m[box] = q
        m = (m if inside else ~m) & self.s
        ys, xs = np.nonzero(m)
        on = (ys + dy >= 0) & (ys + dy < VH) & (xs + dx >= 0) & (xs + dx < VW)
        ys, xs = ys[on], xs[on]
        for a0, b0 in ((self.s, n.s), (self.h, n.h), (self.m, n.m), (self.t, n.t)):
            b0[ys + dy, xs + dx] = a0[ys, xs]
        return n

    # ---- things ships are made of
    def bolts(self, pts):
        for p in pts:
            x, y = (int(v) for v in self.pt(*p))
            if 0 <= x < VW and 0 <= y < VH and self.s[y, x]:
                self.h[y, x] += .9

    def tube(self, pts, w=4, metal="gunmetal", z=None, clamps=0):
        """A pipe; clamps: a ring round it every so many px."""
        self.add(pts, metal, w * .55, w / 2, "dome", z=z, width=w)
        if clamps:
            for p, q in zip(pts, pts[1:]):
                n = int(math.dist(p, q) // clamps)
                for k in range(n):
                    t = (k + .5) / n
                    c = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                    d = math.dist(p, q)
                    e = c[0] + (q[0] - p[0]) / d * 2, c[1] + (q[1] - p[1]) / d * 2
                    self.add(bar(c, e, w + 2), "steel", .8, 1, "flat")

    def plates(self, pts, cell=(30, 22), seed=1, metal=None, up=1.6, busy=.3, tones=(0, 0, 0, 0, -1, -.5), accent=None, share=.15):
        """Covers an area with panels of random sizes, seams between them; busy: how many carry vents, hatches or bolts;
        accent: another metal for a share of them."""
        rng = random.Random(seed)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        todo, out = [(min(xs), min(ys), max(xs), max(ys))], []
        while todo:
            x0, y0, x1, y1 = todo.pop()
            w, h = x1 - x0, y1 - y0
            if w <= cell[0] * 1.45 and h <= cell[1] * 1.45:
                out.append((x0, y0, x1, y1))
            elif w / cell[0] > h / cell[1]:
                c = round(x0 + w * rng.uniform(.36, .64))
                todo += [(x0, y0, c, y1), (c, y0, x1, y1)]
            else:
                c = round(y0 + h * rng.uniform(.36, .64))
                todo += [(x0, y0, x1, c), (x0, c, x1, y1)]
        clip = np.zeros((VH, VW), bool)
        box, m = self.mask(pts)
        clip[box] = m & self.s[box]
        for x0, y0, x1, y1 in out:
            tone = rng.choice(tones)
            self.add(rect(x0 + 1, y0 + 1, x1, y1), accent if accent and rng.random() < share else metal, up, 2, solid=False, tone=tone, clip=clip)
            if rng.random() > busy:
                continue
            cx, cy, w, h = (x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2, x1 - x0, y1 - y0
            kind = rng.choice(("vent", "hatch", "bolts", "bolts", "slot"))
            if kind == "vent" and w > 13 and h > 9:
                self.vent(cx, cy, min(w - 7, 16), min(h - 5, 10), clip=clip)
            elif kind == "hatch" and w > 11 and h > 11:
                self.add(rect(cx - 4, cy - 4, cx + 4, cy + 4, 1), "obsidian", -1, 1, "flat", solid=False, clip=clip)
                self.add(rect(cx - 3, cy - 3, cx + 3, cy + 3), metal, 2.4, 2, solid=False, tone=tone, clip=clip)
            elif kind == "slot" and w > 12:
                self.add(rect(cx - w * .28, cy - 1.5, cx + w * .28, cy + 1.5), "obsidian", -1.2, 1, "flat", solid=False, clip=clip)
            elif w > 8 and h > 8:
                self.bolts([(x0 + 4, y0 + 4), (x1 - 3, y0 + 4), (x0 + 4, y1 - 3), (x1 - 3, y1 - 3)])

    def vent(self, x, y, w, h, step=3, clip=None, glow=None, up=False):
        """A dark opening behind slats; up: the slats stand upright."""
        self.add(rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), glow or "obsidian", -2.2, 1, "flat", solid=False, clip=clip)
        n = int((w if up else h) // step)
        for k in range(n):
            q = -(n - 1) * step / 2 + k * step
            r = rect(x + q - .5, y - h / 2, x + q + .5, y + h / 2) if up else rect(x - w / 2, y + q - .5, x + w / 2, y + q + .5)
            self.add(r, "gunmetal", 2, 1, "flat", solid=False, clip=clip, tone=0)

    def lamp(self, x, y, glow="red", r=1.6):
        self.add(disc(x, y, r + 1.2), "obsidian", -.6, 1, "flat", solid=False)
        self.add(disc(x, y, r), glow, .4, 1, "flat", solid=False)

    def strip(self, pts, glow="red", w=1.6):
        """A line of light let into the hull."""
        self.add(pts, "obsidian", -1.2, 1, "flat", solid=False, width=w + 2.4)
        self.add(pts, glow, .3, 1, "flat", solid=False, width=w)

    def dome(self, x, y, r, metal="redglass", rim="gunmetal", h=None, bars=4):
        """A glass dome in a bolted ring."""
        self.add(disc(x, y, r + 4), rim, 2, 1.5, z="top")
        self.add(disc(x, y, r + 1), "obsidian", -1, 1, "flat", solid=False)
        z = self.level(x, y)
        self.add(disc(x, y, r), metal, h or r * .6, r * .7, "dome", z=z)
        for k in range(bars):
            d = 45 + k * 360 / bars
            self.add([pol(x, y, r * .4, d), pol(x, y, r, d)], rim, .8, 1, "flat", solid=False, width=1.4)
        self.bolts([pol(x, y, r + 2.6, k * 45) for k in range(8)])

    def turret(self, x, y, turn=0, r=8, metal="steel", n=2, length=None, ring="gunmetal"):
        """A gun turret, its barrels pointing down the screen and turned by turn. Remembers its muzzles."""
        length = length or r * 2.9
        with self.at(x, y, turn):
            z = self.add(disc(0, 0, r + 3), "obsidian", 1.4, 1.5, z="top")
            if r >= 7:
                self.add(disc(0, 0, r + 1.5), ring, 1, 1, z=z)
            w = max(2, r * .24)
            for k in range(n):
                dx = (k - (n - 1) / 2) * max(4, r * .56)
                self.add(rect(dx - w / 2, 0, dx + w / 2, length), "steel", w * .8, w / 2, "dome", z=z + 2, tone=-1)
                if r >= 7:
                    self.add(rect(dx - w / 2 - .9, r * .5, dx + w / 2 + .9, r * 1.5), "gunmetal", w * .8 + 1, w * .7, "dome", z=z + 2)
                    self.add(rect(dx - w / 2 - .6, length - w * 1.6, dx + w / 2 + .6, length), "gunmetal", w * .8 + .6, 1.5, z=z + 2)
                self.add(rect(dx - w / 4, length - 1.2, dx + w / 4, length), "obsidian", 0, 1, "flat", solid=False, tone=-2)
                self.muzzles.append(self.pt(dx, length + 3))
            if r < 7:
                self.add(disc(0, 0, r), metal, r * .8, r * .7, "dome", z=z + 1)
                return
            b = [(-r * .5, -r * 1.12), (r * .5, -r * 1.12), (r, -r * .62), (r * 1.04, r * .3), (r * .62, r * .92), (-r * .62, r * .92), (-r * 1.04, r * .3), (-r, -r * .62)]
            top = self.add(b, metal, r * .5, r * .42, z=z + 1.5)
            self.groove([(-r * .7, r * .34), (r * .7, r * .34)], 1.2)
            if r < 13:
                return
            self.vent(0, -r * .72, r * .8, r * .3, 2)
            self.add(disc(r * .36, -r * .12, r * .24), metal, 1.6, 1.2, "dome", z=top)
            self.bolts([(-r * .55, -r * .3), (-r * .55, r * .08), (-r * .3, r * .6), (r * .3, r * .6)])

    def nozzle(self, x, y, w=22, l=18, turn=0, glow="ember", metal="gunmetal"):
        """An engine seen from above; its fire leaves up the screen, turned by turn."""
        with self.at(x, y, turn):
            self.add([(-w * .36, 0), (w * .36, 0), (w * .5, -l), (-w * .5, -l)], metal, w * .3, w * .4, "dome", z=0)
            for k in (.3, .6):
                self.add(rect(-w * .5, -l * k - 1, w * .5, -l * k + 1), None, 1, 1, "flat", solid=False)
            self.add(rect(-w * .5 - 1, -l - 3, w * .5 + 1, -l), "steel", w * .3, 2, z=0)
            self.add(rect(-w * .5 + 2, -l - 3, w * .5 - 2, -l - .5), glow, 0, 1, "flat", solid=False)

    def gear(self, x, y, r, teeth, turn=0, metal="gold", h=4, z=0, depth=7, hole=0, spokes=0, dark="obsidian"):
        """A gear wheel; hole: how far the space between its spokes reaches."""
        pts = []
        for k in range(teeth):
            for f, q in ((-.27, r), (.27, r), (.36, r - depth), (.64, r - depth)):
                pts.append(pol(x, y, q, turn + (k + f) * 360 / teeth))
        top = self.add(pts, metal, h, 2, z=z)
        self.add(disc(x, y, r - depth - 3), None, -.8, 1, solid=False)
        if spokes:
            for k in range(spokes):
                d = 360 / spokes
                g = math.degrees(math.atan2(3.2, hole * .75))
                self.add(wedge(x, y, hole * .42, hole, turn + k * d + g, turn + (k + 1) * d - g), dark, 0, 1, "flat", z=z - 1)
        return top

    def stripes(self, pts, metals=("gold", "obsidian"), w=6, slope=1):
        """Warning stripes painted over an area."""
        box, m = self.mask(pts)
        m &= self.s[box]
        p, q, r, s, e, f = self.go
        k = np.floor((X[box] - e + (Y[box] - f) * slope) / w).astype(int) & 1
        self.m[box][m] = np.where(k[m], NM[metals[0]], NM[metals[1]])

    # ---- damage
    def hole(self, x, y, r, seed=1, rough=.6):
        """A ragged hole with a charred rim, as shots leave it."""
        x, y = self.pt(x, y)
        box = np.s_[max(0, int(y - r * 1.8) - 4):int(y + r * 1.8) + 5, max(0, int(x - r * 1.8) - 4):int(x + r * 1.8) + 5]
        dx, dy = X[box] - x, Y[box] - y
        if not dx.size:
            return
        n = noise(np.arctan2(dy, dx) * 8 / math.pi + 16, np.hypot(dx, dy) / 7, seed) * .7 + noise(dx / 4 + 9, dy / 4 + 9, seed + 1) * .3
        d = np.hypot(dx, dy) / (r * (1 - rough / 2 + rough * n))
        char = self.s[box] & (d < 1.45)
        self.t[box][char] -= (np.clip(1.5 - d, 0, .5) * 7)[char]
        gone = d < 1
        self.s[box] &= ~gone
        self.h[box][gone] = 0

    # ---- lighting
    def lit(self):
        """The finished picture: colours, which pixels are there, and which of them shine."""
        full = np.zeros((VH, VW, 3), F), self.s, self.s & (self.m >= FIRST_GLOW)
        ys, xs = np.nonzero(self.s)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        box = np.s_[y0:y1, x0:x1]
        S, M, T = (np.pad(q[box], PAD) for q in (self.s, self.m, self.t))
        H = np.where(S, np.pad(self.h[box], PAD), F(-3))
        by = np.pad(BAYER[box], PAD)
        to = lambda q, dx, dy: np.roll(q, (-dy, -dx), (0, 1))  # what lies dx, dy further
        nx, ny = (to(H, -1, 0) - to(H, 1, 0)) * .5, (to(H, 0, -1) - to(H, 0, 1)) * .5
        nl = np.sqrt(nx * nx + ny * ny + 1)
        diff = np.maximum(0, (nx * hs.L[0] + ny * hs.L[1] + hs.L[2]) / nl)
        spec = np.maximum(0, (nx * hs.HV[0] + ny * hs.HV[1] + hs.HV[2]) / nl) ** 28
        dark = np.zeros_like(S)
        for t in range(1, REACH + 1):  # shadows fall down and to the right
            dark |= to(H, round(hs.L[0] / .77 * t), round(hs.L[1] / .77 * t)) > H + t * .55
        for t in (1, 2):  # and the game's sprites have a thin dark line on the lit side of whatever stands up
            dark |= to(H, round(-hs.L[0] / .77 * t), round(-hs.L[1] / .77 * t)) > H + t * .55
        rise, n = np.zeros_like(H), np.zeros_like(H)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                q = to(H, dx, dy)
                on = q > -3
                rise += np.maximum(0, q - H) * on
                n += on
        v = (.28 + .72 * diff) * np.where(dark, .6, 1) - np.minimum(.35, rise / np.maximum(n, 1) * .22) + spec * .55
        idx = np.clip(np.round(v * 6.4 + (by - .5) * .55 + T), 1, 7).astype(int)
        out = lambda dx, dy: ~to(S, dx, dy)
        low, edge = out(1, 0) | out(0, 1), out(1, 0) | out(0, 1) | out(-1, 0) | out(0, -1)
        rim = ~edge & (out(-2, 0) | out(0, -2) | out(-1, -1))
        idx = np.where(edge, np.where(low, 0, np.maximum(1, idx - 2)), np.where(rim, np.minimum(7, idx + 1), idx))
        c = RGB[np.minimum(M, FIRST_GLOW - 1), idx]
        shine = S & (M >= FIRST_GLOW)
        for g in np.unique(M[shine]):
            on = S & (M == g)
            near = sum(to(on, dx, dy).astype(int) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            k = np.zeros_like(H)
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    f = 1 - math.hypot(dx, dy) / 4.5
                    if f > 0:
                        k = np.maximum(k, to(on, dx, dy) * F(f))
            k = (k * .45 * (~shine & ~edge))[..., None]
            c = c + (RGB[g, 3] - c) * k
            c[on] = RGB[g][np.minimum(4, 1 + np.minimum(3, near // 3) + (near == 9))][on]
        full[0][box] = c[PAD:-PAD, PAD:-PAD]
        return full


def lerp(p, q, k):
    return p + (q - p) * k


@functools.lru_cache(None)
def grain(seed):
    return np.random.default_rng(seed).random((64, 64)).astype(F)


def noise(u, v, seed=0):
    """Smooth random 0..1 with features about 1 wide."""
    t = grain(seed)
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    p = lambda i, j: t[(iv + j) & 63, (iu + i) & 63]
    return lerp(lerp(p(0, 0), p(1, 0), fu), lerp(p(0, 1), p(1, 1), fu), fv)


def blur(c, r):
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), F)


def around(x, y, r):
    """The part of the screen within r px of a point."""
    y0, x0 = max(0, int(y - r)), max(0, int(x - r))
    return np.s_[y0:max(y0, min(VH, int(y + r) + 2)), x0:max(x0, min(VW, int(x + r) + 2))]


# --- a fight ---------------------------------------------------------------------------------------
class Scene:
    def __init__(self, stage=None):
        self.c = np.zeros((VH, VW, 3), F) + F((13, 17, 28))
        if stage:
            self.c = np.asarray(Image.open(os.path.join(SKETCHES, "ground_%s.png" % stage)).convert("RGB"), F).copy()
        self.light, self.jobs = np.zeros((VH, VW, 3), F), []  # jobs: shots and the like, drawn last, over every ship

    def dim(self, where, k):
        """Darkens: a shadow, or where = 0..1 for a soft one."""
        self.c *= (1 - where.astype(F) * (1 - k))[..., None]

    def ship(self, hull, shadow=0, bloom=.55):
        """shadow: how far off its shadow falls on the ground, as in the game; 0 where there is none."""
        c, m, shine = hull.lit()
        if shadow:
            ys, xs = np.nonzero(m)
            cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
            sx = ((X - cx - 26 * shadow) / .6 + cx).astype(int).clip(0, VW - 1)
            sy = ((Y - cy - 44 * shadow) / .6 + cy).astype(int).clip(0, VH - 1)
            self.dim(m[sy, sx], 1 - 105 / 255)
        self.c[m] = c[m]
        self.light += blur(c * shine[..., None], 5) * bloom

    def glow(self, where, colour, r, k=1.0):
        """Light around the pixels of a mask, over everything."""
        self.light += blur(where.astype(F) * 255, r)[..., None] / 255 * np.asarray(colour, F)[:3] * k

    def beam(self, p, q, w, glow="ember", halo=9):
        """A beam with a white-hot core."""
        d = np.abs((X - p[0]) * (q[1] - p[1]) - (Y - p[1]) * (q[0] - p[0])) / math.dist(p, q)
        t = ((X - p[0]) * (q[0] - p[0]) + (Y - p[1]) * (q[1] - p[1])) / math.dist(p, q) ** 2
        on, g = (t >= 0) & (t <= 1), RGB[NM[glow]]
        for k, i in ((1, 1), (.8, 2), (.58, 3), (.34, 4)):
            m = on & (d < w * k * (.97 + .06 * noise(t * 17, t * 0, 3)))
            self.c[m] = g[i]
        self.glow(on & (d < w), g[2], halo, 1.0)

    def lane(self, x0, x1, y0, y1=VH, colour=SHOT):
        """A marked danger lane: dashed edges, a faint fill."""
        m = (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        self.c[m] = lerp(self.c[m], F(colour[:3]), .10)
        for x in (x0, x1):
            e = (np.abs(X - x) < 1) & (Y > y0) & (Y < y1) & ((Y // 9) % 2 == 0)
            self.c[e] = lerp(self.c[e], F(colour[:3]), .85)

    def puff(self, x, y, r, seed, colour, k):
        """A ragged cloud r px wide, k of its colour over what is there."""
        box = around(x, y, r * 1.5)
        d = np.hypot(X[box] - x, Y[box] - y) / r + (noise(X[box] / 5, Y[box] / 5, seed) - .5) * .9
        self.c[box] = lerp(self.c[box], F(colour), ((d < .8) * k)[..., None])

    def smoke(self, x, y, r, seed, k=.6, colour=(40, 38, 46), dx=0, dy=-1, n=7):
        """Puffs rising from (x, y), growing and fading."""
        rng = random.Random(seed)
        for i in range(n):
            t = i / n
            self.puff(x + dx * r * 2.2 * i + rng.uniform(-1, 1) * r * t, y + dy * r * 1.5 * i + rng.uniform(-1, 1) * r * t, r * (.6 + t * 1.2), seed + i, colour, k * (1 - t))

    def trail(self, pts, seed, r=5):
        """A missile's fire and smoke along a curve. Returns where the missile is and its heading."""
        c = curve(pts, 9)
        for i, (x, y) in enumerate(c[:-2]):
            t = i / len(c)
            self.puff(x, y, r * (1.8 - t), seed + i, (58, 52, 62), .25 + .6 * t)
        (x0, y0), (x1, y1) = c[-3], c[-1]
        n = math.dist((x0, y0), (x1, y1))
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        for k, (q, i) in enumerate(((5, 1), (4.2, 2), (3, 3), (1.8, 4))):
            for d in range(14, 34 - k * 4, 2):
                m = np.hypot(X[around(x1, y1, 50)] - x1 + ux * d, Y[around(x1, y1, 50)] - y1 + uy * d) < q * (1 - (d - 14) / 26)
                self.c[around(x1, y1, 50)][m] = RGB[NM["ember"], i]
        self.glow(np.hypot(X - x1 + ux * 18, Y - y1 + uy * 18) < 6, RGB[NM["ember"], 2], 8, 1)
        return x1, y1, -math.degrees(math.atan2(ux, uy))

    def blast(self, x, y, r, seed=1, glow="ember"):
        """An explosion, white in the middle, its smoke at the rim."""
        box = around(x, y, r * 1.8)
        u, v = X[box], Y[box]
        d = np.hypot(u - x, v - y) / r + (noise(u / (r * .16), v / (r * .16), seed) - .5) * .8
        g = RGB[NM[glow]]
        self.c[box] = np.where((d < 1.12)[..., None], lerp(self.c[box], F((38, 32, 38)), .75), self.c[box])
        for k, i in ((.92, 1), (.74, 2), (.52, 3), (.3, 4)):
            self.c[box][d < k] = g[i]
        self.glow(np.hypot(X - x, Y - y) < r * .75, g[2], r * .5, .8)

    def orb(self, x, y, r, glow="plasma"):
        """A ball of light."""
        box = around(x, y, r * 1.5)
        d = np.hypot(X[box] - x, Y[box] - y) / r + (noise(X[box] / 4, Y[box] / 4, 3) - .5) * .4
        for k, i in ((1, 1), (.77, 2), (.54, 3), (.35, 4)):
            self.c[box][d < k] = RGB[NM[glow], i]
        self.glow(np.hypot(X - x, Y - y) < r, RGB[NM[glow], 2], r, 1.2)

    def sparks(self, x, y, n, r, seed=1, glow="ember", a0=0, a1=360):
        rng = random.Random(seed)
        for _ in range(n):
            t, q = math.radians(rng.uniform(a0, a1)), r * rng.random() ** .7
            i = 4 if q < r * .4 else 3 if q < r * .75 else 2
            px, py = x + math.cos(t) * q, y + math.sin(t) * q
            for k in range(rng.choice((1, 2, 3))):
                u, v = int(px - math.cos(t) * k), int(py - math.sin(t) * k)
                if 0 <= u < VW and 0 <= v < VH:
                    self.c[v, u] = RGB[NM[glow], i]
                    self.light[v, u] += RGB[NM[glow], 2] * .4

    def bolt_of_lightning(self, p, q, seed, glow="plasma", jag=.16, w=2.2, forks=3):
        """A jagged arc from p to q with a few side branches."""
        rng = random.Random(seed)
        pts = [p, q]
        for k in range(6):
            new = [pts[0]]
            for a0, a1 in zip(pts, pts[1:]):
                d = math.dist(a0, a1) * jag
                new += [((a0[0] + a1[0]) / 2 + rng.uniform(-d, d), (a0[1] + a1[1]) / 2 + rng.uniform(-d, d)), a1]
            pts = new if math.dist(p, q) / len(new) > 2.5 else pts
        lines = [(pts, w)]
        for _ in range(forks):
            i = rng.randrange(len(pts) // 6, len(pts) * 5 // 6)
            t = math.atan2(q[1] - p[1], q[0] - p[0]) + rng.choice((-1, 1)) * rng.uniform(.5, 1)
            n = math.dist(p, q) * rng.uniform(.1, .22)
            x, y = pts[i]
            side = [(x, y)]
            for k in range(1, 8):
                side.append((x + math.cos(t) * n * k / 7 + rng.uniform(-4, 4), y + math.sin(t) * n * k / 7 + rng.uniform(-4, 4)))
            lines.append((side, w * .5))
        for grow_, i in ((2.6, 1), (1.5, 2), (.6, 4)):
            im = Image.new("1", (VW, VH))
            d = ImageDraw.Draw(im)
            for l, n in lines:
                d.line(l, fill=1, width=max(1, round(n * grow_)))
            m = np.array(im)
            self.c[m] = RGB[NM[glow], i]
            if i == 1:
                self.glow(m, RGB[NM[glow], 2], 7, 1.3)

    def arc(self, x, y, r, a0, a1, colour, k=.6, w=2):
        """A piece of a circle: a wave running outwards."""
        d, t = np.hypot(X - x, Y - y), np.degrees(np.arctan2(Y - y, X - x))
        m = (np.abs(d - r) < w) & ((t - a0) % 360 < a1 - a0)
        self.c[m] = lerp(self.c[m], F(colour), k)

    def streak(self, x0, x1, y0, y1, colour, k=.5, n=20, seed=1):
        """Speed lines down the screen, fading towards y0."""
        rng = random.Random(seed)
        for _ in range(n):
            x, w = int(rng.uniform(x0, x1)), rng.choice((1, 1, 2))
            top = int(rng.uniform(y0, (y0 + y1 * 2) / 3))
            v = (np.arange(top, int(y1)) - top) / max(1, y1 - top) * k
            box = np.s_[top:int(y1), x:x + w]
            self.c[box] = lerp(self.c[box], F(colour), v[:, None, None])

    def ring(self, x, y, r, n, a0=0, size=4, skip=()):
        for k in range(n):
            if k not in skip:
                self.ball(*pol(x, y, r, a0 + k * 360 / n), size)

    def volley(self, p, q, n, first=30, gap=34, size=4, spread=0):
        """n shots flying from p towards q."""
        d = math.dist(p, q)
        for k in range(n):
            t = (first + gap * k) / d
            for s in ((-1, 1) if spread else (0,)):
                self.ball(p[0] + (q[0] - p[0]) * t + s * spread, p[1] + (q[1] - p[1]) * t, size)

    # ---- shots, as the game draws them
    def ball(self, x, y, r=4):
        self.jobs.append(("ball", x, y, r))

    def gun(self, x, y, ang, n, gap=34):
        """A stream of the player's rounds."""
        for i in range(n):
            self.jobs.append(("round", x + math.sin(ang) * gap * i, y - math.cos(ang) * gap * i, ang))

    def me(self, x, y, shield=True):
        self.jobs.append(("me", x, y, shield))

    def render(self):
        solid, fx = (Image.new("RGBA", (VW, VH), (0, 0, 0, 0)) for _ in range(2))
        sd, fd = ImageDraw.Draw(solid), ImageDraw.Draw(fx)
        dot = lambda d, x, y, r, c: d.ellipse((x - r, y - r, x + r, y + r), fill=c)
        for kind, x, y, k in self.jobs:
            if kind == "ball":
                dot(fd, x, y, k * 2, see_through(SHOT, 70))
                dot(sd, x, y, k + 1, hexc("3a0a18"))
                dot(sd, x, y, k, SHOT)
                dot(sd, x, y, k * .45, WHITE)
            elif kind == "round":
                dx, dy = math.sin(k), -math.cos(k)
                fd.line((x, y, x + dx * 13, y + dy * 13), fill=see_through(YELLOW, 235), width=2)
            else:
                s = Ship("player", (x, y), 1.0, player=True).img
                solid.alpha_composite(s, (round(x - s.width / 2), round(y - s.height / 2)))
                if k:
                    fd.ellipse((x - 41, y - 41, x + 41, y + 41), outline=see_through(CYAN, 90))
        s = np.asarray(solid, F)
        c = lerp(self.c, s[..., :3], s[..., 3:] / 255)
        g = np.asarray(fx, F)
        g = g[..., :3] * g[..., 3:] / 255
        return np.clip(c + self.light + g + blur(g, 4), 0, 255)


# --- 1 Arbalest ------------------------------------------------------------------------------------
def bolt(h, x, y, turn=0, k=1, z=16):
    """The big crossbow's bolt, 230 px long, its head toward +y."""
    with h.at(x, y, turn, k):
        for s in (-1, 0, 1):
            h.add([(s * 3 - 1, -112), (s * 15 - 1.5, -122), (s * 15 + 1.5, -92), (s * 3 + 1, -68)], "crimson", 4, 2.5, z=z + 1)
        h.add([(-4, -112), (4, -112), (4, 70), (-4, 70)], "steel", 6, 4, "dome", z=z)
        for q in (-62, -10, 42):
            h.add(rect(-5.5, q, 5.5, q + 6), "gold", 2, 2, z=z + 5)
        h.add([(-8, 62), (8, 62), (16, 76), (0, 120), (-16, 76)], "steel", 8, 8, "ridge", z=z, tone=1)
        h.add(rect(-6, 56, 6, 63), "ember", 0, 1, "flat", z=z + 7)


def arbalest(drawn=1.0, loaded=True, aim=(480, 470), strings=(1, 1), holes=()):
    """A crossbow as big as a cruiser. drawn: 1 with its string back, 0 just after the shot."""
    h = Hull(480, 146)
    # stock: engines, trigger house, a groove for the bolt
    for x in (-46, -18):
        h.nozzle(x, -124, 24, 14)
    h.add([(-64, -130), (0, -130), (0, 150), (-26, 150), (-40, 120), (-40, -60), (-64, -78)], "obsidian", 7, 5, z=0)
    h.add([(-60, -126), (-10, -126), (-10, -70), (-36, -70), (-60, -84)], "gunmetal", 7, 6, z=6)
    h.plates([(-55, -121), (-12, -121), (-12, -76), (-38, -76), (-55, -88)], (22, 18), 3, None, 1.6, .4)
    h.add([(-36, -62), (-13, -62), (-13, 40), (-36, 40)], "ivory", 6, 5, z=6)
    h.plates(rect(-33, -58, -14, 36), (20, 24), 9, "ivory", 1.6, .5)
    h.add(rect(-11, -100, 0, 150), "obsidian", 0, 1, "flat", z=4, tone=-1.4)
    for y in range(-56, 140, 14):  # rollers that carry the bolt
        h.add(rect(-10, y, 0, y + 4), "gunmetal", 3, 2, z=5)
    h.strip([(-12, -62), (-12, 140)], "ember", 1.2)
    # magazine: three bolts in an open rack
    h.add([(-104, -78), (-46, -78), (-46, 22), (-104, 22), (-110, 12), (-110, -68)], "gunmetal", 6, 4, z=3)
    h.add(rect(-103, -71, -50, 16), "obsidian", 0, 1, "flat", z=4, tone=-1.4)
    for x in (-94, -77, -60):
        h.add(rect(x - 2.5, -60, x + 2.5, -4), "steel", 5, 3, "dome", z=6)
        h.add([(x - 6, -4), (x + 6, -4), (x, 14)], "steel", 6, 5, "ridge", z=6)
        for s in (-1, 1):
            h.add([(x + s * 1, -68), (x + s * 7, -68), (x + s * 7, -52), (x + s * 1, -40)], "crimson", 4, 2.5, z=7)
        h.add(rect(x - 3, -8, x + 3, -4), "ember", 0, 1, "flat", z=11)
    for y in (-32, 2):
        h.add(rect(-110, y, -34, y + 7, 1), "ivory", 4, 3, z=11)
        h.bolts([(-106, y + 3.5), (-86, y + 3.5), (-69, y + 3.5), (-51, y + 3.5)])
    # riser: the block that holds the arms
    h.add([(-118, 62), (-100, 36), (-46, 28), (0, 28), (0, 112), (-44, 120), (-92, 108), (-118, 88)], "gunmetal", 10, 8, z=5)
    h.add([(-106, 64), (-94, 45), (-46, 38), (-13, 38), (-13, 102), (-44, 109), (-87, 98), (-106, 84)], "ivory", 4, 5, z=14)
    h.plates([(-101, 65), (-91, 50), (-46, 43), (-16, 43), (-16, 97), (-44, 104), (-84, 93), (-101, 82)], (28, 24), 14, "ivory", 1.6, .35)
    h.add([(-46, 104), (-46, 92), (-13, 78), (-13, 92)], "crimson", 2, 2.5, z=20)
    h.add([(-46, 88), (-46, 80), (-13, 66), (-13, 74)], "crimson", 2, 2.5, z=20)
    h.add([(-34, 112), (-12, 106), (-12, 146), (-18, 168), (-30, 152)], "ivory", 9, 7, z=8)  # prongs
    h.add([(-29, 150), (-12, 144), (-18, 170)], "gold", 3, 4, z=14)
    # trigger house over the groove
    h.add([(-26, -118), (0, -122), (0, -72), (-12, -66), (-26, -80)], "crimson", 6, 5, z=13)
    h.groove([(-26, -96), (0, -99)], 1.4)
    # an arm in two pieces: up to its joint, and from there the part that bends
    h.add([(-96, 52), (-150, 34), (-204, 26), (-214, 40), (-204, 58), (-150, 80), (-96, 98)], "obsidian", 8, 5, z=3)
    h.add([(-112, 52), (-150, 40), (-160, 52), (-156, 72), (-112, 90)], "ivory", 7, 6, z=8)
    h.add([(-164, 38), (-196, 32), (-204, 42), (-196, 54), (-162, 68), (-158, 52)], "ivory", 7, 6, z=8)
    h.plates([(-117, 58), (-150, 47), (-155, 53), (-151, 67), (-117, 82)], (18, 16), 4, "ivory", 1.6, .2)
    h.strip([(-112, 100), (-150, 86), (-200, 63)], "ember", 1.2)
    h.add([(-108, 92), (-152, 77), (-152, 84), (-108, 101)], "steel", 5, 3, z=8)
    turn = 34 * (1 - drawn)
    with h.at(-206, 42, -turn):
        h.add([(8, -15), (-30, -34), (-62, -62), (-84, -96), (-96, -92), (-88, -50), (-60, -14), (-24, 12), (8, 17)], "obsidian", 7, 5, z=4)
        h.add([(-12, -14), (-34, -26), (-50, -14), (-34, 0), (-14, 8)], "ivory", 7, 6, z=9)
        h.add([(-40, -32), (-62, -52), (-76, -42), (-56, -18)], "ivory", 7, 6, z=9)
        h.add([(-67, -58), (-84, -84), (-90, -74), (-81, -50)], "ivory", 6, 5, z=9)
        h.add([(-14, 13), (-61, -16), (-91, -58), (-98, -62), (-95, -34), (-66, 4), (-26, 28)], "steel", 7, 5, z=7)  # the blade in front
        h.bolts([(-34, 14), (-50, 4), (-66, -10), (-80, -28)])
        h.add([(-46, -22), (-58, -32), (-62, -28), (-50, -18)], "crimson", 2, 2, z=16)
        h.gear(-90, -96, 21, 18, 0, "gold", 5, 10, 3, 15, 6)
        h.add(disc(-90, -96, 6), "steel", 4, 4, "dome", z=16)
        tip = h.pt(-90, -96)
    h.add(disc(-206, 42, 19), "obsidian", 2, 2, z=13)
    h.add(disc(-206, 42, 17), "steel", 5, 4, z=14)
    h.add(disc(-206, 42, 9), "gold", 4, 4, "dome", z=19)
    h.bolts([pol(-206, 42, 13, k * 45) for k in range(8)])
    # the ram that bends it
    with h.at(-206, 42, -turn):
        end = h.pt(-46, -36)
    end = end[0] - 480, end[1] - 146
    h.add(bar((-112, 24), end, 6), "steel", 5, 3, "dome", z=11, tone=1)
    mid = (-112 + (end[0] + 112) * .55, 24 + (end[1] - 24) * .55)
    h.add(bar((-112, 24), mid, 13), "gunmetal", 7, 6, "dome", z=11)
    for q in ((-112, 24), end):
        h.add(disc(q[0], q[1], 7), "gunmetal", 4, 3, z=15)
        h.add(disc(q[0], q[1], 3), "gold", 2, 2, z=19)
    h.t[h.m == NM["ivory"]] += 1
    h.mirror()
    # strings: two that cross behind the stock, and the one that shoots
    nut = (480, 146 + (-84 if drawn else 44))
    for s in (0, 1):
        if strings[s]:
            x, y = tip[0] if s == 0 else 960 - tip[0], tip[1]
            go, h.go = h.go, (1, 0, 0, 1, 0, 0)
            h.add([(x, y + 12), (480, y + 30 if drawn else y + 12)], "steel", 2, 1, "dome", z=12, width=2)
            h.add([(x, y - 18 if drawn else y + 14), nut], "ember" if drawn else "steel", 2, 1.4, "dome", z=22, width=2.6)
            h.go = go
    if loaded:
        bolt(h, 0, 32 if drawn else 160)
    if drawn:
        h.add([(-9, -96), (9, -96), (9, -78), (4, -74), (-4, -74), (-9, -78)], "gold", 5, 4, z=26)
    for s in (-1, 1):
        for x, y, r in ((62, 72, 12), (136, 60, 9)):
            px, py = h.pt(s * x, y)
            h.turret(s * x, y, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), r, "crimson")
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def stuck(sc, x, y, fuse=False, cut=26):
    """A bolt that has buried its head in the ground."""
    h = Hull(0, 0)
    bolt(h, x, y - 120 + cut, 0)
    h.erase(rect(x - 30, y, x + 30, y + 60))
    sc.ship(h)
    if fuse:
        sc.sparks(x, y - 6, 40, 22, int(x), a0=180, a1=360)


def arbalest_fight():
    sc = Scene("ocean")
    sc.lane(446, 514, 320)
    h = arbalest(1, True, (676, 456))
    sc.ship(h, .6)
    stuck(sc, 214, 470)
    sc.blast(214, 474, 26, 3)
    for r, a0 in ((52, 4), (92, 17), (134, 30)):
        sc.ring(214, 470, r, 12, a0)
    stuck(sc, 846, 506, True)
    for k, m in enumerate(h.muzzles):
        if k % 2 == 0:
            for d in (-46, 46):
                sc.volley(m, (676 + d, 470), 6, 4 + k * 4, 42)
    sc.gun(682, 412, .0, 6, 36)
    sc.sparks(686, 190, 30, 24, 4)
    sc.me(680, 456)
    return sc


def arbalest_states():
    sc = Scene("ocean")
    me = 300, 300
    h = arbalest(1, True, me, (0, 1))
    g = arbalest(0, False, me, (0, 0), ((-206, 40, 18, 4), (-166, 54, 10, 6), (-240, 34, 9, 2)))
    for q in "shmt":  # the left arm has sprung, the right one is still bent
        getattr(h, q)[:, :354] = getattr(g, q)[:, :354]
    sc.ship(h, .6)
    for k in range(3):
        sc.smoke(270 - k * 26, 176 - k * 4, 9, k * 7 + 2, .8, n=7)
    sc.blast(272, 190, 26, 4)
    sc.sparks(272, 190, 70, 70, 3)
    end = curve([(160, 170), (196, 116), (268, 142), (318, 96), (372, 84)])  # what is left of the string
    for x, y in end:
        sc.c[int(y):int(y) + 2, int(x):int(x) + 2] = RGB[NM["ember"], 3]
    for i, m in enumerate(h.muzzles[:4]):
        sc.volley(m, (me[0] + i * 34, 340), 3, 14 + i * 8, 40)
    yield "STRING CUT WHILE DRAWN: THE ARM SNAPS FORWARD AND BREAKS", sc
    sc = Scene("ocean")
    h = arbalest(1, True, (640, 330), (0, 0), [(s * 122, y, 11, y + 9) for s in (-1, 1) for y in range(38, 104, 11)] + [(-60, 80, 13, 4), (70, 96, 9, 2), (-84, -40, 8, 3)])
    h = h.piece(rect(362, 0, 598, 340), -70, -4)
    sc.ship(h, .6)
    for s in (-1, 1):
        sc.smoke(410 + s * 112, 200, 9, s + 6, .8, n=8)
    air = Hull(0, 0)
    for q, seed in ((((500, 262), (560, 268), (640, 214)), 3), (((330, 246), (268, 262), (240, 190)), 9)):
        x, y, a = sc.trail(q, seed, 7)
        bolt(air, x, y, a, .62)
    sc.ship(air)
    for i, (x, y) in enumerate(((348, 232), (366, 238), (464, 238), (480, 230))):
        sc.volley((x, y), (620 + i * 30, 330), 4, 14 + i * 9, 40)
    yield "BOTH ARMS GONE: THE STOCK FIRES ITS BOLTS AS ROCKETS", sc


# --- 2 Guillotine ----------------------------------------------------------------------------------
def guillotine(drop=0, bites=(), aim=(480, 470), cables=(1, 1), tilt=0, holes=()):
    """A gate of two towers with a blade between them, drop px down from its rest; tilt: hanging crooked."""
    h = Hull(480, 150)
    # cross-beam: a dark frame full of machinery, armour over it
    h.add([(-280, -128), (-150, -136), (-120, -124), (120, -124), (150, -136), (280, -128), (290, -108), (290, -60), (-290, -60), (-290, -108)], "obsidian", 6, 5, z=0)
    for x in (-222, -188, -164):
        h.nozzle(x, -130, 26, 11, glow="magenta")
    h.add([(-268, -128), (-160, -132), (-146, -122), (-146, -76), (-268, -76)], "gunmetal", 7, 7, z=5)
    h.plates([(-262, -122), (-162, -126), (-152, -118), (-152, -82), (-262, -82)], (30, 22), 5, "gunmetal", 1.6, .5)
    # winch: a drum of cable between two flanges, driven by a gear
    h.add(rect(-142, -119, -50, -64), "obsidian", -4, 2, solid=False)
    for k in range(4):
        h.tube([(-142, -69 + k * 3), (-52, -69 + k * 3)], 2.4, "gunmetal", 2)
    h.add(rect(-132, -112, -84, -76), "gunmetal", 11, 18, "dome", z=4)
    for k in range(12):
        h.add(rect(-131 + k * 4, -111, -129 + k * 4, -77), "steel", 1.8, 1, "flat", solid=False, tone=-.3)
    for x in (-138, -86):
        h.add(rect(x, -118, x + 7, -70, 2), "steel", 15, 3, z=4)
    h.gear(-66, -96, 19, 14, 8, "gold", 4, 11, 5, 12, 5)
    h.add(disc(-66, -96, 5), "steel", 3, 3, "dome", z="top")
    # reactor house
    h.add([(-50, -142), (50, -142), (62, -124), (62, -74), (38, -50), (-38, -50), (-62, -74), (-62, -124)], "gunmetal", 8, 7, z=7)
    h.add([(-40, -134), (40, -134), (52, -119), (52, -78), (32, -59), (-32, -59), (-52, -78), (-52, -119)], "violet", 3, 4, z=14)
    for k in range(8):
        d = 22.5 + k * 45
        h.groove([pol(0, -97, 27, d), pol(0, -97, 56, d)], 1.4)
    h.add(disc(0, -97, 29), "obsidian", -2, 1, solid=False)
    for k in range(6):  # shutters round the core
        h.add([pol(0, -97, 25, k * 60 - 28), pol(0, -97, 25, k * 60 + 28), pol(0, -97, 11, k * 60 + 20), pol(0, -97, 11, k * 60 - 20)], "steel", 4, 5, z=13)
    h.add(disc(0, -97, 10), "magenta", 0, 1, "flat")
    for y in (-122, -73):
        h.lamp(-38, y, "magenta")
    # towers: machinery behind three shells of armour
    tower = [(-316, -92), (-296, -126), (-214, -126), (-196, -108), (-196, 100), (-206, 130), (-222, 156), (-252, 156), (-284, 120), (-316, 44)]
    h.add(tower, "obsidian", 7, 5, z=1)
    for y in range(-98, 100, 8):  # the rail the blade runs on
        h.add(rect(-205, y, -196, y + 4), "steel", 2, 1, z=7)
    h.strip([(-210, -102), (-210, 114)], "magenta", 1.6)
    shells = [[(-311, -90), (-293, -120), (-218, -120), (-216, -46), (-228, -34), (-311, -34)],
              [(-311, -24), (-228, -24), (-216, -14), (-216, 40), (-228, 52), (-307, 52), (-311, 42)],
              [(-303, 62), (-228, 62), (-216, 72), (-216, 104), (-228, 128), (-240, 142), (-250, 142), (-278, 112)]]
    for i, q in enumerate(shells):
        h.add(q, "gunmetal", 10, 8, z=7)
        cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        h.plates([(cx + (x - cx) * .8, cy + (y - cy) * .74) for x, y in q], (26, 22), 11 + i, "gunmetal", 1.6, .4)
    for q in ([(-311, -90), (-300, -108), (-292, -96), (-292, -34), (-311, -34)], [(-311, -24), (-292, -24), (-292, 52), (-307, 52), (-311, 42)],
              [(-303, 62), (-284, 62), (-264, 104), (-278, 112)]):
        h.add(q, "violet", 3, 4, z=15)
    for y in (-34, 52):  # collars between the shells
        h.add(rect(-316, y + 1, -214, y + 9, 2), "steel", 4, 3, z=7)
        h.bolts([(x, y + 5) for x in range(-306, -220, 12)])
    h.add([(-252, 116), (-222, 116), (-224, 160), (-248, 160)], "steel", 7, 7, z=12)
    h.add(rect(-242, 148, -230, 161), "obsidian", 0, 1, "flat", z=8)
    h.vent(-301, -62, 9, 30, up=True)
    h.vent(-301, 14, 9, 30, up=True)
    for y in (-108, -52, -12, 36, 76, 100):
        h.lamp(-223, y, "magenta", 1.2)
    h.mirror()
    for sx in (-1, 1):
        for x, y, r in ((258, -76, 15), (258, 14, 15), (246, 88, 9)):
            px, py = h.pt(sx * x, y)
            h.turret(sx * x, y, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), r, "violet")
    # the blade hangs from four cables
    for sx in (-1, 1):
        if cables[sx > 0]:
            for x in (96, 118):
                h.tube([(sx * x, -80), (sx * x, -40 + drop)], 2.6, "steel", 16)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    with h.at(0, drop, tilt):
        for s in (-1, 1):
            h.add(rect(s * 191 - 8, -46, s * 191 + 8, 0, 3), "steel", 9, 4, z=12)
        edge = lambda x: 80 - x * 96 / 372  # its cutting edge
        h.add([(-186, -14), (186, -14), (186, edge(186)), (-186, edge(-186))], "steel", 3, 2, z=8)
        h.groove([(-186, 1), (186, 1)], 1.4)
        for x in range(-170, 60, 42):  # windows that save weight
            lo = lambda x: edge(x) - 40
            h.add([(x + 5, 8), (x + 26, 8), (x + 31, 13), (x + 31, lo(x + 31)), (x, lo(x)), (x, 13)], "steel", 1.6, 2, solid=False, tone=-1)
            h.add([(x + 7, 11), (x + 25, 11), (x + 28, 14), (x + 28, lo(x + 28) - 3), (x + 3, lo(x + 3) - 3), (x + 3, 14)], "obsidian", -4, 1, "flat", solid=False)
        h.bolts([(x, -2) for x in range(-178, 180, 12)])
        h.facet([(-186, edge(-186) - 21), (186, edge(186) - 21), (186, edge(186) - 8), (-186, edge(-186) - 8)], "steel", 11, 0, -.5, -.3)
        h.facet([(-186, edge(-186) - 9), (186, edge(186) - 9), (186, edge(186)), (-186, edge(-186))], "steel", 6, 0, -.2, 1)
        h.add([(-186, edge(-186) - 22), (186, edge(186) - 22)], "magenta", .3, 1, "flat", solid=False, width=2)
        h.paint([(-186, edge(-186) - 1), (186, edge(186) - 1)], None, 3, 2)
        h.add(rect(-192, -56, 192, -6, 10), "gunmetal", 9, 8, z=11)
        h.plates(rect(-182, -47, 182, -15, 4), (40, 40), 21, "gunmetal", 1.6, 0)
        h.add([(-72, -49), (72, -49), (52, -11), (-52, -11)], "violet", 3, 4, z=20)
        for s in (-1, 1):  # crest
            h.add([(0, -17), (s * 30, -42), (s * 40, -42), (s * 40, -37), (0, -9)], "gold", 1.8, 2, z=23)
        for x in (-107, 107):
            h.add(disc(x, -34, 15), "obsidian", 1, 1, z=19)
            h.add(disc(x, -34, 13), "steel", 5, 4, z=19)
            h.add(disc(x, -34, 5), "gold", 3, 3, "dome", z=24)
        h.bolts([(x, y) for x in range(-176, 177, 12) for y in (-43, -18) if abs(abs(x) - 107) > 16 and abs(x) > 76])
        for x in (-156, 156):
            h.lamp(x, -31, "magenta", 2.4)
        for x, y, r, seed in bites:
            h.hole(x, y, r, seed)
    return h


def guillotine_fight():
    sc = Scene("earth")
    x = 566
    h = guillotine(246, ((x - 480, -36, 35, 3), (x - 484, 4, 36, 5), (x - 478, 34, 34, 9), (-120, 44, 12, 4), (-98, 60, 9, 6)), (x, 420))
    sc.lane(286, 674, 300)
    sc.ship(h, 1)
    sc.streak(294, 666, 190, 338, (255, 200, 246), .55, 46)
    for x0 in (283, 677):  # the light its blade runs along
        sc.beam((x0, 306), (x0, 540), 3, "magenta", 5)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, (x + (20 if m[0] > 480 else -90), 480), 5, 6 + i * 4, 38)
    for s in (-1, 1):
        for k in range(5):
            sc.ball(480 + s * 238, 330 + k * 44, 6)
    sc.gun(x, 372, -.27, 9)
    sc.sparks(484, 66, 30, 26, 4, "magenta")
    sc.me(x, 424)
    return sc


def guillotine_states():
    sc = Scene("earth")
    h = guillotine(44, ((-40, 20, 13, 4), (70, -30, 12, 5)), (560, 330), (0, 1), -11, ((-108, -96, 22, 3), (-84, -88, 14, 8), (-262, 12, 12, 5)))
    sc.ship(h, 1)
    sc.blast(378, 54, 26, 5)
    sc.smoke(372, 40, 10, 3, .8, n=6)
    sc.sparks(292, 232, 60, 44, 3, "ember", 250, 380)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0 and i != 2:
            sc.volley(m, (560, 360), 4, 10 + i * 4, 40)
    yield "ONE WINCH GONE: THE BLADE HANGS CROOKED, CUTS ASKEW", sc
    sc = Scene("earth")
    h = guillotine(900, (), (490, 300), (0, 0), 0, ((-252, 30, 13, 3), (-280, -70, 10, 4), (250, 60, 12, 5), (204, -100, 12, 9), (-204, -96, 12, 3)))
    towers = h.piece(rect(150, 0, 286, 320), 34, -4), h.piece(rect(674, 0, 810, 320), -34, 22)
    sc.beam((316, 116), (644, 142), 5, "magenta", 10)
    for q in towers:
        sc.ship(q, 1)
    for x, y in ((314, 44), (644, 72)):
        sc.sparks(x, y, 40, 26, x)
        sc.smoke(x, y - 4, 9, x, .8, n=6)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            dx, dy = (34, -4) if m[0] < 480 else (-34, 22)
            sc.volley((m[0] + dx, m[1] + dy), (480, 330), 3, 10 + i * 5, 38)
    yield "BEAM BROKEN: TWO TOWERS, A WIRE OF LIGHT BETWEEN THEM", sc


# --- 3 Nightfall -----------------------------------------------------------------------------------
SILOS = [(-84, 62), (-128, 42), (-172, 22), (-216, 2), (-100, 14), (-146, -8), (-194, -28), (-240, -48)]
SWEEP = 24.7  # its leading edge


def missile(h, x, y, turn=0, k=1):
    """A missile, nose toward +y."""
    with h.at(x, y, turn, k):
        for s in (-1, 1):
            h.add([(s * 2, -11), (s * 7, -15), (s * 7, -8), (s * 2, -2)], "crimson", 2, 1.5, z=20)
        h.add([(-3, -13), (3, -13), (3, 6), (0, 14), (-3, 6)], "ivory", 4, 3, "dome", z=21)
        h.paint([(-3, 5), (3, 5), (0, 14)], "crimson")
        h.paint(rect(-3, -8, 3, -6), "crimson")


def nightfall(open_=(), guns=(0, 1, 2, 3, 4, 5), bay=True, aim=(480, 470), holes=()):
    """A black flying wing. open_: which silos (0-7 left, 8-15 right) and guns: which turrets (0-2, 3-5) are out."""
    h = Hull(480, 142)
    edge = [(0, 128), (-40, 110), (-318, -18), (-326, -44), (-312, -68), (-264, -98), (-206, -58), (-190, -58), (-128, -114), (-76, -68), (-60, -68), (-38, -96), (0, -96)]
    h.add(edge, "obsidian", 2, 2, z=0)
    # flat faces, each tilted its own way
    f = lambda q, z, gx, gy, shade, fade=(0, 0): h.facet(q, "obsidian", z, gx, gy, shade=shade, fade=fade)
    f([(-128, -28), (-178, 46), (-40, 110), (0, 128), (0, 0)], 12, .02, -.09, 3.4, (.004, -.009))
    f([(-128, -28), (-264, -62), (-326, -44), (-318, -18), (-178, 46)], 12, .02, -.12, 2.7, (.004, -.008))
    f([(-128, -28), (0, 0), (0, -96), (-38, -96), (-60, -68), (-76, -68), (-128, -114)], 12, 0, .1, 4.4, (0, .006))
    f([(-128, -28), (-264, -62), (-264, -98), (-206, -58), (-190, -58), (-128, -114)], 12, -.01, .13, 5, (.004, .004))
    f([(-264, -62), (-326, -44), (-312, -68), (-264, -98)], 9, .05, .16, 5.6, (.02, 0))
    # seams along the wing and across it
    with h.at(-178, 46, SWEEP):
        for y in (-22, -48):
            h.groove([(-140, y), (150, y)], 1.2)
        for x in range(-126, 150, 48):
            h.groove([(x, -8), (x, -70)], 1.2)
        for x, y in ((-104, -9), (-8, -9), (88, -9), (-54, -61), (42, -61)):  # small covers
            h.add(rect(x - 9, y - 4, x + 9, y + 4, 2), None, 1, 1, solid=False, tone=-1.6)
        for x0, x1 in ((-146, -84), (-76, -14), (-6, 56), (64, 126)):
            h.strip([(x0, -4), (x1, -4)], "red", 1.4)
    # engines in the notches of its rear edge
    for x, y, w in ((-198, -58, 17), (-68, -68, 14)):
        h.add([(x - w, y - 1), (x + w, y - 1), (x + w + 6, y + 21), (x + w - 2, y + 27), (x - w + 2, y + 27), (x - w - 6, y + 21)], "gunmetal", 6, 5, z=12, tone=-1)
        h.add(rect(x - w + 2, y - 1, x + w - 2, y + 7), "obsidian", 0, 1, "flat", z=8, tone=-2)
        h.add(rect(x - w + 4, y, x + w - 4, y + 4), "red", 0, 1, "flat", z=9)
        h.vent(x, y + 17, w * 1.5, 9)
    # fins
    for q in ([(-122, -110), (-114, -106), (-92, -44), (-97, -42)], [(-270, -92), (-262, -90), (-246, -52), (-251, -50)]):
        h.add(q, "obsidian", 8, 3, z=14, tone=.8)
    # fuselage: raised, five-sided, a visor in its nose
    f([(-46, 8), (-38, -86), (-20, -96), (0, -96), (0, 8)], 17, .03, .07, 4.6)
    f([(-46, 8), (-30, 80), (0, 116), (0, 8)], 17, .05, -.07, 3.8, (.01, -.006))
    h.add([(-26, -78), (0, -84), (0, 96), (-12, 84), (-28, 20)], None, 2.4, 3, solid=False)
    h.add([(-20, 78), (0, 92), (0, 104), (-13, 92)], "redglass", 3, 3, z=20)
    h.add([(-17, 84), (0, 97)], "red", .3, 1, "flat", solid=False, width=2)
    for y in (-66, -54, -42):
        h.groove([(-25, y), (0, y - 3)], 1.3)
    h.vent(-13, -72, 14, 8)
    for x, y in ((-36, 40), (-41, -20), (-37, -60), (-318, -38), (-262, -78), (-128, -96)):
        h.lamp(x, y, "red", 1.2)
    h.add([(-318, -18), (-326, -44), (-316, -46), (-306, -16)], "crimson", 2, 2, solid=False)
    h.add([(0, 128), (-40, 110), (-34, 102), (0, 118)], "crimson", 2, 2, solid=False)
    # bomb bay
    if bay:
        h.add(rect(-20, -36, 0, 62, 0), "crimson", 1.5, 2, solid=False, tone=-1)
        h.add(rect(-16, -32, 0, 58), "obsidian", 0, 1, "flat", z=6, tone=-2)
        for y in (-15, 18, 47):
            h.add(rect(-13.5, y - 11, -2.5, y + 11, 3), "ivory", 5, 4, "dome", z=8, tone=-1)
            h.paint(rect(-13.5, y + 3, -2.5, y + 6), "crimson")
            h.add(rect(-10, y - 14, -6, y - 9), "gunmetal", 3, 2, z=8)
        for y in (-1, 32):
            h.add(rect(-16, y - 1.5, 0, y + 1.5), "gunmetal", 5, 2, z=10)
    else:
        h.groove([(-20, -36), (-20, 62)], 1.2)
        for y in (-36, 62):
            h.groove([(-20, y), (0, y)], 1.2)
        h.groove([(-1, y) if y % 14 else (-5, y) for y in range(-36, 63, 7)], 1.2)
    h.mirror()
    for i in range(16):
        x, y = SILOS[i % 8]
        s = -1 if i < 8 else 1
        with h.at(-s * x, y, -s * SWEEP):
            if i in open_:
                h.add(rect(-15, -13, 15, 13, 2), "crimson", 2, 2, solid=False, tone=0)
                h.add(rect(-11, -10, 11, 10), "obsidian", -9, 1, "flat", solid=False, tone=-2)
                h.add(rect(-9, -8, 9, 8), "red", .3, 1, "flat", solid=False)
                h.add(disc(0, 0, 8), "obsidian", 0, 1, "flat", z=5, tone=-2)
                h.add(disc(0, 0, 7), "ivory", 3, 2.5, z=8, tone=-1)
                h.add(disc(0, 0, 4.2), "ivory", 2, 2, z=11)
                h.add(disc(0, 0, 1.8), "crimson", 1, 1, "flat", solid=False, tone=0)
                for k in (-1, 1):  # its doors stand up
                    h.add(rect(k * 17 - 3, -13, k * 17 + 3, 13, 1), "obsidian", 8, 2.5, z=14, tone=1.4)
                    h.add([(k * 14.5, -11), (k * 14.5, 11)], "crimson", 0, 1, "flat", solid=False, width=1.6)
            else:
                h.groove(rect(-13, -11, 13, 11) + [(-13, -11)], 1.6)
                h.groove([(0, -11), (0, 11)], 1.6)
                h.add(rect(-11, -9, -1, 10), None, 1.2, 2, solid=False)
                h.add(rect(1, -9, 12, 10), None, 1.2, 2, solid=False)
                for k in (-1, 1):
                    h.paint(rect(k * 8 - 2.5, 5, k * 8 + 2.5, 7), "crimson", 1)
    for i in range(6):
        x, y = ((-56, -34), (-156, -66), (-284, -46))[i % 3]
        x = x if i < 3 else -x
        with h.at(x, y):
            if i in guns:
                h.add(rect(-12, -12, 12, 12, 3), "crimson", 2, 2, solid=False, tone=-.5)
                px, py = h.pt(0, 0)
                h.turret(0, 0, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), 8, "crimson")
            else:
                h.groove(rect(-10, -10, 10, 10) + [(-10, -10)], 1.4)
                h.groove([(-10, -10), (10, 10)], 1.4)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def nightfall_fight():
    sc = Scene("clouds")
    h = nightfall(range(16), aim=(392, 462), holes=((-196, 2, 22, 5), (-176, -14, 14, 8)))
    sc.ship(h, .45)
    sc.blast(290, 142, 26, 6)
    sc.smoke(300, 122, 9, 3, .75, n=9, dx=.1)
    paths = [((556, 206), (560, 300), (520, 372)), ((604, 186), (636, 290), (604, 390)), ((648, 164), (704, 270), (690, 372)), ((692, 144), (770, 250), (770, 340)),
             ((404, 206), (396, 262), (424, 320)), ((352, 186), (314, 290), (330, 372)), ((626, 134), (700, 170), (836, 288)), ((244, 142), (190, 250), (214, 344))]
    air = Hull(0, 0)
    for i, q in enumerate(paths):
        missile(air, *sc.trail(q, i * 20), 1.25)
    sc.ship(air)
    for x, y, r in ((480, 330, 26), (462, 432, 26), (500, 500, 26)):  # where the bombs will land
        d = np.hypot(X - x, (Y - y) * 1.15)
        sc.c[np.abs(d - r) < 1.2] = SHOT[:3]
        sc.c[(d < r) & ((X + Y) // 4 % 3 == 0)] *= .72
        for k in range(4):
            sc.c[int(y) - 1:int(y) + 1, int(x) - 8 + k * 5:int(x) - 6 + k * 5] = SHOT[:3]
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, (392, 466), 5, 10 + i * 6, 52)
    sc.gun(384, 414, -.13, 7)
    sc.me(392, 462)
    return sc


def nightfall_states():
    sc = Scene("clouds")
    h = nightfall((), (), False)
    sc.ship(h, .45)
    for i, (x, y, a) in enumerate(((330, 178, -.9), (410, 206, -.4), (548, 208, .5), (618, 182, 1.0))):
        sc.gun(x + (480 - x) * -.1, y + 92, math.atan2((x - 480) * .1, 60) * -.3, 2, 40)
        sc.sparks(x, y, 26, 26, i, "plasma", 20, 160)
        sc.gun(x + math.sin(a) * 16, y + 16 + abs(a) * 8, math.pi - a * .8, 2, 30)
    yield "SHUT: NOTHING TO SEE, NOTHING TO HIT, SHOTS GLANCE OFF", sc
    sc = Scene("clouds")
    h = nightfall((), range(6), True, (560, 330), ((-14, 66, 9, 3), (30, -50, 11, 5)))
    seam = [(426, 20), (426, 92), (414, 92), (414, 126), (426, 126), (426, 160), (414, 160), (414, 194), (426, 194), (426, 252)]
    other = [(960 - x, y) for x, y in seam]
    for s, q in ((-1, seam + [(150, 262), (150, 20)]), (1, other + [(810, 262), (810, 20)])):
        w = h.piece(q, s * 46, 44)
        w.go = (1, 0, 0, 1, 0, 0)
        for k in range(7):
            w.hole(480 + s * (102 + (k * 53) % 190), 128 + (k * 37) % 90, 11 + k % 3 * 5, k + 3)
        c, m, _ = w.lit()
        sc.c[m] = c[m] * .62  # already falling
        for k in range(3):
            sc.blast(480 + s * (150 + k * 62), 168 - k * 22, 17 - k * 3, k + 4)
            sc.smoke(480 + s * (150 + k * 62), 158 - k * 22, 9, k * 5, .7, n=7)
    core = h.piece(seam + [(460, 280), (500, 280)] + other[::-1], 0, 34)
    sc.beam((452, 74), (452, 20), 9, "ember", 10)
    sc.beam((508, 74), (508, 20), 9, "ember", 10)
    sc.ship(core, .45)
    for k in (-1, 0, 1):
        sc.volley((480 + k * 8, 300), (480 + k * 60, 540), 2, 6, 24)
    yield "IT DROPS ITS WINGS, AND THE MIDDLE DIVES AT YOU", sc


# --- 4 Dynamo --------------------------------------------------------------------------------------
def insulator(h, x, y, turn=0, n=5, r=16, glow="plasma"):
    """A stack of ceramic discs with an electrode at its end, pointing down the screen and turned by turn."""
    with h.at(x, y, turn):
        h.add(rect(-r - 3, -8, r + 3, 4, 3), "gunmetal", 7, 4, z=12)
        h.add(rect(-6, 0, 6, n * 9 + 10), "gunmetal", 5, 5, "dome", z=5)
        for k in range(n):
            w = r - k * 1.2
            h.add(rect(-w, 4 + k * 9, w, 12 + k * 9, 3), "ivory", 8, 4, "dome", z=6 + (n - k) * .4, tone=1)
        q = n * 9 + 4
        h.add([(-9, q), (9, q), (12, q + 9), (6, q + 20), (-6, q + 20), (-12, q + 9)], "gold", 6, 5, z=8)
        h.add(disc(0, q + 10, 5.5), glow, 0, 1, "flat", z=14)
        return h.pt(0, q + 22)


def coil(h, x, y, r0, r1, a0, a1, turns=6, metal="gold"):
    """A copper winding laid across a piece of a ring."""
    h.add(wedge(x, y, r0, r1, a0, a1), "obsidian", 2, 2, z=8, tone=-1)
    for k in range(turns):
        r = r0 + 2 + (r1 - r0 - 4) * (k + .5) / turns
        h.add(wedge(x, y, r - (r1 - r0) / turns * .42, r + (r1 - r0) / turns * .42, a0 + 2, a1 - 2), metal, 4, 2.2, "dome", z=11, tone=-.4)


def dynamo(spin=0, dead=(), aim=(480, 470), holes=(), at=(480, 146)):
    """A power plant: a spinning rotor in a ring of copper coils, a transformer on each side."""
    h = Hull(*at)
    # arms that carry the pods
    for y in (-52, 34):
        h.add(rect(-200, y - 12, 0, y + 12), "gunmetal", 8, 6, z=1)
        h.plates(rect(-160, y - 8, -128, y + 8), (12, 20), 2, None, 1.4, 0)
    # pod: a transformer in ivory armour, two fans, two big insulators
    for x in (-262, -226, -190):
        h.nozzle(x, -88, 28, 13, glow="plasma")
    h.add([(-296, -94), (-178, -94), (-152, -66), (-146, 30), (-168, 66), (-290, 66), (-314, 34), (-314, -60)], "obsidian", 7, 5, z=0)
    for y in range(-58, 32, 7):  # cooling fins
        h.add(rect(-320, y, -300, y + 4), "gunmetal", 7, 2, z=2)
    h.add([(-292, -88), (-182, -88), (-160, -64), (-154, 26), (-172, 58), (-286, 58), (-304, 32), (-304, -58)], "gunmetal", 9, 7, z=5)
    h.add([(-298, -56), (-286, -80), (-240, -80), (-240, -54), (-272, -46), (-272, 14), (-298, 28)], "ivory", 6, 6, z=13)
    h.add([(-228, -80), (-186, -80), (-168, -61), (-166, -34), (-196, -34), (-196, -54), (-228, -54)], "ivory", 6, 6, z=13)
    h.add([(-298, 36), (-272, 24), (-236, 24), (-236, 50), (-284, 50)], "ivory", 6, 6, z=13)
    h.add([(-224, 24), (-164, 24), (-176, 50), (-224, 50)], "ivory", 6, 6, z=13)
    h.plates([(-266, -44), (-202, -44), (-202, -28), (-160, -28), (-158, 18), (-266, 18)], (18, 16), 6, "gunmetal", 1.6, .35)
    x, y = -231, -14  # a big fan
    h.add(disc(x, y, 31), "steel", 5, 4, z=15)
    h.add(disc(x, y, 26), "obsidian", 0, 1, "flat", z=9, tone=-1.5)
    for k in range(9):
        a = k * 40 + 12 - spin
        h.add([pol(x, y, 6, a), pol(x, y, 25, a - 6), pol(x, y, 25, a + 17), pol(x, y, 9, a + 34)], "gunmetal", 3.5, 5, z=11, tone=-.4)
    h.add(disc(x, y, 8), "gold", 5, 5, "dome", z=16)
    for k in range(4):
        h.add(bar(pol(x, y, 9, 45 + k * 90), pol(x, y, 29, 45 + k * 90), 3), "steel", 1.6, 1.5, z=18, tone=-.6)
    for y in (-66, -40, 14, 40):
        h.lamp(-291, y, "plasma", 1.4)
    h.bolts([(-280, -72), (-246, -72), (-246, -60), (-222, -72), (-190, -72), (-290, -50), (-290, 16), (-266, 32), (-242, 32), (-242, 44), (-218, 32), (-176, 32), (-182, 44)])
    # stator: a ring of coils in a finned casing
    R = 128
    for k in range(36):
        h.add(bar(pol(0, 0, R - 6, k * 10 + 5), pol(0, 0, R + 8, k * 10 + 5), 14, 12), "gunmetal", 6, 3, z=2, tone=-.5)
    h.add(disc(0, 0, R), "gunmetal", 9, 7, z=4)
    h.add(disc(0, 0, R - 12), "obsidian", 0, 1, "flat", z=6, tone=-1)
    for k in range(12):
        a = k * 30 + 15
        coil(h, 0, 0, 78, 112, a - 11, a + 11)
        h.add(bar(pol(0, 0, 74, a + 15), pol(0, 0, 116, a + 15), 7, 12), "steel", 6, 3, z=8)
        h.bolts([pol(0, 0, 104, a + 15), pol(0, 0, 88, a + 15)])
    for k in range(24):
        h.bolts([pol(0, 0, R - 6, k * 15 + 7)])
    h.add(disc(0, 0, 76), "steel", 6, 3, z=9)
    h.add(disc(0, 0, 70), "plasma", 0, 1, "flat", z=6)
    h.add(disc(0, 0, 66), "obsidian", 0, 1, "flat", z=5, tone=-2)
    h.t[h.m == NM["ivory"]] += 1
    h.mirror()
    for k in range(4):  # rotor: four poles, each wound with copper
        with h.at(0, 0, spin + k * 90):
            h.add([(-9, 0), (9, 0), (9, 48), (-9, 48)], "gunmetal", 5, 3, z=7)
            for y in range(24, 47, 5):
                h.add(rect(-12, y, 12, y + 4, 1), "gold", 4, 2, "dome", z=11, tone=-.3)
            h.add(wedge(0, 0, 47, 65, 62, 118), "steel", 6, 5, z=10)
            h.strip([pol(0, 0, 56, 70), pol(0, 0, 57, 90), pol(0, 0, 56, 110)], "plasma", 1.2)
    h.add(disc(0, 0, 27), "gunmetal", 6, 4, z=11)
    h.dome(0, 0, 17, "glass", "gold", 7, 6)
    h.add(disc(0, 0, 8), "plasma", 0, 1, "flat")
    # armour over the front of the ring, busbars, and the electrodes
    for s in (-1, 1):
        a0, a1 = (52, 84) if s > 0 else (96, 128)
        h.add(wedge(0, 0, 100, R + 13, a0, a1), "ivory", 7, 7, z=15, tone=1)
        h.bolts([pol(0, 0, q, a) for q in (107, R + 6) for a in (a0 + 4, (a0 + a1) / 2, a1 - 4)])
        for y in (-62, -52):
            h.add([(s * 116, y), (s * 150, y), (s * 160, y + 8), (s * 176, y + 8)], "gold", 5, 3, z=19, width=5)
    out = []
    for i, (x, y, t) in enumerate(((-272, 60, 10), (-198, 60, -4), (198, 60, 4), (272, 60, -10))):
        if i in dead:
            h.add(rect(x - 19, y - 8, x + 19, y + 4, 3), "gunmetal", 7, 4, z=12, tone=-2)
            h.add(rect(x - 14, y + 4, x + 11, y + 12, 3), "ivory", 6, 4, "dome", z=6, tone=-2)
            h.hole(x + 6, y + 12, 7, i + 3)
        else:
            out.append(insulator(h, x, y, t))
    for s in (-1, 1):
        for y in (34, -52):
            px, py = h.pt(s * 136, y)
            h.turret(s * 136, y, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), 11, "gold")
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    h.out = out
    return h


def dynamo_fight():
    sc = Scene("edge_of_space")
    h = dynamo(24, aim=(566, 452))
    sc.ship(h)
    e = h.out
    balls = [(150, 356), (264, 402), (372, 372), (704, 408), (822, 352)]
    sc.bolt_of_lightning(e[0], balls[0], 3)
    sc.bolt_of_lightning(balls[0], balls[1], 5, forks=1)
    sc.bolt_of_lightning(balls[1], balls[2], 7, forks=1)
    sc.bolt_of_lightning(balls[2], (404, 540), 8)
    sc.bolt_of_lightning(e[3], balls[4], 11)
    sc.bolt_of_lightning(balls[4], balls[3], 12, forks=1)
    sc.bolt_of_lightning(balls[3], (668, 540), 13)
    for x, y in balls:
        sc.orb(x, y, 13)
    for r in (160, 186, 214, 244):  # its pull
        sc.arc(480, 146, r, 56, 124, (120, 220, 255), .34, 1)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, (566 + (i - 4) * 14, 470), 6, 10 + i * 5, 46)
    for k in range(8):  # your shots, bent towards the magnet
        t = k / 8
        x, y = 558 - 44 * t ** 2.2, 402 - 150 * t
        sc.gun(x, y, -.02 - t * .7, 1)
    sc.sparks(508, 254, 26, 20, 4, "plasma")
    sc.me(560, 452)
    return sc


def dynamo_states():
    sc = Scene("edge_of_space")
    h = dynamo(52, (1,), (600, 330), ((-230, 10, 17, 3), (-252, 34, 11, 5), (-196, 30, 10, 8)))
    sc.ship(h)
    for i, (p0, q0) in enumerate((((372, 170), (282, 206)), ((206, 262), (268, 206)), ((282, 206), (232, 120)), ((282, 206), (322, 92)))):
        sc.bolt_of_lightning(p0, q0, i + 20, jag=.24, forks=2)
    sc.orb(282, 208, 14)
    sc.blast(246, 166, 24, 3)
    sc.smoke(240, 146, 10, 4, .75, n=7)
    sc.bolt_of_lightning(h.out[1], (650, 340), 31)
    for i, m in enumerate(h.muzzles[4:]):
        sc.volley(m, (600 + i * 12, 340), 3, 12 + i * 9, 38)
    yield "INSULATOR BROKEN: ITS OWN LIGHTNING BURNS IT", sc
    sc = Scene("edge_of_space")
    h = dynamo(18, (), (480, 470), ((-88, -60, 15, 4), (70, 88, 12, 2), (104, -20, 11, 7), (-40, 104, 10, 6)))
    ring = h.piece(disc(480, 146, 137), 40, 20)
    for i, a0 in enumerate((24, 78, 132, 196, 250, 318)):
        q0, p0 = pol(520, 166, 300 if i in (1, 2) else 250, a0), pol(520, 166, 132, a0)
        sc.bolt_of_lightning(p0, q0, i + 40, jag=.2)
    sc.arc(520, 166, 150, 150, 260, (120, 220, 255), .5, 1.5)
    sc.arc(520, 166, 158, 165, 245, (120, 220, 255), .3, 1.5)
    sc.ship(ring)
    sc.sparks(428, 82, 40, 40, 4)
    sc.smoke(436, 86, 9, 4, .7, n=6)
    yield "AT LAST THE RING BREAKS FREE AND ROLLS ROUND THE SCREEN", sc


# --- 5 Phalanx -------------------------------------------------------------------------------------
def tile(h, x, y, turn=0, kind="wall", z=0, k=1.13, aim=None):
    """One of its shields: a thick six-sided plate, its front toward +y. kind: wall, gun, coil or bomb."""
    r = 30
    with h.at(x, y, turn, k):
        h.add(ngon(0, 0, r, 6, 30), "obsidian", 3, 2, z=z)
        h.add(ngon(0, 0, r - 1.5, 6, 30), "steel", 7, 9, z=z + 1)
        for k in (0, 3):  # locks for the next one
            h.add(bar(pol(0, 0, r * .866 - 8, k * 60), pol(0, 0, r * .866 - .5, k * 60), 12, 9), "gunmetal", 6, 3, z=z + 4, tone=-.5)
        h.add(ngon(0, 0, r - 10, 6, 30), "gunmetal", 1.5, 1.5, z=z + 10, tone=-1)
        top = z + 11.5
        if kind == "wall":
            h.add(ngon(0, 0, 16.5, 6, 30), "teal", 7, 8, z=top)
            h.add(ngon(0, 0, 7.5, 6, 30), "obsidian", 0, 1, "flat", z=top + 5)
            h.add(ngon(0, 0, 5, 6, 30), "acid", 0, 1, "flat", z=top + 5)
        elif kind == "coil":
            for q in (16, 11.5, 7):
                h.add(disc(0, 0, q), "gold", 4, 2.2, "dome", z=top)
                h.add(disc(0, 0, q - 3), "obsidian", 0, 1, "flat", z=top, tone=-1)
            h.add(disc(0, 0, 5), "acid", 0, 1, "flat", z=top + 1)
        elif kind == "bomb":
            h.add(ngon(0, 0, 16.5, 6, 30), "gold", 5, 4, z=top)
            h.add(ngon(0, 0, 11, 6, 30), "obsidian", 0, 1, "flat", z=top + 2)
            h.add(ngon(0, 0, 8.5, 6, 30), "ember", 0, 1, "flat", z=top + 2)
            for k in range(3):
                h.add([pol(0, 0, 11, k * 60), pol(0, 0, 11, k * 60 + 180)], "gunmetal", 4, 1, z=top + 2, width=2)
        else:
            a = 0
            if aim:
                px, py = h.pt(0, 0)
                a = -math.degrees(math.atan2(aim[0] - px, aim[1] - py)) - math.degrees(math.atan2(h.go[1], h.go[0]))
            h.turret(0, 0, a, 11, "teal", length=34)


def wall():
    """The formation it comes in: a honeycomb of 31 shields, the ship in the middle."""
    kinds = {(0, 1): "gun", (0, 3): "gun", (0, 5): "gun", (0, 7): "gun", (1, 0): "gun", (1, 9): "gun", (1, 2): "bomb", (1, 7): "bomb",
             (2, 1): "coil", (2, 7): "coil", (3, 2): "bomb", (3, 7): "bomb", (3, 1): "coil", (3, 8): "coil"}
    out = []
    for row, (n, y) in enumerate(((9, 102), (10, 51), (9, 0), (10, -51))):
        for k in range(n):
            if row == 2 and 3 <= k <= 5 or row == 3 and k not in (1, 2, 3, 6, 7, 8):
                continue  # room for the ship itself
            out.append(((k - (n - 1) / 2) * 59, y, 0, kinds.get((row, k), "wall")))
    return out


def command_ship(h, x, y, turn=0):
    """The six-sided ship that holds the shields together; at its corners are the masts that steer them."""
    with h.at(x, y, turn):
        for q in (-39, -13, 13, 39):
            h.nozzle(q, -58 + abs(q) * .5, 24, 16, glow="acid")
        for k in range(6):  # masts
            a = k * 60 + 30
            h.add(bar(pol(0, 0, 60, a), pol(0, 0, 88, a), 18, 11), "gunmetal", 7, 5, z=4)
            h.add(disc(*pol(0, 0, 91, a), 10), "steel", 6, 5, z=5)
            h.add(disc(*pol(0, 0, 91, a), 5.5), "acid", 0, 1, "flat", z=11)
        h.add(ngon(0, 0, 74, 6, 30), "obsidian", 6, 4, z=2)
        for k in range(6):  # a ring of armour
            a = k * 60
            o = [pol(0, 0, 70, a - 27), pol(0, 0, 70, a + 27), pol(0, 0, 50, a + 25), pol(0, 0, 50, a - 25)]
            h.add(o, "steel" if k % 3 else "teal", 9, 8, z=6)
            c = pol(0, 0, 55, a)
            with h.at(*c, a):
                h.vent(0, 0, 7, 22)
                h.bolts([(5, -22), (5, 22), (-3, -18), (-3, 18)])
        h.add(ngon(0, 0, 47, 6, 30), "obsidian", 0, 1, "flat", z=7, tone=-1)
        for k in range(12):
            h.lamp(*pol(0, 0, 42.5 if k % 2 else 38.5, k * 30), "acid", 1.4)
        h.add(ngon(0, 0, 35, 6, 30), "teal", 10, 9, z=8)
        for k in range(6):
            h.groove([pol(0, 0, 20, k * 60 + 30), pol(0, 0, 35, k * 60 + 30)], 1.4)
            h.bolts([pol(0, 0, 25, k * 60 + 14), pol(0, 0, 25, k * 60 - 14)])
        h.dome(0, 0, 15, "glass", "gold", 8, 6)
        h.add(disc(0, 0, 8), "acid", 0, 1, "flat")


def phalanx(tiles=None, at=(0, -51), aim=(480, 470), holes=()):
    """A command ship and its shields, wherever they are now."""
    h = Hull(480, 160)
    tiles = wall() if tiles is None else tiles
    with h.at(*at, 0, .93):
        command_ship(h, 0, 0)
    for x, y, turn, kind in tiles:
        tile(h, x, y, turn, kind, aim=aim if kind == "gun" and not turn else None)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def phalanx_fight():
    sc = Scene("space")
    px, py, n = 566, 384, 13
    ring = [(*pol(px - 480, py - 160, 126, k * 360 / n + 8), k * 360 / n + 98, "gun" if k % 2 else "wall") for k in range(n) if k != 3]
    left = [t for i, t in enumerate(wall()) if i in (19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 21)]
    h = phalanx(left + ring, holes=((-172, 56, 14, 4),))
    for k in range(n):  # the light that steers them
        if k != 3:
            x, y = pol(px, py, 126, k * 360 / n + 8)
            for q in along((480, 109), (x, y), 60)[::2]:
                sc.c[int(q[1]) - 1:int(q[1]) + 1, int(q[0]) - 1:int(q[0]) + 1] = RGB[NM["acid"], 1]
    sc.ship(h)
    for k in range(n):
        a = k * 360 / n + 8
        if k % 2 and k != 3:
            for r in (84, 56):
                for d in (-5, 5):
                    sc.ball(*pol(px, py, r, a + d * 40 / r))
    x, y = pol(px, py, 126, 3 * 360 / n + 8)
    sc.blast(x, y, 24, 5)
    sc.sparks(x, y, 50, 52, 4)
    for i, (x0, y0) in enumerate(((263, 100), (322, 100), (640, 100), (700, 160), (244, 160))):
        sc.volley((x0, y0 + 30), (px - 330 + i * 60, 540), 7, 10 + i * 7, 46)
    sc.gun(px + 22, py + 20, 2.36, 2, 30)
    sc.me(px, py)
    return sc


def phalanx_states():
    sc = Scene("space")
    spear = [((k - r / 2) * 59 + 76, 84 - 51 * r, 0, "gun" if r == 1 else "wall") for r in range(4) for k in range(r + 1)]
    rest = [t for t in wall() if t[1] < 10 and t[0] < 0]
    h = phalanx(rest + spear, (-150, -44), (556, 330))
    sc.lane(490, 622, 246)
    sc.streak(470, 642, 0, 150, RGB[NM["acid"], 3], .7, 40)
    sc.ship(h)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, (400 + i * 70, 360), 3, 10 + i * 7, 40)
    yield "SPEAR: TEN SHIELDS CHARGE DOWN A MARKED LANE", sc
    sc = Scene("space")
    shell = [(*pol(0, 0, 107, k * 60), k * 60 - 90, "wall" if k % 2 else "coil") for k in range(6) if k != 1]
    shell += [(*pol(0, 0, 120, k * 60 + 30), k * 60 - 60, "gun") for k in range(6) if k not in (1, 4)]
    h = phalanx(shell, (0, 0), (560, 330), ((22, 30, 13, 3), (-104, 8, 9, 5), (30, 104, 12, 8)))
    sc.ship(h)
    sc.sparks(504, 190, 40, 30, 5, "acid")
    sc.smoke(498, 184, 8, 5, .8, n=8)
    sc.gun(548, 262, -.62, 3, 28)
    for k in range(18):
        if k % 9 not in (2, 3):
            for r in (176, 216):
                sc.ball(*pol(480, 160, r, k * 20 + (10 if r > 200 else 0)))
    yield "SHELL: THE LAST ONES CLOSE ROUND THE SHIP. FIND THE GAPS", sc


# --- 6 Vault ---------------------------------------------------------------------------------------
def vault_door(h, x, y, turn=0, locks=(1,) * 8, holes=(), rams=()):
    """The round door: a toothed rim that rolls along its rail, eight locking bolts, a dial and a wheel.
    rams: (which bolt, how far out) for those it strikes with."""
    with h.at(x, y, turn):
        for k, r in rams:
            a = k * 45 + 22.5
            h.add(bar(pol(0, 0, 90, a), pol(0, 0, r, a), 22), "steel", 11, 10, "dome", z=24, tone=.6)
            for q in range(150, int(r) - 20, 46):
                h.add(bar(pol(0, 0, q, a), pol(0, 0, q + 8, a), 26), "gold", 13, 4, z=24)
            h.add(bar(pol(0, 0, r - 22, a), pol(0, 0, r, a), 30, 22), "gunmetal", 14, 7, z=24)
        for k in range(8):  # the bolts, out or drawn in
            a = k * 45 + 22.5
            if locks[k]:
                h.add(bar(pol(0, 0, 90, a), pol(0, 0, 140, a), 18), "steel", 9, 8, "dome", z=6, tone=.6)
                h.add(bar(pol(0, 0, 133, a), pol(0, 0, 140, a), 14), "gunmetal", 4, 3, z=11)
        h.gear(0, 0, 122, 16, 0, "gunmetal", 8, 6, 12)
        h.add(disc(0, 0, 105), "steel", 7, 8, z=12)
        for k in range(32):
            h.bolts([pol(0, 0, 95, k * 11.25)])
        h.add(disc(0, 0, 88), "obsidian", -4, 1.5, solid=False)
        for k in range(8):  # collars where the bolts run
            a = k * 45 + 22.5
            h.add(bar(pol(0, 0, 60, a), pol(0, 0, 86, a), 13), "steel", 7, 6, "dome", z=13, tone=.6)
            h.add(bar(pol(0, 0, 68, a), pol(0, 0, 78, a), 21, 23), "gold", 8, 4, z=14)
            h.add(wedge(0, 0, 63, 85, a + 13, a + 32), "gunmetal", 5, 4, z=14)
            h.bolts([pol(0, 0, 80, a + 17), pol(0, 0, 80, a + 28), pol(0, 0, 68, a + 22.5)])
        h.add(disc(0, 0, 59), "gunmetal", 8, 5, z=14)
        for k in range(40):  # a dial
            h.add([pol(0, 0, 48 if k % 5 else 45, k * 9), pol(0, 0, 53, k * 9)], "gold" if k % 5 == 0 else "steel", .5, 1, "flat", solid=False, width=2 if k % 5 == 0 else 1)
        h.add(disc(0, 0, 41), "steel", 4, 4, z=21)
        h.add(disc(0, 0, 34), "obsidian", 0, 1, "flat", z=21, tone=-1)
        for k in range(5):  # and the wheel that turns it
            h.add(bar((0, 0), pol(0, 0, 40, k * 72 - 90), 8, 6), "gold", 6, 3, "dome", z=26)
            h.add(disc(*pol(0, 0, 51, k * 72 - 90), 5), "gold", 6, 4, "dome", z=27)
            h.add(bar(pol(0, 0, 38, k * 72 - 90), pol(0, 0, 50, k * 72 - 90), 5), "gold", 5, 3, "dome", z=27)
        h.add([pol(0, 0, 38, k * 10) for k in range(37)], "gold", 6, 3.5, "dome", z=27, width=7)
        h.add(disc(0, 0, 15), "gold", 6, 4, z=28)
        h.add(disc(0, 0, 9), "obsidian", 1, 1, "flat", z=33)
        h.add(disc(0, 0, 7), "plasma", 0, 1, "flat", z=34)
        for x, y, r, seed in holes:
            h.hole(x, y, r, seed)


def vault(door=0.0, locks=(1,) * 8, aim=(480, 470), holes=(), door_holes=(), guns=(1, 1, 1, 1), rams=(), turn=0):
    """A strongroom that flies. door: 0 shut to 1 rolled away to the left, None gone."""
    h = Hull(480, 148)
    for x in (-250, -214, -178, -142):
        h.nozzle(x, -118, 28, 14, glow="plasma")
    h.add([(-306, -64), (-270, -116), (-112, -124), (-84, -138), (0, -138), (0, 142), (-84, 142), (-112, 128), (-262, 118), (-306, 60)], "obsidian", 8, 6, z=0)
    # armour blocks
    blocks = [[(-300, -62), (-267, -110), (-196, -113), (-196, -52), (-300, -44)], [(-190, -113), (-116, -118), (-88, -131), (-60, -131), (-86, -106), (-128, -60), (-190, -53)],
              [(-300, -36), (-150, -48), (-138, -28), (-138, 28), (-150, 44), (-300, 36)],
              [(-300, 44), (-196, 52), (-196, 88), (-262, 84), (-300, 56)], [(-190, 53), (-128, 60), (-112, 80), (-112, 92), (-190, 88)]]
    for i, q in enumerate(blocks):
        h.add(q, "gunmetal", 11, 9, z=7)
        cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        h.plates([(cx + (x - cx) * .8, cy + (y - cy) * .7) for x, y in q], (30, 24), 40 + i, None, 1.6, .35)
    for y in (-44, 40):  # pipes in the seams
        h.tube([(-302, y + (4 if y < 0 else 0)), (-150, y + (-8 if y < 0 else 8))], 4, "gold", 8, 24)
    for q in ([(-300, -20), (-284, -20), (-284, 20), (-300, 20)],):
        h.add(q, "gold", 4, 4, z=18)
    h.vent(-292, 0, 8, 26, up=True)
    # rams that push the door along
    for y in (-14, 14):
        h.add(rect(-276, y - 7, -196, y + 7, 2), "steel", 8, 6, "dome", z=16)
        h.add(rect(-200, y - 4, -112, y + 4), "steel", 6, 4, "dome", z=16, tone=1)
        for x in (-272, -238, -204):
            h.add(rect(x, y - 8, x + 6, y + 8), "gunmetal", 9, 3, z=17)
    # the toothed rail
    h.add([(-300, 94), (0, 118), (0, 142), (-300, 118)], "obsidian", 5, 3, z=8)
    for x in range(-292, 0, 22):
        y = 101 + (x + 300) * .08
        h.add([(x, y + 12), (x + 4, y), (x + 11, y + .8), (x + 15, y + 13)], "gold", 5, 3, z=11)
    h.add([(-300, 112), (0, 136), (0, 142), (-300, 118)], "gold", 5, 3, z=11, tone=-.5)
    # the well behind the door
    h.add(disc(0, 0, 134), "steel", 6, 5, z=10)
    h.add(disc(0, 0, 126), "obsidian", 0, 1, "flat", z=4, tone=-1.5)
    for k in range(24):
        h.lamp(*pol(0, 0, 130, k * 15 + 7.5), "plasma", 1.3)
    for r, z, mat in ((104, 6, "gunmetal"), (84, 10, "steel"), (64, 12, "gunmetal")):
        h.add(disc(0, 0, r), mat, 4, 4, z=z)
        h.add(disc(0, 0, r - 9), "obsidian", 0, 1, "flat", z=z - 3, tone=-1.4)
    for k in range(12):
        a = k * 30 + 15
        h.add(bar(pol(0, 0, 52, a), pol(0, 0, 100, a), 6, 12), "gunmetal", 5, 4, z=11)
        h.add(disc(*pol(0, 0, 74, a), 3), "plasma", 0, 1, "flat", z=17)
    h.add(disc(0, 0, 50), "gold", 6, 4, z=14)
    h.add(disc(0, 0, 43), "obsidian", 0, 1, "flat", z=12, tone=-2)
    h.add(disc(0, 0, 38), "plasma", 0, 1, "flat", z=12)
    h.mirror()
    if door is not None:
        x = -186 * door
        vault_door(h, x, 2, math.degrees(x / 118) + turn, locks if not door else (0,) * 8, door_holes, rams)
    for i, (x, y) in enumerate(((-236, -84), (236, -84), (-226, 70), (226, 70))):
        if guns[i] and not (door and x < 0):
            px, py = h.pt(x, y)
            h.turret(x, y, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), 14, "gold", 3)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def vault_fight():
    sc = Scene("alien_descent")
    me = 662, 452
    h = vault(1, aim=me, holes=((116, 40, 15, 3), (236, -16, 12, 6)), door_holes=((-34, 74, 10, 4), (22, 88, 8, 2)))
    sc.ship(h)
    sc.beam((480, 148), (396, 560), 30, "plasma", 16)
    sc.orb(480, 148, 44)
    for i, m in enumerate(h.muzzles):
        for d in (-1, 0, 1):
            sc.volley(m, (me[0] + d * 110 + (i % 3 - 1) * 16, me[1] + 40), 6, 4 + (i * 11) % 40, 48)
    sc.gun(652, 404, -.62, 6)
    sc.sparks(524, 190, 30, 24, 7, "plasma")
    for k in range(3):
        sc.smoke(600 + k * 118, 186 - k * 40, 7, k * 9, .7, n=6)
    sc.me(*me)
    return sc


def vault_states():
    sc = Scene("alien_descent")
    h = vault(0, (0, 0, 0, 1, 1, 1, 1, 1), (560, 340), ((-60, 118, 10, 3), (196, 74, 11, 6)), rams=((0, 250), (1, 186), (2, 250)), turn=22.5)
    sc.ship(h)
    for a0 in (45, 135):
        x, y = pol(480, 150, 256, a0)
        sc.sparks(x, y, 30, 26, int(x), "plasma", a0 - 60, a0 + 60)
    for i, m in enumerate(h.muzzles[::3]):
        sc.volley(m, (420 + i * 40, 350), 3, 12 + i * 9, 38)
    yield "SHUT: THE DOOR TURNS AND STRIKES WITH ITS LOCKING BOLTS", sc
    sc = Scene("alien_descent")
    h = vault(None, aim=(330, 330), holes=((-196, 10, 24, 3), (-168, 26, 16, 5), (150, -96, 14, 8), (208, 90, 13, 2), (62, 60, 10, 4), (-236, 72, 15, 7)), guns=(1, 1, 0, 1))
    sc.ship(h)
    sc.beam((480, 148), (300, 420), 13, "plasma", 12)
    sc.orb(480, 148, 40)
    for x, y in ((290, 156), (632, 50), (246, 214)):
        sc.blast(x, y, 17, x)
        sc.smoke(x, y - 8, 9, y, .8, n=7)
    d = Hull(0, 0)
    vault_door(d, 690, 236, 40, (0,) * 8, ((48, -70, 15, 4), (-78, 20, 12, 6), (20, 92, 11, 8)))
    sc.arc(690, 236, 132, 290, 400, (255, 214, 150), .6, 1.5)
    sc.arc(690, 236, 140, 300, 390, (255, 214, 150), .4, 1.5)
    sc.ship(d)
    sc.sparks(620, 338, 50, 50, 4, "ember", 180, 290)
    yield "THE DOOR COMES OFF ITS RAIL AND ROLLS ACROSS THE SCREEN", sc


# --- 7 Juggernaut ----------------------------------------------------------------------------------
BELT_X, BELT_R, LINKS = 188, 100, 30  # half its straight part, its bends, its plates


def belt(s):
    """Where the plate at 0..1 of the way round is, and which way it faces (0 = down the screen)."""
    bend = math.pi * BELT_R
    s = s % 1 * (4 * BELT_X + 2 * bend)
    if s < 2 * BELT_X:
        return BELT_X - s, BELT_R, 0
    s -= 2 * BELT_X
    if s < bend:
        q = s / BELT_R
        return -BELT_X - math.sin(q) * BELT_R, math.cos(q) * BELT_R, math.degrees(q)
    s -= bend
    if s < 2 * BELT_X:
        return -BELT_X + s, -BELT_R, 180
    q = (s - 2 * BELT_X) / BELT_R
    return BELT_X + math.sin(q) * BELT_R, -math.cos(q) * BELT_R, 180 + math.degrees(q)


def juggernaut(run=0.0, gone=(), hot=(), aim=(480, 470), holes=(), loose=()):
    """A hull inside an endless belt of armour. run: how far the belt has moved, in plates; gone: plates shot off;
    hot: plates just welded on again; loose: (x, y, turn) of plates on an end that has torn free."""
    h = Hull(480, 148)
    # what the belt runs on, and the hull inside it
    out = lambda d: [(x + math.cos(math.radians(a + 90)) * d, y + math.sin(math.radians(a + 90)) * d) for x, y, a in (belt(k / 90) for k in range(90))]
    h.add(out(-2), "obsidian", 5, 4, z=0, tone=-.5)
    h.add(out(-26), "obsidian", 3, 3, z=4, tone=-1)
    for s in (-1, 1):
        h.gear(s * BELT_X, 0, 74, 18, 6 - run * 20, "gunmetal", 7, 6, 10, 46, 6)
        h.add(disc(s * BELT_X, 0, 24), "steel", 5, 4, z=12)
        h.add(disc(s * BELT_X, 0, 13), "gold", 6, 6, "dome", z=17)
        h.bolts([pol(s * BELT_X, 0, 18.5, k * 60 - run * 20) for k in range(6)])
    h.add([(-116, -70), (116, -70), (132, -50), (132, 46), (108, 70), (-108, 70), (-132, 46), (-132, -50)], "gunmetal", 9, 7, z=6)
    h.add([(-108, -62), (108, -62), (122, -46), (122, 42), (101, 62), (-101, 62), (-122, 42), (-122, -46)], "chitin", 5, 5, z=14)
    h.plates([(-103, -57), (103, -57), (116, -43), (116, 39), (98, 57), (-98, 57), (-116, 39), (-116, -43)], (28, 24), 12, "chitin", 1.6, .4)
    for s in (-1, 1):
        for y in (-34, -16):  # its furnace shows through the grilles
            h.vent(s * 88, y, 34, 11, 4, glow="ember", up=True)
        h.tube([(s * 60, -62), (s * 60, -80), (s * 20, -80)], 6, "gunmetal", 12, 12)
        h.add(rect(s * 86 - 17, 16, s * 86 + 17, 44, 4), "chitin", 5, 4, z=19)
        h.stripes(rect(s * 86 - 13, 20, s * 86 + 13, 26), w=6)
        h.lamp(s * 86, 36, "ember", 2)
    # belt
    for k, (x, y, a) in list(enumerate(belt((k + run) / LINKS) for k in range(LINKS))) + list(enumerate(loose, LINKS)):
        if k in gone:
            continue
        with h.at(x, y, a):
            z = 9
            h.add(rect(-26, -13, 26, 2, 2), "gunmetal", 6, 3, z=z)
            for q in (-22, 22):  # hinges
                h.add(rect(q - 3, -14, q + 3, 5), "steel", 5, 3, "dome", z=z + 3)
            h.add([(-19.5, -17), (19.5, -17), (19.5, 10), (12, 25), (-12, 25), (-19.5, 10)], "chitin", 10, 8, z=z + 3)
            h.add(rect(-14, -11, 14, -5, 1), "gunmetal", 3, 2, z=z + 12)
            h.bolts([(-13, 1), (13, 1), (-9, 17), (9, 17)])
            if k in hot:  # new: still red-hot, with a glowing seam
                h.paint([(-19.5, -17), (19.5, -17), (19.5, 10), (12, 25), (-12, 25), (-19.5, 10)], "crimson", 1)
                h.add([(-15, -13), (15, -13), (15, 8), (9, 20), (-9, 20), (-15, 8), (-15, -13)], "ember", .3, 1, "flat", solid=False, width=1.8)
                h.add(rect(-7, 0, 7, 3), "ember", .3, 1, "flat", solid=False)
            elif k % 3 == 0:
                h.turret(0, 5, 0, 8, "gunmetal", 2, 32)
            elif k % 3 == 1:
                h.add([(-9, 4), (9, 4), (0, 34)], "steel", 9, 6, "ridge", z=z + 8)
            else:
                h.stripes([(-17, 6), (17, 6), (17, 10), (11, 21), (-11, 21), (-17, 10)], w=6)
                h.lamp(0, -1, "ember", 1.6)
    # main turret, over everything
    px, py = h.pt(0, 0)
    a = -math.degrees(math.atan2(aim[0] - px, aim[1] - py))
    h.add(disc(0, 0, 58), "gunmetal", 5, 4, z=19)
    h.bolts([pol(0, 0, 53, k * 22.5) for k in range(16)])
    h.add(disc(0, 0, 48), "obsidian", 0, 1, "flat", z=20, tone=-1)
    with h.at(0, 0, a):
        for s in (-1, 1):
            h.add(rect(s * 15 - 7, 20, s * 15 + 7, 112), "gunmetal", 8, 7, "dome", z=24)
            h.add(rect(s * 15 - 9, 24, s * 15 + 9, 62, 2), "gunmetal", 10, 7, "dome", z=25)
            for y in (70, 80):
                h.add(rect(s * 15 - 8, y, s * 15 + 8, y + 4), "steel", 9, 5, "dome", z=25)
            h.add(rect(s * 15 - 10, 100, s * 15 + 10, 118, 2), "steel", 10, 6, z=25)
            h.add(rect(s * 15 - 4, 114, s * 15 + 4, 118), "obsidian", 0, 1, "flat", z=24, tone=-2)
            h.muzzles.append(h.pt(s * 15, 122))
        h.add([(-24, -48), (24, -48), (42, -28), (44, 10), (32, 38), (-32, 38), (-44, 10), (-42, -28)], "chitin", 13, 11, z=24)
        h.add([(-17, -32), (17, -32), (26, -20), (26, 2), (18, 16), (-18, 16), (-26, 2), (-26, -20)], "chitin", 3, 3, z=36)
        h.stripes([(-30, 24), (30, 24), (27, 32), (-27, 32)], w=7)
        h.vent(0, -40, 26, 9)
        h.dome(0, -9, 10, "redglass", "gunmetal", 6, 4)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def juggernaut_fight():
    sc = Scene("alien_wastes")
    me = 398, 458
    h = juggernaut(.4, gone=(2, 3, 4), hot=(17, 18, 20), aim=me, holes=((-78, 40, 12, 3), (-54, 58, 8, 5), (-96, 22, 7, 9)))
    sc.ship(h, 1)
    for k in range(0, LINKS, 3):  # the plates fire the way they face
        x, y, a = belt((k + .4) / LINKS)
        if k != 3 and (a < 100 or a > 262):
            for n in range(4):
                sc.ball(*(lambda p: (480 + p[0], 148 + p[1]))(pol(x, y, 60 + n * 42 + k * 2, a + 90)))
    for m in h.muzzles[-2:]:  # two shells from the big gun
        sc.blast(m[0], m[1], 15, int(m[0]))
        for n in (1, 2):
            t = n * .42
            sc.orb(m[0] + (me[0] - m[0]) * t, m[1] + (me[1] - m[1]) * t + 6, 14, "ember")
    for x in (278, 640):  # shells that went by
        sc.blast(x, 470 if x < 400 else 414, 22, x)
        sc.ring(x, 470 if x < 400 else 414, 54, 8, 10)
    for x, y, a in (belt((k + .4) / LINKS) for k in (17, 18, 20)):
        sc.sparks(480 + x, 148 + y - 16, 26, 24, int(x) + 300, a0=200, a1=340)
    sc.gun(402, 408, .02, 8)
    sc.sparks(410, 196, 34, 24, 2)
    sc.smoke(402, 186, 8, 5, .7, n=8)
    sc.me(*me)
    return sc


def juggernaut_states():
    sc = Scene("alien_wastes")
    h = juggernaut(.4, gone=(2, 3, 11, 12, 21), hot=(22,), aim=(470, 330), holes=((206, 26, 26, 3), (178, 40, 18, 6), (222, -8, 14, 9), (214, 66, 12, 4), (60, 48, 11, 5)))
    sc.ship(h, 1)
    sc.blast(686, 176, 28, 5)
    sc.smoke(690, 158, 11, 4, .85, n=7)
    sc.sparks(686, 176, 70, 70, 8)
    for m in h.muzzles[-2:]:
        sc.blast(m[0], m[1], 14, int(m[0]))
        sc.orb(m[0] - 2, m[1] + 46, 13, "ember")
    yield "A WHEEL SHOT OUT: THE BELT STOPS AND ITS GAPS STAY PUT", sc
    sc = Scene("alien_wastes")
    path = curve([(-206, 104), (-150, 128), (-70, 142), (8, 122), (78, 116), (150, 142), (214, 140)], 40)
    far, out = 0, []
    for p0, q0 in zip(path, path[1:]):
        far += math.dist(p0, q0)
        if far > len(out) * 45:
            out.append((q0[0], q0[1], math.degrees(math.atan2(q0[1] - p0[1], q0[0] - p0[0]))))
    h = juggernaut(.1, gone=tuple(range(0, 9)) + (15, 28, 29), aim=(560, 330), holes=((-60, 40, 13, 3), (88, -30, 14, 6), (100, 40, 11, 4)), loose=out[1:])
    sc.ship(h, 1)
    for r, a0 in ((444, -1), (452, 1), (460, 3)):  # its tip, on the way down
        sc.arc(262, 240, r, a0 - 12, a0, (226, 230, 200), .6, 1.2)
    for x, y in ((420, 190), (570, 120)):
        sc.smoke(x, y, 9, x, .8, n=8)
        sc.sparks(x, y, 30, 22, y)
    yield "THE BELT TORN: ITS LOOSE END WHIPS ACROSS THE SCREEN", sc


# --- 8 Drydock -------------------------------------------------------------------------------------
BEAM = ((-86, 74), (-58, 86), (-20, 90), (20, 88), (60, 78), (100, 60), (140, 36), (172, 12), (188, 0))  # y, half width


def half(y):
    """Half the battleship's width at y."""
    for (y0, w0), (y1, w1) in zip(BEAM, BEAM[1:]):
        if y0 <= y <= y1:
            return w0 + (w1 - w0) * (y - y0) / (y1 - y0)
    return 0


def battleship(h, x, y, done=.6, aim=(480, 470), holes=(), lit_=False):
    """The ship being built, bow down. done: how much of its armour is on; under it are ribs in red primer."""
    with h.at(x, y):
        if lit_:
            for q in (-48, -17, 17, 48):
                h.nozzle(q, -82, 28, 16)
        hull = lambda d: [(-half(q) + d, q) for q in range(-86 + d, 188 - 2 * d, 6)] + [(half(q) - d, q) for q in range(186 - 2 * d, -86 + d, -6)]
        h.add(hull(0), "crimson", 6, 4, z=2)
        h.add(hull(7), "obsidian", 0, 1, "flat", z=1, tone=-1.4)
        # what is inside: a reactor, shafts, pipes
        h.add(rect(-15, -64, 15, 30, 6), "gunmetal", 9, 10, "dome", z=2)
        for q in (-50, -28, -6, 16):
            h.add(rect(-13, q, 13, q + 8), "ember", 0, 1, "flat", z=11)
            h.add(rect(-17, q - 5, 17, q - 1), "steel", 12, 2, z=2)
        for s in (-1, 1):
            h.tube([(s * 36, -74), (s * 36, 60), (s * 20, 120)], 6, "gunmetal", 2, 16)
            h.tube([(s * 60, -70), (s * 58, 60)], 5, "gold", 2, 20)
        for q in range(-72, 170, 16):  # ribs
            w = half(q) - 3
            h.add(rect(-w, q - 2, -16, q + 2), "crimson", 5, 2, z=5)
            h.add(rect(16, q - 2, w, q + 2), "crimson", 5, 2, z=5)
        for s in (-1, 1):
            h.add([(s * (half(q) * .52), q) for q in range(-84, 172, 8)], "crimson", 4, 2, z=6, width=4)
        # armour goes on from the bow to the stern
        rng = random.Random(5)
        for s in (-1, 1):
            for k, (i, j) in enumerate(((0, .52), (.52, 1))):
                for row, q in enumerate(range(-88 if k else -72, 176, 32)):
                    a, b, c = half(max(q, -72)), half(q + 32), half(q + 16)
                    if (q + 72) / 240 < 1 - done + rng.uniform(-.12, .12) - (.06 if k else 0) or q + 32 > 184:
                        continue
                    q = max(q, -72)
                    h.add([(s * a * i, q), (s * a * j, q), (s * c * j, q + 16), (s * b * j, q + 32), (s * b * i, q + 32), (s * c * i, q + 16)], "steel", 6, 4, z=9, tone=-1 if (row + k) % 3 == 0 else 0)
                    if c * (j - i) > 16:
                        h.bolts([(s * (a * i + 5), q + 5), (s * (a * j - 6), q + 5), (s * (b * i + 5), q + 27), (s * (b * j - 6), q + 27)])
                        h.groove([(s * (c * i + 6), q + 16), (s * (c * j - 7), q + 16)], .8)
        if done > .25:
            h.add([(-30, 118), (30, 118), (13, 160), (0, 184), (-13, 160)], "crimson", 6, 6, z=13)  # ram bow
            h.add(rect(-7, 96, 7, 176), "obsidian", 0, 1, "flat", z=14, tone=-1.5)
            h.add(rect(-4, 100, 4, 172), "ember", 0, 1, "flat", z=14)
            for q in range(104, 172, 10):
                h.add(rect(-9, q, 9, q + 4), "gunmetal", 5, 2, z=14)
        if done > .45:
            for s in (-1, 1):
                h.add([(s * 62, 36), (s * 74, 36), (s * 64, 76), (s * 50, 96), (s * 44, 92)], "crimson", 4, 4, z=14)
        px, py = h.pt(0, 0)
        turn = lambda u, v: -math.degrees(math.atan2(aim[0] - px - u, aim[1] - py - v))
        if done > .35:
            h.turret(0, 68, turn(0, 68), 19, "steel", 3, 50)
        if done > .5:
            for s in (-1, 1):
                h.turret(s * 48, 36, turn(s * 48, 36), 10, "steel")
        if done > .7:
            h.add([(-26, -26), (26, -26), (34, -10), (34, 22), (20, 36), (-20, 36), (-34, 22), (-34, -10)], "steel", 10, 7, z=14)
            h.add([(-20, 6), (20, 6), (15, 20), (-15, 20)], "redglass", 3, 3, z=24)
            h.add([(-15, 13), (15, 13)], "red", .3, 1, "flat", solid=False, width=2)
            h.vent(0, -14, 26, 10)
        if done > .85:
            for s in (-1, 1):
                h.turret(s * 52, -34, turn(s * 52, -34), 13, "steel", 2)
            h.turret(0, -56, turn(0, -56), 15, "steel", 3)
        for u, v, r, seed in holes:
            h.hole(u, v, r, seed)


def crane(h, y, at, plate=None):
    """A bridge crane across the dock; at: where its trolley stands; plate: size of the armour plate it carries."""
    if plate:
        w, q = plate
        for s in (-1, 1):
            h.tube([(at + s * w * .3, y), (at + s * w * .3, y + 24)], 1.6, "steel", 30)
        h.add(rect(at - w / 2, y + 22, at + w / 2, y + 22 + q, 3), "steel", 6, 5, z=26)
        h.plates(rect(at - w / 2 + 6, y + 28, at + w / 2 - 6, y + 16 + q), (22, 20), 3, None, 1.2, .5)
    for s in (-1, 1):
        h.add([(-232, y + s * 9), (232, y + s * 9)], "gold", 5, 2.5, "dome", z=30, width=5)
    for k in range(24):
        x = -228 + k * 19
        h.add([(x, y - 9 if k % 2 else y + 9), (x + 19, y + 9 if k % 2 else y - 9)], "gold", 3, 1, z=30, width=2, tone=-1)
    for s in (-1, 1):
        h.add(rect(s * 242 - 14, y - 17, s * 242 + 14, y + 17, 4), "gold", 9, 5, z=24)
        h.stripes(rect(s * 242 - 9, y - 5, s * 242 + 9, y + 5), w=5)
    h.add(rect(at - 17, y - 15, at + 17, y + 15, 4), "gunmetal", 9, 5, z=32)
    h.add(rect(at - 10, y - 9, at + 10, y + 5, 3), "gold", 4, 3, z=40)
    h.lamp(at, y + 9, "red", 1.6)


def welder(h, base, elbow, tip):
    """A robot arm on the dock wall, its torch lit."""
    h.add(disc(*base, 13), "gunmetal", 7, 5, z=20)
    h.add(bar(base, elbow, 13, 9), "gold", 8, 5, "dome", z=24)
    h.add(bar(elbow, tip, 9, 5), "gold", 7, 4, "dome", z=26)
    for q, r in ((base, 7), (elbow, 8)):
        h.add(disc(*q, r), "steel", 5, 4, z=32)
        h.add(disc(*q, r * .4), "obsidian", 0, 1, "flat", solid=False)
    h.add(disc(*tip, 4), "gunmetal", 4, 3, z=30)
    h.add(disc(*tip, 2.4), "ember", 0, 1, "flat", z=34)


def drydock(done=.62, ship=(0, 4), cranes=((-40, 72, (54, 40)), (114, -130, None)), aim=(480, 470), arms=(1, 1), holes=(), ship_holes=()):
    """A flying shipyard: two arms and a bridge round a battleship that is not finished yet."""
    h = Hull(480, 164)
    for x in (-290, -258, -150, -118, -86, -54):
        h.nozzle(x, -146, 28, 9)
    h.add([(-336, -124), (-312, -150), (0, -150), (0, -86), (-206, -86), (-222, -70), (-222, 118), (-236, 146), (-262, 164), (-300, 164), (-336, 128)], "obsidian", 9, 6, z=0)
    # the arm: four blocks of armour, a crane rail along its inside
    for i, (y0, y1) in enumerate(((-120, -62), (-54, 4), (12, 70), (78, 132))):
        h.add(rect(-331, y0, -258, y1, 8), "gunmetal", 11, 9, z=7)
        h.plates(rect(-320, y0 + 10, -269, y1 - 10), (26, 20), 60 + i, None, 1.6, .3)
    h.add([(-322, 136), (-262, 136), (-250, 146), (-264, 158), (-298, 158), (-322, 140)], "gold", 7, 6, z=8)
    h.stripes([(-314, 140), (-262, 140), (-256, 146), (-267, 153), (-297, 153)], w=8)
    for y in (-58, 8, 74):
        h.tube([(-332, y), (-258, y)], 4, "gold", 6, 18)
    h.add(rect(-254, -112, -230, 130), "gunmetal", 3, 2, z=8, tone=-1)
    for y in range(-108, 128, 10):
        h.add(rect(-250, y, -234, y + 4), "obsidian", 0, 1, "flat", solid=False)
    h.add([(-242, -112), (-242, 130)], "steel", 4, 2, "dome", z=11, width=4, tone=1)
    for y in (-52, -8, 36, 80):
        h.lamp(-225, y, "ember", 1.6)
    # the bridge: control tower, plate stores, gas tanks
    h.add([(-226, -142), (0, -142), (0, -92), (-206, -92), (-226, -112)], "gunmetal", 7, 6, z=8)
    h.plates([(-216, -136), (-64, -136), (-64, -98), (-200, -98), (-216, -114)], (34, 20), 71, None, 1.6, .3)
    for x in (-196, -158, -120):  # gas for the torches
        h.add(rect(x, -132, x + 30, -102, 9), "gunmetal", 3, 2, z=16)
        h.add(rect(x + 3, -129, x + 27, -105, 9), "gold", 9, 10, "dome", z=16)
        h.add(rect(x + 12, -130, x + 18, -104), "ember", 0, 1, "flat", z=26)
    h.add([(-58, -150), (0, -150), (0, -76), (-38, -76), (-58, -94)], "gunmetal", 11, 8, z=10)
    h.add([(-46, -140), (0, -140), (0, -86), (-33, -86), (-46, -98)], "crimson", 5, 5, z=20)
    for x in (-32, -20, -8):
        h.add(rect(x, -110, x + 8, -102), "ember", 0, 1, "flat", z=25)
    h.vent(-22, -126, 26, 10)
    h.mirror()
    if ship:
        battleship(h, *ship, done, aim, ship_holes)
    for i, s in enumerate((-1, 1)):
        if arms[i]:
            welder(h, (s * 228, 26), (s * 156, 6), (s * 90, 30) if s < 0 else (s * 92, -8))
            welder(h, (s * 228, -46), (s * 160, -72), (s * 84, -40) if s < 0 else (s * 70, -62))
    for y, at, plate in cranes:
        crane(h, y, at, plate)
    for x, y, r in ((-294, -92, 14), (294, -92, 14), (-294, 104, 14), (294, 104, 14), (-294, 40, 9), (294, 40, 9)):
        px, py = h.pt(x, y)
        h.turret(x, y, -math.degrees(math.atan2(aim[0] - px, aim[1] - py)), r, "gold")
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def drydock_fight():
    sc = Scene("alien_city")
    me = 712, 452
    sc.lane(464, 496, 352)
    h = drydock(.62, aim=me, holes=((-286, 52, 17, 3), (-300, 28, 9, 6), (150, -118, 12, 4)), ship_holes=((-46, 40, 9, 5), (30, -60, 8, 8)))
    sc.ship(h, 1)
    for x, y in ((480 - 90, 194), (480 + 92, 156), (480 - 84, 124), (480 + 70, 102)):
        sc.sparks(x, y, 34, 26, int(x), a0=30, a1=150)
        sc.glow(np.hypot(X - x, Y - y) < 4, RGB[NM["ember"], 3], 8, 1.4)
    for s in (-1, 1):  # cutting beams from the ends of its arms
        x = 480 + s * 281
        sc.beam((x, 326), (x - s * 66 if s < 0 else x + 40, 560), 5, "ember", 9)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            for d in (-60, 40):
                sc.volley(m, (me[0] + d, me[1] + 30), 5, 6 + (i * 13) % 40, 52)
    sc.smoke(196, 200, 10, 5, .8, n=8)
    sc.gun(700, 402, -.28, 6)
    sc.sparks(616, 172, 24, 18, 9)
    sc.me(*me)
    return sc


def drydock_states():
    sc = Scene("alien_city")
    h = drydock(.1, cranes=((-52, -40, (54, 40)), (40, 60, (46, 34))), aim=(600, 340))
    sc.ship(h, 1)
    for x, y in ((390, 194), (572, 156), (396, 124), (550, 102)):
        sc.sparks(x, y, 34, 26, int(x), a0=30, a1=150)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, (600, 350), 3, 10 + i * 4, 40)
    yield "FIRST MINUTE: BARE RIBS. EVERY PLATE MAKES IT WORSE", sc
    sc = Scene("alien_city")
    h = Hull(480, 164)
    battleship(h, 0, -34, 1, (600, 340), ((-52, 20, 12, 4), (40, 92, 11, 6), (62, -44, 13, 2)), True)
    sc.beam((480, 306), (480, 540), 12, "ember", 14)
    sc.ship(h, 1)
    left = drydock(.6, None, ((-40, 72, None),), arms=(0, 0), holes=((-230, 40, 26, 3), (-300, -20, 24, 5), (-262, 90, 20, 7), (-240, -60, 18, 2)))
    for q, dx, dy in ((rect(150, 0, 262, 300), -8, 14), (rect(706, 0, 812, 300), 10, 6)):
        w = left.piece(q, dx, dy)
        c, m, _ = w.lit()
        sc.c[m] = c[m] * .55
    for x, y in ((190, 150), (236, 226), (770, 116), (742, 206)):
        sc.blast(x, y, 18, x)
        sc.smoke(x, y - 8, 10, y, .8, n=7)
    for i, m in enumerate(h.muzzles):
        if i % 3 == 0:
            for d in (-120, -20, 80):
                sc.volley(m, (600 + d, 360), 3, 12 + i * 3, 42)
    yield "DOCK DOWN OR WORK DONE: THE BATTLESHIP SETS SAIL", sc


# --- the pictures ----------------------------------------------------------------------------------
class Boss(typing.NamedTuple):
    stage: str
    kind: str
    metals: str  # its own first, its glow last
    rest: typing.Callable  # the ship as it arrives
    attacks: tuple
    defence: tuple
    weak: tuple
    above: tuple  # what is what: x, y on the screen, a name; written above the ship or below it
    below: tuple


BOSSES = {
    "arbalest": Boss(
        "ocean", "A crossbow as big as a cruiser", "ivory crimson gold ember", arbalest,
        ("a bolt of 230 px down a lane", "it sticks, then bursts into shots", "4 twin turrets in crossfire"),
        ("steel guards cover both arms", "armour round the bolt and turrets", "the shot's wave eats your rounds"),
        ("its string, only while drawn", "bolts in the racks blow up"),
        ((183, 82, "cam wheel"), (300, 66, "string, drawn back"), (401, 80, "spare bolts"), (458, 14, "engines"), (565, 116, "armour rails"), (712, 148, "ram bends the arm")),
        ((206, 172, "steel guard"), (344, 204, "light turret"), (417, 216, "twin turret"), (480, 262, "the bolt"), (560, 200, "armoured head"), (686, 187, "shoulder joint"))),
    "guillotine": Boss(
        "earth", "A gate with a falling blade", "gunmetal violet gold magenta", lambda: guillotine(60),
        ("a blade of 370 px drops on you", "6 twin turrets fire across it", "2 foot guns close the way round"),
        ("the blade hangs over the reactor", "towers with three shells of armour"),
        ("shoot your own gap in the blade", "the reactor, with the blade down", "a winch: the blade hangs crooked"),
        ((222, 74, "twin turret"), (371, 52, "winch"), (480, 52, "reactor"), (597, 128, "cable"), (690, 120, "rail of light"), (776, 150, "side armour")),
        ((243, 298, "foot gun"), (333, 250, "thin panel"), (470, 282, "cutting edge"), (586, 176, "lock"), (726, 238, "small turret"))),
    "nightfall": Boss(
        "clouds", "A black wing full of silos", "obsidian crimson red", lambda: nightfall(range(8), (0, 1, 2)),
        ("16 missiles, wave after wave", "bombs on marked circles", "6 turrets behind trapdoors"),
        ("shut, it turns every shot away", "it opens only what it fires"),
        ("a silo while it is open", "its missile tears up the wing", "a broken silo can't shut again"),
        ((195, 95, "turret, out"), (290, 113, "silo, open"), (413, 78, "engine"), (480, 120, "bomb bay"), (636, 76, "turret, shut"), (740, 60, "fin")),
        ((300, 190, "warning light"), (480, 230, "visor"), (560, 205, "silo, shut"), (732, 122, "mirror-black armour"))),
    "dynamo": Boss(
        "edge_of_space", "A power plant that flies", "gunmetal ivory gold plasma", dynamo,
        ("lightning from 4 electrodes", "balls of it stay and link up", "a magnet drags you in", "4 twin turrets"),
        ("its magnet bends your rounds", "turning, it rebuilds its shield"),
        ("break an insulator: short circuit", "stop the rotor: no shield"),
        ((254, 46, "engines"), (344, 92, "twin turret"), (455, 54, "copper coil"), (480, 146, "rotor"), (545, 120, "field magnet"), (711, 131, "cooling fan"), (794, 100, "fins")),
        ((197, 262, "electrode"), (281, 235, "insulator"), (432, 256, "armour shoe"), (545, 200, "stator"), (690, 184, "generator"))),
    "phalanx": Boss(
        "space", "31 shields and one mind", "steel teal gold acid", phalanx,
        ("a ring round you, firing inwards", "a spear of ten shields rams you", "6 twin turrets"),
        ("shields move to where you aim", "coils give the rest a forcefield"),
        ("a shield shot away stays a gap", "bomb shields wreck the next ones", "a mast: a sixth of them go blind"),
        ((273, 108, "coil shield"), (332, 108, "bomb shield"), (406, 66, "mast"), (480, 108, "command ship"), (657, 160, "coil shield")),
        ((214, 210, "gun shield"), (303, 262, "gun shield"), (362, 262, "wall shield"), (598, 262, "wall shield"), (627, 212, "bomb shield"))),
    "vault": Boss(
        "alien_descent", "A strongroom that flies", "gunmetal steel gold plasma", vault,
        ("a beam as wide as your ship", "8 locking bolts strike out", "4 triple turrets"),
        ("door shut: nothing gets through", "door open: it covers half the guns"),
        ("inside, while the beam fires", "the rail: the door comes off"),
        ((230, 20, "engines"), (243, 62, "triple turret"), (330, 134, "pistons"), (480, 148, "wheel"), (548, 121, "clamp"), (602, 99, "locking bolt")),
        ((262, 262, "toothed rail"), (400, 200, "door, 243 px"), (480, 205, "dial"), (640, 160, "pistons"), (706, 216, "triple turret"))),
    "juggernaut": Boss(
        "alien_wastes", "A fortress inside its own track", "chitin gunmetal gold ember", juggernaut,
        ("10 gun plates fire as they pass", "twin heavy cannon", "it comes down and grinds"),
        ("30 armour plates run round it", "it welds on new ones at the rear"),
        ("a gap you shot comes round again", "a new plate, while it is red-hot", "a wheel: the belt stops"),
        ((291, 40, "gun plate"), (337, 40, "spike plate"), (383, 36, "plain plate"), (520, 67, "welding rig"), (567, 116, "furnace"), (667, 146, "drive wheel")),
        ((214, 218, "spike plate"), (320, 200, "drive wheel"), (480, 250, "twin heavy cannon"), (574, 184, "hull"), (667, 264, "gun plate"))),
    "drydock": Boss(
        "alien_city", "A shipyard building a battleship", "gunmetal gold crimson ember", drydock,
        ("6 dock turrets, 2 cutting beams", "the battleship's guns, one by one", "its bow cannon, down a lane"),
        ("cranes hold plates in your way", "welders mend what you break"),
        ("arms and cranes: the work slows", "it sails as finished as it is"),
        ((185, 72, "dock turret"), (299, 46, "gas tanks"), (410, 150, "bare ribs"), (480, 58, "control tower"), (552, 120, "crane"), (640, 91, "welding arm"), (721, 205, "crane rail")),
        ((193, 312, "cutting beam"), (350, 276, "trolley"), (418, 183, "armour, done"), (480, 320, "bow cannon"), (552, 168, "next plate"), (775, 270, "dock turret"))),
}
SHADOW = {"ocean": .6, "earth": 1, "clouds": .45, "alien_wastes": 1, "alien_city": 1}
BACK, GAP, WIDE = (10, 11, 18), 6, 1400
PANEL = (WIDE - GAP * 3) // 2  # a picture half as wide as the sheet


def few(im):
    """Fewer shades: a smaller file."""
    return im.point(lambda v: min(255, (v + 4) // 8 * 8))


def picture(sc):
    return Image.fromarray(sc.render().astype(np.uint8))


def panel(im, h):
    return im.crop((480 - PANEL // 2, 0, 480 - PANEL // 2 + PANEL, h))


def names(im, marks, x0, y0, row, up, colour):
    """Writes what is what in a row above (up) or below the ship drawn at 2x in the sheet, a line to each thing."""
    d = ImageDraw.Draw(im)
    at = [[(x - x0[0]) * 2 + GAP, (y - x0[1]) * 2 + y0, t, len(t) * 12] for x, y, t in sorted(marks)]
    mid = [q[0] for q in at]
    for _ in range(400):  # push the names apart
        for i in range(len(at) - 1):
            over = (at[i][3] + at[i + 1][3]) / 2 + 22 - (mid[i + 1] - mid[i])
            if over > 0:
                mid[i] -= over / 2
                mid[i + 1] += over / 2
        mid = [min(max(m, q[3] / 2 + 12), WIDE - q[3] / 2 - 12) for m, q in zip(mid, at)]
    for (x, y, t, w), m in zip(at, mid):
        end = row + (20 if up else -6)
        knee = y - abs(x - m) if up else y + abs(x - m)
        knee = max(knee, end) if up else min(knee, end)
        line = [(m, end), (m, knee), (x, y)]
        d.line(line, fill=BACK, width=6, joint="curve")
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=BACK)
        d.line(line, fill=colour, width=2, joint="curve")
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 255, 255), outline=colour)
        text(d, m - w / 2, row, t, WHITE, 2)


def sizes(im, x, y, w, hull, colour):
    """You, a normal enemy, the Crescent and this boss, all at a quarter of their size."""
    d, row = ImageDraw.Draw(im), []
    for n, f in (("you", "player"), ("hammer", "enemies/hammer"), ("crescent", "enemies/crescent")):
        row.append((n, Image.open(os.path.join(REPO, f, "sprite.png")).convert("RGBA").getchannel("A"), SLATE[:3]))
    ys, xs = np.nonzero(hull.s)
    row.append(("this one", Image.fromarray(hull.s[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8) * 255), colour))
    row = [(n, m.resize((max(1, m.width // 4), max(1, m.height // 4)), Image.BOX), c) for n, m, c in row]
    gap = (w - sum(m.width for _, m, _ in row)) / 3
    for n, m, c in row:
        im.paste(Image.new("RGB", m.size, c), (round(x), y - m.height // 2), m.point(lambda v: 255 if v > 100 else 0))
        text(d, x + m.width / 2 - len(n) * 3, y + 52, n, MIST, 1)
        x += m.width + gap


def sheet(job):
    """One boss: its fight, what it does, the ship at twice its size, and two more moments."""
    name, folder = job
    b, i = BOSSES[name], list(BOSSES).index(name) + 1
    metals = b.metals.split()
    accent = tuple(int(v) for v in RGB[NM[metals[-1]], 3])
    hull = b.rest()
    ys = np.nonzero(hull.s)[0]
    top, deep = max(0, ys.min() - 6), ys.max() + 7
    row0 = GAP * 2 + VH + 8
    y0 = row0 + 34
    row1 = y0 + (deep - top) * 2 + 10
    y1 = row1 + 28
    im = Image.new("RGB", (WIDE, y1 + 340 + 30), BACK)
    d = ImageDraw.Draw(im)
    # the ship, on graph paper
    d.rectangle((GAP, row0 - 8, WIDE - GAP - 1, y1 - 7), fill=(13, 17, 28))
    for x in range(GAP + 44, WIDE - GAP, 50):
        d.line((x, row0 - 8, x, y1 - 7), fill=(20, 26, 41))
    for y in range(row0 + 34, y1 - 7, 50):
        d.line((GAP, y, WIDE - GAP - 1, y), fill=(20, 26, 41))
    left = 480 - (WIDE - GAP * 2) // 4
    c, on, shine = hull.lit()
    glow = blur(c * shine[..., None], 5) * .55
    box = np.s_[top:deep, left:left + (WIDE - GAP * 2) // 2]
    twice = lambda q: q[box].repeat(2, 0).repeat(2, 1)
    paper = np.asarray(im.crop((GAP, y0, WIDE - GAP, y0 + (deep - top) * 2)), F)
    im.paste(Image.fromarray(np.clip(np.where(twice(on)[..., None], twice(c), paper) + twice(glow), 0, 255).astype(np.uint8)), (GAP, y0))
    names(im, b.above, (left, top), y0, row0, True, accent)
    names(im, b.below, (left, top), y0, row1, False, accent)
    # the fight, and beside it what it does
    im.paste(picture(globals()[name + "_fight"]()), (GAP, GAP))
    x, w, y = VW + GAP * 2 + 8, WIDE - VW - GAP * 3 - 16, GAP + 6
    big(d, x, y, "%d %s" % (i, name), accent, 4)
    text(d, x, y + 48, b.stage.replace("_", " ") + (" - the last one" if i == len(BOSSES) else ""), CYAN, 2)
    text(d, x, y + 70, b.kind, WHITE, 2)
    swatch = [RGB[NM[m], k] for m in metals[:-1] for k in (2, 4, 6)] + [RGB[NM[metals[-1]], k] for k in (1, 2, 3)]
    for k, q in enumerate(swatch):
        u = x + k * w / len(swatch)
        d.rectangle((u, y + 96, u + w / len(swatch) - 3, y + 120), fill=tuple(int(v) for v in q))
    y += 138
    for head, lines in (("attacks", b.attacks), ("defence", b.defence), ("weak spots", b.weak)):
        text(d, x, y, head, accent, 2)
        d.line((x + len(head) * 12 + 8, y + 7, x + w, y + 7), fill=SLATE[:3])
        for k, t in enumerate(lines):
            text(d, x, y + 22 + k * 19, t, MIST, 2)
        y += 22 + len(lines) * 19 + 12
    sizes(im, x, GAP + VH - 66, w, hull, accent)
    # two more moments
    for k, (t, sc) in enumerate(globals()[name + "_states"]()):
        u = GAP + k * (PANEL + GAP)
        im.paste(panel(picture(sc), 340), (u, y1))
        text(d, u + 2, y1 + 348, t, WHITE, 2)
    few(im).save(os.path.join(folder, "boss_max_%s.png" % name), optimize=True)
    # for the picture of all eight: the ship on its way in, and you
    sc = Scene(b.stage)
    sc.ship(hull, SHADOW.get(b.stage, 0))
    return name, panel(picture(sc), 356).tobytes()


def overview(done, folder):
    """All eight ships at the game's size."""
    h, cap = 356, 42
    im = Image.new("RGB", (WIDE, GAP + (h + cap + GAP) * 4), BACK)
    d = ImageDraw.Draw(im)
    for i, (name, raw) in enumerate(done):
        b = BOSSES[name]
        x, y = GAP + i % 2 * (PANEL + GAP), GAP + i // 2 * (h + cap + GAP)
        im.paste(Image.frombytes("RGB", (PANEL, h), raw), (x, y))
        n = big(d, x + 2, y + h + 9, "%d %s" % (i + 1, name), tuple(int(v) for v in RGB[NM[b.metals.split()[-1]], 3]), 3)
        text(d, x + n + 14, y + h + 6, b.kind, WHITE, 2)
        text(d, x + n + 14, y + h + 24, b.stage.replace("_", " "), CYAN, 2)
    few(im).save(os.path.join(folder, "boss_concepts_max.png"), optimize=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    folder = args.pop() if args and args[-1] not in BOSSES else SKETCHES
    if args and folder == SKETCHES:
        sys.exit("some of them only: name a folder as well, the overview has all eight")
    os.makedirs(folder, exist_ok=True)
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        done = pool.map(sheet, [(n, folder) for n in BOSSES if not args or n in args], 1)
    if not args:
        overview(done, folder)
    print("%d sheets written" % len(done))
