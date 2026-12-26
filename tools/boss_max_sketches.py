"""The drawings the eight bosses of the stages are built from: tools/gen_warships.py takes them from here (docs/enemy-design.md section 11).
Warships in the hard-surface style of the fleet. Run by itself it draws the concept sheets they began as:
run: python tools/boss_max_sketches.py -> docs/todo/sketches/boss_concepts_max.png and boss_max_<name>.png
     python tools/boss_max_sketches.py zenith phalanx out/ -> only those, into a folder of your own
Needs NumPy as well as Pillow. Hull lights a height map the way tools/hs.py does, with the same metals, but fast enough
for ships of 600 px. Everything is drawn at the game's true size (960x540), front = bottom; the grounds are screenshots of
the real stages without ships (docs/todo/sketches/ground_<stage>.png)."""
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


def mix(p, q, k):
    """The point a share k of the way from p to q."""
    return tuple(a + (b - a) * k for a, b in zip(p, q))


def along(p, q, n):
    """n points spread evenly from p to q."""
    return [(p[0] + (q[0] - p[0]) * k / (n - 1), p[1] + (q[1] - p[1]) * k / (n - 1)) for k in range(n)]


def dot(p, q):
    return sum(a * b for a, b in zip(p, q))


def shrink(pts, n):
    """A convex outline moved inwards by n px."""
    s = 1 if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else -1
    sides, out = [], []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        u, v, d = q[0] - p[0], q[1] - p[1], math.dist(p, q) * s
        sides.append((p[0] - v / d * n, p[1] + u / d * n, u, v))
    for (x0, y0, u0, v0), (x1, y1, u1, v1) in zip(sides[-1:] + sides[:-1], sides):  # where two neighbours meet
        t = ((x1 - x0) * v1 - (y1 - y0) * u1) / (u0 * v1 - v0 * u1)
        out.append((x0 + u0 * t, y0 + v0 * t))
    return out


def bearing(p, q):
    """The turn that points a gun at p, which faces down the screen, at q."""
    return -math.degrees(math.atan2(q[0] - p[0], q[1] - p[1]))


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
        self.under, self.over = [], []  # light that is no part of its pixels: drawn in a scene before and after it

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

    def add(self, pts, metal=None, h=2.0, bevel=2.0, form="bevel", z=None, solid=True, tone=None, width=0):
        """Raises (h > 0) or sinks (h < 0) an area. z: a height of its own instead of on whatever is there; "top": flat on
        the highest point below it. solid: adds pixels; else only on what is there. form: bevel, dome or flat."""
        box, m = self.mask(pts, width)
        if not solid:
            m = m & self.s[box]
        if not m.any():
            return 0
        if form == "flat":
            p = 1.0
        else:
            d = inset(m, min(math.ceil(bevel) + 2, max(m.shape)))
            d = (soften(d, m) if bevel >= 4 else d)[m]
            u = np.minimum(d / bevel, 1)
            p = u if form == "bevel" else np.sqrt(1 - (1 - u) ** 2)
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

    def normal(self, gx, gy):
        """The way a face tilted by gx, gy (height per px) looks on the screen."""
        p, q, r, s, _, _ = self.go
        k = p * s - q * r
        x, y = (q * gy - s * gx) / k, (r * gx - p * gy) / k
        n = math.sqrt(x * x + y * y + 1)
        return x / n, y / n, 1 / n

    def facet(self, pts, metal, z, gx, gy, tone=0, shade=None, fade=(0, 0)):
        """A flat face tilted by gx, gy, z high at its first point. shade: the step of the metal's ramp it should have (0-7)
        whatever the light says, changing by fade per px."""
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
            n = self.normal(gx, gy)
            lit = .28 + .72 * max(0, dot(n, hs.L)) + .55 * max(0, dot(n, hs.HV)) ** 28
            self.t[box][m] = (shade - lit * 6.4 + u * fade[0] + v * fade[1])[m]

    def face(self, pts, metal, tone=0.0, lo=1.7, hi=5.3):
        """A flat face through its first three corners (x, y, height), its shade between lo and hi by how it lies to the light."""
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts[:3]
        a, b, c, d = x1 - x0, y1 - y0, x2 - x0, y2 - y0
        k = a * d - b * c
        if abs(k) < 1e-6:
            return
        gx, gy = ((z1 - z0) * d - (z2 - z0) * b) / k, ((z2 - z0) * a - (z1 - z0) * c) / k
        self.facet([p[:2] for p in pts], metal, z0, gx, gy, shade=lo + (hi - lo) * max(0, dot(self.normal(gx, gy), hs.L)) + tone)

    def loft(self, rows, metals, tones=None, **k):
        """A body: flat faces between its cross-sections, rows[i][j] = (x, y, height)."""
        for row, nxt in zip(rows, rows[1:]):
            for j in range(len(row) - 1):
                self.face([row[j], row[j + 1], nxt[j + 1], nxt[j]], metals if isinstance(metals, str) else metals[j], tones[j] if tones else 0, **k)

    def block(self, o, t, z0, z1, metal, top=None, tone=0, up=0, **k):
        """A body with slanted sides: its outline o at height z0, its flat top t at z1 with as many corners, lighter by up."""
        for (a, b), (c, d) in zip(zip(o, o[1:] + o[:1]), zip(t, t[1:] + t[:1])):
            self.face([(*c, z1), (*a, z0), (*b, z0), (*d, z1)], metal, tone, **k)
        self.face([(*p, z1) for p in t], top or metal, tone + up, **k)

    def panels(self, a, b, c, d, nu, nv, seed=1, jitter=.3, busy=.12, raised=.1):
        """Cuts a four-sided face into nu x nv panels, a little lighter or darker each, with fine seams along its edges.
        busy: how many carry a vent; raised: how many stand up."""
        rng = random.Random(seed)
        a, b, c, d = (p[:2] for p in (a, b, c, d))
        at = lambda u, v: mix(mix(a, b, u), mix(d, c, u), v)
        for i in range(nu):
            v = 0
            while v < nv:
                n = 2 if v + 2 <= nv and rng.random() < .35 else 1
                q = [at(i / nu, v / nv), at((i + 1) / nu, v / nv), at((i + 1) / nu, (v + n) / nv), at(i / nu, (v + n) / nv)]
                self.paint(q, None, rng.choice((-1, -.5, 0, 0, 0, .5, 1)) * jitter)
                if v:
                    self.groove([q[0], q[1]], .8)
                if i:
                    self.groove([q[0], q[3]], .8)
                v += n
                mid = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
                w, l, k = math.dist(q[0], q[1]) / 2, math.dist(q[1], q[2]) / 2, rng.random()
                if k < busy and w > 7 and l > 5:
                    with self.at(*mid, math.degrees(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))):
                        self.vent(0, 0, min(w, 16), min(l, 9))
                elif k < busy + raised:
                    self.add([mix(p, mid, .24) for p in q], None, 1.6, 1.6, solid=False)

    def both(self):
        """For what a ship has twice: the left side, then the right one as its mirror image, lit from the same side."""
        for s in (0, 1):
            with self.at(0, 0, 0, 1, bool(s)):
                yield s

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

    def mirror(self):
        """The left half becomes the right half as well."""
        for q in (self.s, self.h, self.m, self.t):
            q[:, VW // 2:] = q[:, VW // 2 - 1::-1]

    def piece(self, pts, dx=0, dy=0):
        """A ship of its own out of what lies inside a shape (screen px), moved by dx, dy."""
        n = Hull()
        m = np.zeros((VH, VW), bool)
        go, self.go = self.go, (1, 0, 0, 1, 0, 0)
        box, q = self.mask(pts)
        self.go = go
        m[box] = q
        m &= self.s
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

    def vent(self, x, y, w, h, step=3, glow=None):
        """A dark opening behind slats."""
        self.add(rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), glow or "obsidian", -2.2, 1, "flat", solid=False)
        n = int(h // step)
        for k in range(n):
            q = y - (n - 1) * step / 2 + k * step
            self.add(rect(x - w / 2, q - .5, x + w / 2, q + .5), "gunmetal", 2, 1, "flat", solid=False, tone=0)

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

    def aimed(self, x, y, aim, **k):
        """A turret that points at a place on the screen, whichever way the ship lies."""
        p = self.pt(x, y)
        old, self.go = self.go, (1, 0, 0, 1, *p)
        self.turret(0, 0, bearing(p, aim), **k)
        self.go = old

    def nozzle(self, x, y, w=22, l=18, turn=0, glow="ember", metal="gunmetal"):
        """An engine seen from above; its fire leaves up the screen, turned by turn."""
        with self.at(x, y, turn):
            self.add([(-w * .36, 0), (w * .36, 0), (w * .5, -l), (-w * .5, -l)], metal, w * .3, w * .4, "dome", z=0)
            for k in (.3, .6):
                self.add(rect(-w * .5, -l * k - 1, w * .5, -l * k + 1), None, 1, 1, "flat", solid=False)
            self.add(rect(-w * .5 - 1, -l - 3, w * .5 + 1, -l), "steel", w * .3, 2, z=0)
            self.add(rect(-w * .5 + 2, -l - 3, w * .5 - 2, -l - .5), glow, 0, 1, "flat", solid=False)

    def windows(self, p, q, n, glow, size=1.0):
        """n little lights in a row."""
        for x, y in along(p, q, n):
            self.add(rect(x - size, y - size, x + size, y + size), glow, .2, 1, "flat", solid=False)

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
        for f in hull.under:
            f(self)
        self.c[m] = c[m]
        self.light += blur(c * shine[..., None], 5) * bloom
        for f in hull.over:
            f(self)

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

    def fire(self, x, y, r, seed=1):
        """A burning hole."""
        self.smoke(x, y - 2, r * .7, seed, .8, n=8, dx=.12)
        self.blast(x, y, r * .62, seed)

    def plume(self, x, y, turn, n=26, w=5, glow="ember"):
        """An engine's flame, n px long, leaving (x, y) up the screen, turned by turn."""
        a = math.radians(turn)
        ux, uy = math.sin(a), -math.cos(a)
        box = around(x + ux * n / 2, y + uy * n / 2, n / 2 + w * 2)
        u, v = X[box] - x, Y[box] - y
        t, d = (u * ux + v * uy) / n, np.abs(u * uy - v * ux)
        for k, i in ((1, 1), (.75, 2), (.5, 3), (.26, 4)):
            self.c[box][(t >= -.02) & (t < k ** .5) & (d < w * k * (1 - np.clip(t, 0, 1)) ** .6)] = RGB[NM[glow], i]
        m = np.zeros((VH, VW), bool)
        m[box] = (t >= 0) & (t < .7) & (d < w)
        self.glow(m, RGB[NM[glow], 2], max(4, w * 1.2), .9)

    def flash(self, x, y, turn, n=34, glow="ember"):
        """Fire out of a muzzle that points down the screen, turned by turn."""
        a = math.radians(turn)
        ux, uy = -math.sin(a), math.cos(a)
        mx, my = x + ux * n * .4, y + uy * n * .4
        box = around(mx, my, n)
        u, v = X[box] - x, Y[box] - y
        t, d = (u * ux + v * uy) / n, np.abs(u * uy - v * ux) / n
        f = noise(X[box] / 4, Y[box] / 4, int(x + y) % 40) * .5 + .7
        for k, i in ((1, 1), (.78, 2), (.56, 3), (.34, 4)):
            wide = np.sin(np.clip(np.clip(t / k, 0, 1) * 2.6 + .35, 0, math.pi))
            self.c[box][(t > -.05) & (t < k) & (d < .42 * f * k * wide)] = RGB[NM[glow], i]
        self.glow(np.hypot(X - mx, Y - my) < n * .4, RGB[NM[glow], 2], n * .4, .9)

    def shell(self, x, y, turn, tail=46, glow="ember", k=1.0):
        """A heavy shell on its way, its trail behind it."""
        a = math.radians(turn)
        ux, uy = -math.sin(a), math.cos(a)
        box = around(x - ux * tail / 2, y - uy * tail / 2, tail / 2 + 12)
        u, v = X[box] - x, Y[box] - y
        t, d = -(u * ux + v * uy), np.abs(u * uy - v * ux)
        f = np.clip(1 - t / tail, 0, 1)
        self.c[box] = lerp(self.c[box], RGB[NM[glow], 2], (((t > 0) & (d < 4.6 * k * f)) * f * .85)[..., None])
        core = np.hypot(np.maximum(0, np.abs(t) - 5 * k), d)
        for r, i in ((6.4, 0), (5, 2), (3.4, 3), (1.8, 4)):
            self.c[box][core < r * k] = RGB[NM[glow], i]
        self.glow(np.hypot(X - x, Y - y) < 5, RGB[NM[glow], 2], 8, 1)

    def wreck(self, hull, x, y, turn=0, k=.9, dark=.6):
        """A piece that falls out of the sky, its middle at (x, y): turned, smaller, darker. Returns a function that says where
        a point of the hull is now."""
        c, m, _ = hull.lit()
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        im = Image.fromarray(np.dstack([np.clip(c, 0, 255), m * 255])[y0:y1, x0:x1].astype(np.uint8), "RGBA")
        im = im.resize((round(im.width * k), round(im.height * k)), Image.NEAREST).rotate(-turn, Image.NEAREST, expand=True)
        to = Image.new("RGBA", (VW, VH))
        to.paste(im, (round(x - im.width / 2), round(y - im.height / 2)))
        q = np.asarray(to, F)
        on = q[..., 3] > 0
        self.c[on] = q[on][:, :3] * dark
        p, s = math.cos(math.radians(turn)) * k, math.sin(math.radians(turn)) * k
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        return lambda u, v: (x + (u - cx) * p - (v - cy) * s, y + (u - cx) * s + (v - cy) * p)

    def orb(self, x, y, r, glow="plasma"):
        """A ball of light."""
        box = around(x, y, r * 1.5)
        d = np.hypot(X[box] - x, Y[box] - y) / r + (noise(X[box] / 4, Y[box] / 4, 3) - .5) * .4
        for k, i in ((1, 1), (.77, 2), (.54, 3), (.35, 4)):
            self.c[box][d < k] = RGB[NM[glow], i]
        self.glow(np.hypot(X - x, Y - y) < r, RGB[NM[glow], 2], r, 1.2)

    def star(self, x, y, r, pull=(), seed=3):
        """A star r px wide: white-hot, grainy, orange at its rim. pull: the angles at which a magnet draws it out to a point."""
        box = around(x, y, r * 1.7)
        u, v = X[box] - x, Y[box] - y
        d, t = np.hypot(u, v) / r, np.degrees(np.arctan2(v, u))
        edge = 1 + .05 * (noise(t / 14 + 40, d * 0, seed) - .5)
        for a in pull:
            edge = edge + .2 * np.clip(1 - np.abs((t - a + 180) % 360 - 180) / 9, 0, 1) ** 1.7
        if not pull:
            edge = edge + .3 * noise(t / 7 + 40, d * 1.5, seed + 2) ** 3
        d = d / edge
        grain = np.abs(noise(u / 7 + 30, v / 7 + 30, seed) - .5) * 2
        spot = np.clip(noise(u / 15 + 9, v / 15 + 9, seed + 5) - .66, 0, 1) * 5
        k = 4.9 - 2.7 * np.clip(d, 0, 1) ** 4 - .9 * np.clip(.3 - grain, 0, 1) / .3 * np.clip(d + .2, 0, 1) - spot + (BAYER[box] - .5) * .7
        on = d < 1
        self.c[box][on] = RGB[NM["ember"], np.clip(k, 1, 4).astype(int)][on]
        self.glow(np.hypot(X - x, Y - y) < r, RGB[NM["ember"], 2], r * .4, .9)

    def rays(self, x, y, r, gaps, dark=(), dusk=.62, reach=760):
        """The light of a star at (x, y) on the ground, from r px on: through gaps (from one angle to another), but not where
        something dark lies in its way. dusk: how bright the rest of the ground still is."""
        d, t = np.hypot(X - x, Y - y), np.degrees(np.arctan2(Y - y, X - x)) % 360
        inside = lambda a, b: np.clip(np.minimum((t - a) % 360, (b - t) % 360) * d / 57.3 / 2.5, 0, 1) * ((t - a) % 360 < b - a)
        s = np.max([inside(a, b) for a, b in gaps], axis=0)
        for a, b in dark:
            s = s * (1 - inside(a, b))
        far = np.clip(1.05 - d / reach, 0, 1)[..., None]
        lum = self.c.mean(2, keepdims=True) / 255
        lit = F((255, 182, 88)) * (.08 + .46 * far ** 1.6 + 2.2 * lum)
        self.c = lerp(self.c * dusk, lit, np.clip(s * (d > r), 0, 1)[..., None] * (.35 + .55 * far))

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

    def ring(self, x, y, r, n, a0=0):
        for k in range(n):
            self.ball(*pol(x, y, r, a0 + k * 360 / n))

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


# --- 1 Solstice ------------------------------------------------------------------------------------
SPEARS = ((0, 322, 32), (180, 322, 32), (90, 186, 27), (270, 156, 23))  # angle, how far out the tip is, half its width
SLIT = 4.4  # half of the gap between two blocks, in degrees


def shafts(turn, there):
    """Where the light gets out of the ring, from one angle to another: between its blocks, and wherever one is gone."""
    a = [turn + k * 45 for k in range(8)]
    return [(q - SLIT, q + SLIT) for q in a] + [(a[k] - SLIT, a[k] + 45 + SLIT) for k in range(8) if k not in there]


def solstice(turn=0, aim=(480, 470), there=range(8), holds=range(12), spears=range(4), holes=(), star=True, at=(480, 168)):
    """A star in a ring of eight blocks, held by twelve magnets. turn: the ring's; there, holds, spears: the blocks, magnets
    and spears it still has."""
    h = Hull(*at)
    if star:
        h.add(disc(0, 0, 53), "ember", 0, 1, "flat", z=0)
        h.over.append(lambda sc: sc.star(*at, 56, [k * 30 + 15 for k in holds]))
        h.under.append(lambda sc: sc.rays(*at, 90, shafts(turn, there), [(SPEARS[i][0] - 15, SPEARS[i][0] + 15) for i in spears]))
    for x, w in ((-54, 30), (-18, 34), (18, 34), (54, 30)):
        h.nozzle(x, -144 + abs(x) * .12, w, 20)
    for k in range(12):  # the collar: magnets that point at the star
        h.add(wedge(0, 0, 84, 98, k * 30, k * 30 + 30), "obsidian", 5, 3, z=1)
        if k not in holds:
            continue
        with h.at(*pol(0, 0, 82, k * 30 + 15), k * 30 + 105):
            h.add([(-16, -8), (16, -8), (12, 8), (-12, 8)], "gunmetal", 9, 4, z=4)
            h.add([(-7, 6), (7, 6), (4, 15), (-4, 15)], "obsidian", 6, 3, z=4)
            h.add([(-4, 11), (4, 11), (2.5, 16), (-2.5, 16)], "ember", 0, 1, "flat", solid=False)
            h.groove([(-12, -1), (12, -1)], 1)
    for k in there:  # the ring: each block has a gold front, two ivory slopes and an edge lit by the star
        wide = 45 - 2 * SLIT
        a = [turn + k * 45 + SLIT + wide * t for t in (0, .5, 1)]
        out, brow, top, back = ([pol(0, 0, r, q) for q in a] for r in (162, 151, 128, 98))
        h.add(out + back[::-1], "obsidian", 6, 3, z=2)
        for i in (0, 1):
            h.face([(*top[i], 30), (*brow[i], 18), (*brow[i + 1], 18), (*top[i + 1], 30)], "ivory", .2, 2.2, 6.6)
            h.face([(*brow[i], 18), (*out[i], 6), (*out[i + 1], 6), (*brow[i + 1], 18)], "gold", .3, 2.4, 6.8)
            h.face([(*top[i], 30), (*back[i], 20), (*back[i + 1], 20), (*top[i + 1], 30)], "ivory", -.2, 2.2, 6.4)
        for t in (.24, .76):
            q = a[0] + wide * t
            h.groove([pol(0, 0, 100, q), pol(0, 0, 162, q)], 1.2)
        for t in (.1, .9):
            h.bolts([pol(0, 0, r, a[0] + wide * t) for r in (112, 128, 143)])
        h.add([pol(0, 0, 102, a[0] + 2 + (wide - 4) * t) for t in (0, .5, 1)], "ember", .3, 1, "flat", solid=False, width=2)
        h.aimed(*pol(0, 0, 130, a[1]), aim, r=11, metal="steel")
    for a, n, w in (SPEARS[i] for i in spears):  # across the ring, from the collar out
        with h.at(0, 0, a - 90):
            m = n - 74
            c, e = 74 + m * .3, 74 + m * .56  # where it is widest, and where it narrows to a needle
            for s in (-1, 1):
                h.face([(0, c, 46), (0, 74, 36), (s * w, c, 27)], "gold", .3, 2.4, 7)
                h.face([(0, c, 46), (s * w, c, 27), (s * w * .44, e, 26), (0, e, 40)], "gold", .3, 2.4, 7)
                h.face([(0, e, 40), (s * w * .44, e, 26), (0, n, 19)], "gold", .3, 2.4, 7)
                h.groove([(s * w * .9, c + 5), (s * 4, c + m * .1)], 1.2)
                h.groove([(s * w * .8, c + m * .1), (s * 3, c + m * .17)], 1.2)
                if n > 200:  # a fin
                    h.face([(s * w * .42, e - 30, 32), (s * w * 1.35, e + 4, 20), (s * w * .3, e + 26, 30)], "ivory", .2, 2.2, 6.6)
                    h.groove([(s * w * .5, e - 8), (s * w * .95, e + 3)], 1)
            h.strip([(0, c + 14), (0, n - 36)], "ember", 1.8)
            h.add(ngon(0, c - 6, 9, 6), "obsidian", 2, 2, z=44)
            h.add(ngon(0, c - 6, 6, 6), "ember", .4, 1, "flat", solid=False)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def solstice_fight():
    sc = Scene("ocean")
    me = 492, 470
    h = solstice(24, me, (0, 1, 3, 4, 5, 6, 7), (0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11), holes=((66, 122, 12, 4), (118, 72, 9, 7)))
    sc.ship(h)
    for i, m in enumerate(h.muzzles):
        if i % 2 == 0:
            sc.volley(m, me, 4, 20 + i * 6, 60)
    sc.gun(452, 424, -.32, 5, 34)
    sc.sparks(404, 252, 26, 22, 4)
    sc.me(*me)
    return sc


def solstice_states():
    sc = Scene("ocean")
    sc.ship(solstice(24, (480, 300), (4, 5, 6), range(4, 11), holes=((92, -40, 10, 3),), at=(480, 92)))
    sc.me(480, 296)
    yield "EVERY BLOCK YOU BREAK LETS MORE OF ITS LIGHT OUT", sc
    sc = Scene("ocean")
    sun, ring = (306, 236), (560, 128)
    sc.rays(*sun, 40, ((-10, 190), (170, 370)), (), .8, 560)
    torn = (-88, 46, 20, 3), (-60, 78, 15, 5)
    sc.ship(solstice(24, (480, 300), (0, 3, 4, 5, 6, 7), (0, 1, 2, 7, 8, 9, 10, 11), (0, 2, 3), torn, False, ring))
    for i, k in enumerate((.18, .36, .52, .68)):  # the way it came
        sc.blast(*mix(sun, ring, k), 40 - i * 8, 5 + i)
    sc.star(*sun, 56)
    sc.sparks(*sun, 60, 120, 6)
    yield "WITHOUT ITS MAGNETS THE STAR BREAKS OUT", sc


# --- 2 Amethyst ------------------------------------------------------------------------------------
SPINE = [(-306, -66), (-238, -44), (-162, -28), (-84, -18), (0, -14)]
STONES = [(-84, 4, 30, 82, 138, 6), (-162, -10, 26, 70, 110, 12), (-236, -30, 22, 58, 86, 18), (-302, -56, 17, 46, 64, 25)]  # x, y, half as wide, up, down, turn


def stone(h, x, y, w, up, down, turn=0, z=8, high=None):
    """A cut stone, a ship of its own: steep faces, flatter ones above them, a table with a slit of light, a steel point."""
    hi = high or w * .5
    with h.at(x, y, turn):
        sh = w * .12
        o = [(0, -up), (-w * .8, -up * .36), (-w, sh), (0, down), (w, sh), (w * .8, -up * .36)]
        t = [(0, -up * .5), (-w * .4, -up * .2), (-w * .44, sh), (0, down * .5), (w * .44, sh), (w * .4, -up * .2)]
        g = [mix(p, q, .42) for p, q in zip(o, t)]
        for k in range(6):
            j = (k + 1) % 6
            h.face([(*g[k], z + hi * .62), (*o[k], z), (*o[j], z), (*g[j], z + hi * .62)], "violet", 0, 2.0, 5.9)
            h.face([(*t[k], z + hi), (*g[k], z + hi * .62), (*g[j], z + hi * .62), (*t[j], z + hi)], "violet", .5, 2.4, 6.2)
        h.face([(*p, z + hi) for p in t], "violet", .1)
        for s in (-1, 1):  # cuts down its long faces
            for k in (.32, .6):
                a, b = mix(o[2], o[3], k), mix(t[2], t[3], k)
                h.groove([(s * a[0], a[1]), (s * b[0], b[1])], 1)
        for q, metal, d, tone in ((.37, "obsidian", -1.6, -1), (.28, "magenta", 1, 0)):
            h.add([(0, -up * q), (-w * q * .72, -up * q * .3), (-w * q * .76, sh), (0, down * q), (w * q * .76, sh), (w * q * .72, -up * q * .3)], metal, d, 1, "flat", solid=False, tone=tone)
        a = mix(o[2], o[3], .8)
        h.paint([a, (0, down), (-a[0], a[1]), (0, down * .73)], "steel", .5)
        h.muzzles.append(h.pt(0, down + 3))


def amethyst(there=(1,) * 8, aim=(480, 470), holes=(), at=(480, 134)):
    """Nine stones on one spine. there: which of the outer ones it still has, from the middle out, left then right."""
    h = Hull(*at)
    for s in h.both():
        for x, y, w in ((-122, -60, 26), (-198, -72, 22)):
            h.add([(x - w * .7, y + 24), (x - w * .6, y - 2), (x + w * .6, y - 2), (x + w * .7, y + 24)], "gunmetal", 6, 4, z=1)
            h.nozzle(x, y, w, 18, 7, "magenta")
        for p, q in zip(SPINE, SPINE[1:]):
            h.add(bar(p, q, 60, 60), "obsidian", 8, 6, z=0)
        for p, q in zip(SPINE, SPINE[1:]):
            a0, a1, m0, m1, b0, b1 = ((x, y + d) for d in (-24, -6, 21) for x, y in (p, q))
            h.face([(*m0, 17), (*a0, 9), (*a1, 9), (*m1, 17)], "gunmetal", .2)
            h.face([(*m0, 17), (*b0, 9), (*b1, 9), (*m1, 17)], "gunmetal", .2)
            for k in (.33, .66):
                h.groove([mix(a0, a1, k), mix(b0, b1, k)], 1.3)
            for x, y in along(mix(a0, b0, .2), mix(a1, b1, .2), 7):
                h.add(rect(x - 1.5, y - 2.5, x + 1.5, y + 2.5), "gunmetal", 1.6, 1, solid=False)
            h.strip([mix(b0, b1, .08), mix(b0, b1, .92)], "magenta", 1.4)
        for x, y in ((-46, -18), (-122, -22), (-199, -36), (-269, -54)):
            h.add(ngon(x, y, 16, 8, 22), "obsidian", 3, 2, z=15)
            h.aimed(x, y, aim, r=9, metal="violet")
    # the middle: engines and armour behind the great stone
    for x in (-54, -19, 19, 54):
        h.nozzle(x, -96 + abs(x) * .16, 30, 20, 0, "magenta")
    o = [(-68, -96), (68, -96), (90, -66), (74, 34), (44, 70), (-44, 70), (-74, 34), (-90, -66)]
    h.add(o, "obsidian", 8, 6, z=8)
    t = shrink(o, 7)
    h.block(t, shrink(t, 14), 14, 24, "gunmetal", tone=.1, up=-.4)
    for s in h.both():
        h.panels((-60, -84), (-24, -84), (-24, 50), (-60, 26), 2, 6, 4, busy=.3)
        for y in (-52, -30, -8):
            h.lamp(-75 + (y + 52) * .1, y, "magenta", 1.4)
    for i in range(8):
        x, y, w, up, down, turn = STONES[i % 4]
        s = 1 if i < 4 else -1
        h.add(ngon(s * x, y - 6, w * .95, 8, 22), "gunmetal" if there[i] else "obsidian", 4, 3, z=15)  # its mount
        if there[i]:
            stone(h, s * x, y, w, up, down, s * turn, 19)
        else:
            h.add(ngon(s * x, y - 6, w * .6, 8, 22), "obsidian", -3, 1, "flat", solid=False, tone=-1)
    stone(h, 0, 22, 54, 130, 182, 0, 28, 26)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def amethyst_fight():
    sc = Scene("earth")
    me = 412, 456
    h = amethyst(aim=me, holes=((92, 46, 9, 4), (80, 84, 7, 6)))
    tips = h.muzzles[-9:]
    for i, k in enumerate((3, 2, 1, 0, 8, 4, 5, 6, 7)):  # from left to right: five burn, two aim
        x, y = tips[k]
        a = math.radians(0 if k == 8 else STONES[k % 4][5] * (1 if k < 4 else -1))
        q = x - math.sin(a) * 600, y + math.cos(a) * 600
        if i in (2, 6):
            for u, v in along((x, y), q, 50):
                if v < VH - 6:
                    sc.c[int(v):int(v) + 6, int(u) - 1:int(u) + 1] = RGB[NM["magenta"], 3]
        elif i not in (3, 5):
            sc.beam((x, y), q, 9 if k == 8 else 5.5, "magenta", 10)
            sc.sparks(x, y, 18, 18, i, "magenta", 0, 180)
    sc.ship(h, 1)
    for i, m in enumerate(h.muzzles[:16]):
        if i % 2 == 0:
            sc.volley(m, me, 4, 12 + i * 7, 62)
    sc.gun(428, 408, .5, 5, 36)
    sc.me(*me)
    return sc


def amethyst_states():
    sc = Scene("earth")
    me = 480, 170
    pts = [(480 + (x - 480) * 1.9, y) for x, y in ngon(*me, 124, 6, 30)]
    for i in range(6):
        sc.beam(pts[i], pts[(i + 2) % 6], 4, "magenta", 9)
    air = Hull(0, 0)
    for p in pts:
        stone(air, *p, 20, 46, 66, bearing(p, me), 10)
    sc.ship(air, 1)
    sc.me(*me)
    yield "THE STONES FLY OFF AND CLOSE A STAR OF LIGHT ROUND YOU", sc
    sc = Scene("earth")
    me = 600, 320
    h = amethyst((0, 0, 1, 0, 0, 0, 0, 0), me, ((-22, 74, 12, 3), (26, 10, 14, 5), (10, 120, 9, 7), (-120, -30, 13, 4), (140, -26, 16, 8), (206, -40, 12, 3)), (480, 116))
    sc.beam((480, 312), (480, 540), 15, "magenta", 16)
    sc.ship(h, 1)
    air, rng = Hull(0, 0), random.Random(4)  # a stone that has just burst
    for k in range(17):
        a, w = k * 360 / 17 + rng.uniform(-8, 8), rng.uniform(4, 9)
        with air.at(*pol(664, 172, rng.uniform(34, 104), a), a - 90 + rng.uniform(-20, 20)):
            for y, s, tone in ((-1.6, -1, .3), (-1.6, 1, -.2), (2.4, -1, .2), (2.4, 1, -.5)):
                air.face([(0, 0, 8), (0, w * y, 2), (s * w, 0, 2)], "violet", tone, 2.2, 6)
    sc.ship(air, 1)
    sc.blast(664, 172, 24, 5, "magenta")
    sc.sparks(664, 172, 80, 96, 5, "magenta")
    sc.fire(340, 104, 22, 4)
    for i, m in enumerate(h.muzzles[:16]):
        if i % 4 == 0:
            sc.volley(m, me, 4, 16 + i * 5, 46)
    yield "BARE, THE GREAT STONE BURNS WITHOUT A PAUSE", sc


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


def nightfall(open_=(), guns=(0, 1, 2, 3, 4, 5), bay=True, aim=(480, 470), holes=(), h=None, traps=((-56, -34), (-156, -66), (-284, -46))):
    """A black flying wing. open_: which silos (0-7 left, 8-15 right) and guns: which turrets (0-2, 3-5) are out.
    h: the Hull to draw it on, traps: where its turrets are (tools/gen_warships.py)."""
    h = h or Hull(480, 142)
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
        x, y = traps[i % 3]
        x = x if i < 3 else -x
        with h.at(x, y):
            if i in guns:
                h.add(rect(-12, -12, 12, 12, 3), "crimson", 2, 2, solid=False, tone=-.5)
                h.aimed(0, 0, aim, metal="crimson")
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


# --- 4 Gordian -------------------------------------------------------------------------------------
KNOT = [(0, 148), (276, -124), (130, -80), (-106, 94), (-204, 94), (-296, 12), (-122, -128),
        (122, -128), (296, 12), (204, 94), (106, 94), (-130, -80), (-276, -124)]  # the corners of its band, from the nose on
HALF = 21  # half as wide as the band


class Band:
    """An endless band. A place on it is so many px from its first corner. Where it crosses itself, it is a bridge and a
    tunnel in turns; what lies between two crossings is a stretch."""

    def __init__(self, corners):
        n = len(corners)
        ends = [(corners[i], corners[(i + 1) % n]) for i in range(n)]
        self.x, self.y = zip(*corners)
        self.way = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in ends]
        self.turns = [sum(math.dist(*e) for e in ends[:i]) for i in range(n + 1)]
        self.long = self.turns.pop()
        self.cross = []
        for i, (a, b) in enumerate(ends):
            for j, (c, d) in enumerate(ends):
                u, v, w = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]), (c[0] - a[0], c[1] - a[1])
                k = u[0] * v[1] - u[1] * v[0]
                if (i - j) % n not in (0, 1, n - 1) and abs(k) > 1:
                    s, t = (w[0] * v[1] - w[1] * v[0]) / k, (w[0] * u[1] - w[1] * u[0]) / k
                    if 0 < s < 1 and 0 < t < 1:
                        self.cross.append(self.turns[i] + s * math.dist(a, b))
        self.cross.sort()

    def at(self, s):
        return tuple(float(np.interp(s, self.turns, q, period=self.long)) for q in (self.x, self.y))

    def heading(self, s):
        return self.way[sum(t <= s % self.long for t in self.turns) - 1]

    def high(self, s):
        """0 in a tunnel, 1 on a bridge."""
        return float(np.interp(s, self.cross, [1 - i % 2 for i in range(len(self.cross))], period=self.long))

    def stretch(self, s):
        return (sum(x <= s % self.long for x in self.cross) - 1) % len(self.cross)

    def beside(self, s, d):
        """The point d px beside that place; at a corner, where the two sides meet."""
        (x, y), u, v = self.at(s), self.heading(s - .4), self.heading(s + .4)
        t = (v - u + math.pi) % math.tau - math.pi
        k = d / max(.3, math.cos(t / 2))
        return x - math.sin(u + t / 2) * k, y + math.cos(u + t / 2) * k

    def bits(self, up):
        """The straight bits of all bridges or of all tunnels, each from half way to its neighbours."""
        x = [self.cross[-1] - self.long, *self.cross, self.cross[0] + self.long]
        for p, q, r in list(zip(x, x[1:], x[2:]))[1 - up::2]:
            a, b = (p + q) / 2, (q + r) / 2
            cuts = sorted([a, q, b] + [t for t in self.turns if a < t < b])
            yield from zip(cuts, cuts[1:])


BAND = Band(KNOT)
CARS = [BAND.long * (k + .5) / 12 for k in range(12)]


def lay(h, bits, dark):
    """Lays bits of the band: a keel, slanted sides, plates of armour left and right, and the light in its bed of coils."""
    on = lambda s, d, z: (*BAND.beside(s, d), 10 + 16 * BAND.high(s) + z)
    area = lambda a, b, d, e: [BAND.beside(a, d), BAND.beside(b, d), BAND.beside(b, e), BAND.beside(a, e)]
    for a, b in bits:
        h.add(area(a, b, -HALF - 3, HALF + 3), "obsidian", 5, 3, z=3 + 16 * min(BAND.high(a), BAND.high(b)))
    for a, b in bits:
        for s in (-1, 1):
            h.face([on(a, s * (HALF - 5), 8), on(a, s * HALF, 0), on(b, s * HALF, 0), on(b, s * (HALF - 5), 8)], "steel", 1, 1.4, 6.4)
            h.face([on(a, s * (HALF - 5), 8), on(b, s * (HALF - 5), 8), on(b, s * 7, 8), on(a, s * 7, 8)], "gunmetal", 0, 1.6, 5)
        h.face([on(a, -7, 4), on(b, -7, 4), on(b, 7, 4), on(a, 7, 4)], "obsidian", 0, 1.6, 4.8)
        n = max(1, round((b - a) / 36))
        for k in range(n):
            p, q = a + (b - a) * k / n + (1.2 if k else 0), a + (b - a) * (k + 1) / n - (1.2 if k < n - 1 else 0)
            m = (p + q) / 2
            for s in (-1, 1):
                h.add(area(p, q, s * 8, s * (HALF - 3)), "steel", 2.2, 1.7, solid=False, tone=1)
                if q - p > 28 and (k + int(a)) % 3 == 1:
                    h.add(area(m - 9, m + 9, s * 11, s * 14.5), "obsidian", -2, 1, "flat", solid=False)
                elif q - p > 20:
                    h.bolts([BAND.beside(p + 5, s * 13), BAND.beside(q - 5, s * 13)])
        n = max(1, round((b - a) / 9))
        for k in range(n):
            m = a + (b - a) * (k + .5) / n
            for s in (-1, 1):
                h.groove([BAND.beside(m, s * 3), BAND.beside(m, s * 7)], -1.6, 2.2)
    for a, b in bits:
        if BAND.stretch((a + b) / 2) not in dark:
            h.add([BAND.beside(a, 0), BAND.beside(b, 0)], "red", .3, 1, "flat", solid=False, width=3.4)


def car(h, x, y, turn, aim):
    """A gun car: it grips the band from both sides and runs along it."""
    with h.at(x, y, turn):
        h.add([(27, 0), (16, -14), (13, -27), (-14, -27), (-21, -14), (-21, 14), (-14, 27), (13, 27), (16, 14)], "obsidian", 5, 3, z="top")
        h.add([(23, 0), (13, -12), (-18, -12), (-18, 12), (13, 12)], "gunmetal", 4, 3, z="top")
        for s in (-1, 1):
            h.add([(11, s * 13), (10, s * 25), (-12, s * 25), (-17, s * 13)], "crimson", 4, 3, z="top")
            h.lamp(-2, s * 20, "red", 1.4)
        if aim:
            h.aimed(-2, 0, aim, r=9.5)
        else:
            h.dome(-2, 0, 9, "redglass", "gunmetal")


def cap(h, i):
    """The armour round corner i of the band. It opens to let the light out."""
    s, t = BAND.turns[i], (BAND.way[i] - BAND.way[i - 1] + math.pi) % math.tau - math.pi
    side = -math.copysign(1, t)
    o = [BAND.beside(s + k * 17, side * d) for d, k in ((HALF + 3, -1), (HALF + 3, 0), (HALF + 3, 1), (9, .8), (9, 0), (9, -.8))]
    h.add(o, "crimson", 4, 3, z="top", tone=-.7)
    h.add([BAND.beside(s + k * 8, side * (HALF - 5)) for k in (-1, 0, 1)], "red", .3, 1, "flat", solid=False, width=1.2)


def gem(h, x, y):
    """Its core, a cut stone held by four claws in the loop at the nose."""
    k = lambda a, b: [(x, y - b), (x + a, y), (x, y + b), (x - a, y)]
    for u in (-1, 1):
        for v in (-1, 1):
            h.add(bar((x + u * 14, y + v * 12), (x + u * 50, y + v * 42), 15, 11), "obsidian", 6, 3, z=22)
            h.add(bar((x + u * 14, y + v * 12), (x + u * 48, y + v * 40), 10, 7), "steel", 5, 3, z=26)
    h.add(k(57, 47), "obsidian", 6, 4, z=24)
    h.block(k(54, 44.5), k(42, 34.5), 28, 38, "crimson", lo=1.4, hi=6.8)
    h.add(k(40, 32.5), "obsidian", -4, 2, solid=False)
    h.block(k(36, 29), k(19, 15.5), 36, 46, "redglass", "red", tone=.4, lo=1.6, hi=6.6)


def gordian(there=range(14), dark=(), cars=CARS, aim=(480, 500), holes=(), core=True, at=(480, 184)):
    """A band of armour tied in a knot, with gun cars running round it. there: the stretches it still has; dark: those whose
    light is out; core: with its core and engines."""
    h = Hull(*at)
    if core:
        for x in (-100, -50, 0, 50, 100):
            h.nozzle(x, -142, 38, 20, glow="red")
    for up in (0, 1):
        lay(h, [q for q in BAND.bits(up) if BAND.stretch(sum(q) / 2) in there], dark)
    for s in cars:
        if BAND.stretch(s) in there and BAND.high(s) > .1:  # else it is in a tunnel
            car(h, *BAND.at(s), math.degrees(BAND.heading(s)), aim)
    for i, (_, y) in enumerate(KNOT):
        if y > 0 and BAND.stretch(BAND.turns[i]) in there:
            cap(h, i)
    if core:
        gem(h, 0, 80)
    for q in holes:
        h.hole(*q)
    return h


def ways_out():
    """Where the light can leave the band: at a corner, straight on. The place and the direction, for all that lead down."""
    for i, (x, y) in enumerate(KNOT):
        for way in (BAND.way[i - 1], BAND.way[i] + math.pi):
            if y > 0 and math.sin(way) > .3:
                yield x, y, way


def net(sc, at, shut=()):
    """The band's corners open: its light goes straight on, over the whole screen."""
    for x, y, way in ways_out():
        if (x, y) not in shut:
            p = at[0] + x, at[1] + y
            sc.beam(p, (p[0] + math.cos(way) * 900, p[1] + math.sin(way) * 900), 7, "red", 8)


def gordian_fight():
    sc, me, at = Scene("edge_of_space"), (738, 454), (480, 176)
    net(sc, at)
    sc.ship(gordian(aim=me, at=at, holes=((258, 60, 8, 3), (243, 50, 6, 5), (272, 44, 5, 9))))
    for i, s in enumerate(q for q in CARS if BAND.high(q) > .1):
        x, y = BAND.at(s)
        sc.volley((at[0] + x, at[1] + y), (me[0] + (i % 4 - 1.5) * 44, me[1]), 4, 84 + i % 3 * 22, 56)
    for x in (-9, 9):
        sc.gun(me[0] + x, me[1] - 40, 0, 6, 30)
    sc.sparks(738, 238, 30, 26, 4)
    sc.me(*me)
    return sc


def gordian_states():
    sc, at = Scene("edge_of_space"), (540, 134)
    gap = (-206, 78, 20, 3), (-190, 104, 19, 8), (-222, 92, 15, 5)
    sc.ship(gordian(dark=(4,), cars=[s for s in CARS if BAND.stretch(s) != 4], aim=(300, 520), at=at, holes=gap))
    for i, (x, y, turn, k) in enumerate(((356, 262, 160, 1), (292, 296, 215, .94), (214, 318, 290, .86))):
        n = Hull(480, 270)
        car(n, 0, 0, 0, (480, 500))
        sc.wreck(n, x, y, turn, k, .85)
        sc.sparks(x + 20, y - 20, 16, 26, 4 + i, "red")
    sc.sparks(368, 228, 60, 40, 5, "red")
    sc.sparks(312, 194, 40, 34, 7, "red")
    yield "SHOOT A GAP, AND ITS GUN CARS RUN OFF THE END", sc
    sc, at = Scene("edge_of_space"), (430, 146)
    net(sc, at, [q for q in KNOT if q[0] > 0 or q[1] < 90])
    torn = (*BAND.at(1648), 17, 4), (*BAND.at(1668), 14, 7), (*BAND.at(2003), 16, 5)
    sc.wreck(gordian((8,), (8,), core=False, holes=torn), 706, 214, 28, .9, .8)
    sc.ship(gordian([k for k in range(14) if k != 8], aim=(480, 520), at=at, holes=((*BAND.at(1640), 13, 4),)))
    x, y = BAND.at(1640)
    sc.fire(at[0] + x, at[1] + y, 15, 3)
    sc.smoke(790, 196, 9, 5, .7, n=9, dx=-.5)
    sc.blast(790, 200, 10, 6)
    yield "A LOOP YOU CUT AT BOTH ENDS FALLS OFF", sc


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
            h.turret(0, 0, bearing(h.pt(0, 0), aim) - math.degrees(math.atan2(h.go[1], h.go[0])) if aim else 0, 11, "teal", length=34)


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


# --- 6 Cyclone -------------------------------------------------------------------------------------
def blade(h, a, seed=0, k=1, metals=("steel", "gunmetal", "gunmetal", "obsidian"), tones=(.7, .1, .9, .6)):
    """One blade, its root at the angle a: a thick outer edge, a flat back, a line of light along the inner edge."""
    with h.at(0, 0, a, k):
        n = 7
        outer = [pol(0, 0, 50 + 150 * (q / n) ** .85, -58 + 122 * q / n) for q in range(n + 1)]
        inner = [pol(0, 0, 50 + 150 * (q / n) ** 1.7, 36 + 28 * q / n) for q in range(n + 1)]
        rows = []
        for q, (o, i) in enumerate(zip(outer, inner)):
            z = 30 - 15 * q / n
            rows.append([(*o, 5), (*mix(o, i, .13), 12 - 3 * q / n), (*mix(o, i, .4), z), (*mix(o, i, .7), z - 1), (*i, 6)])
        h.add(outer + inner[::-1], "obsidian", 5, 4, z=0)
        h.loft(rows, metals, tones)
        for q, (c, d) in enumerate(zip(rows, rows[1:-1])):
            h.panels(c[2], d[2], d[3], c[3], 2, 2, seed=seed + q, busy=.22)
            h.groove([c[1][:2], c[2][:2]], 1)
            h.groove([c[3][:2], c[4][:2]], 1)
            p, q = mix(c[3], c[4], .42)[:2], mix(d[3], d[4], .42)[:2]
            h.strip([mix(p, q, .06), mix(p, q, .94)], "plasma", 2.4)


def cyclone(turn=-8, aim=(480, 470), blades=(1, 1, 1), holes=(), eye=1.0, at=(480, 200), back=70):
    """Two rotors of three blades on one hub, the rear one turned by back. eye: how far the shutters of the hub are open."""
    h = Hull(*at)
    for i in range(3):
        with h.at(0, 0, back + i * 120, 1, True):
            blade(h, 0, 35 + i * 7, .92, ("gunmetal", "obsidian", "obsidian", "obsidian"), (.6, .3, 1.2, .6))
    for i in range(3):
        if blades[i]:
            blade(h, turn + i * 120, i * 7)
    for i in range(3):
        if blades[i]:
            for r, a in ((90, 4), (131, 26), (166, 46)):
                x, y = pol(0, 0, r, turn + i * 120 + a)
                h.add(disc(x, y, 14), "obsidian", 2, 2, z="top")
                h.aimed(x, y, aim, r=10, metal="steel")
    # the hub
    h.add(ngon(0, 0, 64, 12, 15 + turn), "obsidian", 8, 6, z=14)
    for k in range(12):
        a = turn + k * 30
        q = [pol(0, 0, 60, a - 13.5), pol(0, 0, 60, a + 13.5), pol(0, 0, 43, a + 13), pol(0, 0, 43, a - 13)]
        h.block(q, shrink(q, 4), 20, 27, "gunmetal" if k % 4 else "steel", tone=.2)
        if k % 4:
            h.lamp(*pol(0, 0, 52, a), "plasma", 1.6)
    h.add(disc(0, 0, 40), "obsidian", 0, 1, "flat", z=20, tone=-1)
    h.add(disc(0, 0, 37), "steel", 6, 5, z=20)
    h.add(disc(0, 0, 29), "obsidian", 0, 1, "flat", z=18, tone=-1.5)
    h.add(disc(0, 0, 8 + 17 * eye), "plasma", 1, 1, "flat", z=18)
    if eye < 1:
        for k in range(6):  # shutters
            a, r = turn + k * 60, 26 * eye + 1
            q = [pol(0, 0, 29, a - 30), pol(0, 0, 30, a), pol(0, 0, 29, a + 30), pol(0, 0, r, a + 30), pol(0, 0, r, a - 28)]
            h.add(q, "gunmetal", 4, 3, z=19 + k % 2, tone=(-.4, .4)[k % 2])
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def swirl(sc, x, y, r0, r1, a, n=4, span=80, k=.55):
    """The streaks a turning blade leaves behind it."""
    for i in range(n):
        r = r0 + (r1 - r0) * i / (n - 1)
        for q in range(5):
            sc.arc(x, y, r, a - span + q * span / 5, a - span + (q + 1) * span / 5, RGB[NM["plasma"], 3], k * (q + 1) / 5, 1.4)


def cyclone_fight():
    sc = Scene("alien_descent")
    me, at = (616, 482), (480, 200)
    for i in range(3):
        swirl(sc, *at, 156, 214, 40 + i * 120)
    h = cyclone(-8, me, holes=((-158, 58, 11, 3),), eye=.45)
    sc.ship(h)
    for i in range(3):  # each blade leaves a spiral of shots
        for k in range(36):
            sc.ball(*pol(*at, 222 + k * 12.5, 54 + i * 120 - k * 6.4))
    for i in (4, 16):
        sc.volley(h.muzzles[i], me, 3, 20 + i * 2, 60, 4)
    sc.sparks(620, 274, 60, 36, 7, "ember", 20, 200)
    sc.blast(620, 268, 9, 4)
    sc.gun(618, 438, 0, 4, 44)
    sc.me(*me)
    return sc


def cyclone_states():
    sc = Scene("alien_descent")
    at = 480, 168
    sc.ship(cyclone(4, (404, 316), holes=((122, 60, 13, 3), (-100, 98, 11, 5), (150, 104, 9, 8), (24, -150, 10, 2)), at=at, back=84))
    for a, k in ((26, 4), (136, 9)):
        sc.smoke(*pol(*at, 128, a), 9, k, .7, n=7)
    sc.orb(*at, 25)
    sc.sparks(*at, 60, 62, 4, "plasma")
    sc.gun(414, 296, .48, 3, 36)
    yield "SHOT TO A STANDSTILL, IT OPENS ITS EYE FOR 4 S", sc
    sc = Scene("alien_descent")
    at = 366, 166
    h = cyclone(-30, (640, 330), (0, 1, 1), ((-20, -128, 12, 3),), .45, at, 44)
    for i in (1, 2):
        swirl(sc, *at, 156, 210, 18 + i * 120, 3, 60)
    sc.ship(h)
    for q, k in ((-64, .24), (-32, .4)):  # where it was a moment ago
        was = Hull(700 + q * .3, 176 + q * .9)
        blade(was, 150 + q)
        c, m, _ = was.lit()
        sc.c[m] = lerp(sc.c[m], c[m], k)
    off = Hull(700, 176)
    blade(off, 150)
    sc.ship(off)
    sc.arc(690, 160, 210, 60, 130, RGB[NM["plasma"], 3], .5, 1.6)
    sc.arc(690, 160, 196, 70, 120, RGB[NM["plasma"], 3], .4, 1.4)
    for i, m in enumerate(h.muzzles):
        if i % 3 == 0:
            sc.volley(m, (620, 420), 3, 24 + i * 5, 56)
    yield "A BLADE COMES OFF, SWEEPS ROUND THE SCREEN AND RETURNS", sc


# --- 7 Vertigo -------------------------------------------------------------------------------------
def tower(h, r, floors, turn, step, aim, z=14, rise=13, lean=3, armed=3, there=None, notch=0):
    """A tower seen from above: triangles on top of each other, each smaller than the one below and turned step further.
    there: the floors it still has; armed: so many floors carry guns; notch: how wide the slots in its edges are."""
    R = [r * .747 ** k for k in range(floors)]
    walls = [[(x, y - k * lean) for x, y in ngon(0, 0, R[k], 3, turn + step * k)] for k in range(floors)]
    for k in there or range(floors):
        o, z0, z1, metal = walls[k], z + k * rise, z + (k + 1) * rise, ("glass", "gunmetal")[k % 2]
        big_one = R[k] > 90
        roof = shrink(o, max(2.2, R[k] * .03))
        h.block(o, roof, z0, z1, metal, tone=.5, lo=1.6, hi=6.6)
        if k == floors - 1:  # the core
            h.add(shrink(roof, R[k] * .1), "obsidian", 1, 2, z=z1)
            h.add(shrink(roof, R[k] * .17), "plasma", 0, 1, "flat", solid=False, tone=-1.6)
            h.add(shrink(roof, R[k] * .26), "plasma", 0, 1, "flat", solid=False, tone=.4)
            break
        up = walls[k + 1]
        for i, v in enumerate(roof):  # what the next floor leaves free: a corner that slopes down to its tip
            a, b = sorted(up, key=lambda p: math.dist(p, v))[:2]
            if not step:  # the floors line up: a terrace along each edge
                w = roof[(i + 1) % 3]
                h.face([(*v, z1 - 4), (*w, z1 - 4), (*up[(i + 1) % 3], z1 + 1), (*up[i], z1 + 1)], metal, .2, 1.7, 5.6)
                a, b = up[i], w
            else:
                h.face([(*v, z1 - 5), (*a, z1 + 1), (*b, z1 + 1)], metal, .2, 1.7, 5.6)
                if R[k] > 60:
                    inner = shrink([v, a, b], 5 if big_one else 3.5)
                    h.add(inner, None, 1.8, 1.6, solid=False)
                    n = max(2, round(R[k] / 46))
                    for t in (q / n for q in range(1, n)):  # ribs from its outer edge in to the next floor
                        h.groove([mix(inner[0], inner[2], t), mix(inner[0], inner[1], t) if t < .5 else mix(inner[1], inner[2], t * .9)], 1)
            h.strip([mix(v, b, .1), mix(v, b, .95)], "plasma", 1.7 if big_one else 1)
            h.lamp(*mix(v, mix(a, b, .5), .14), "plasma", 1.6 if big_one else 1)
        if notch:
            for a, b in zip(roof, roof[1:] + roof[:1]):  # a slot in the middle of each edge, as deep as the next floor lets it
                c, u = mix(a, b, .5), mix(up[0], mix(up[1], up[2], .5), 2 / 3)
                with h.at(*c, math.degrees(math.atan2(c[1] - u[1], c[0] - u[0])) - 90):
                    w, d = notch / 2, R[k] * .5 - R[k + 1] * .5 + 2
                    h.add(rect(-w - 2.5, -d, w + 2.5, 3), "gunmetal", 0, 1, "flat", z=z1 + 1.5, solid=False, tone=.6)
                    metal, tone = ("obsidian", -1.2) if step else ("plasma", -.5)  # in line, the light of the core falls through them
                    h.add(rect(-w, -d, w, 4), metal, 0, 1, "flat", z=z1 - 3, solid=False, tone=tone)
                    for q in (-w, w - 1.4):
                        h.add(rect(q, -d, q + 1.4, 2), "plasma", 0, 1, "flat", solid=False, tone=-.4)
        for v in roof if k < armed else ():
            a, b = sorted(up, key=lambda p: math.dist(p, v))[:2]
            c = mix(v, mix(a, b, .5), .42) if step else mix(v, a, .5)
            n = max(5.5, R[k] * .058)
            h.add(ngon(*c, n + 4, 8, 22), "obsidian", 2, 2, z="top", solid=False)
            h.aimed(*c, aim, r=n, metal="steel")


def vertigo(turn=90, step=12, aim=(480, 470), there=range(6), sides=(1, 1), holes=(), at=(480, 150)):
    """The great tower, and on its arms two small ones that turn the other way. turn: its lowest floor's; step: how much further
    each floor above is turned; there, sides: the floors and side towers it still has."""
    h = Hull(*at)
    for s in h.both():
        for x, w in ((-52, 34), (-96, 28), (-138, 24)):
            h.nozzle(x, -84 + (abs(x) - 52) * .06, w, 20, 0, "plasma")
        x, end = (-236, [(-250, -78), (-268, -52), (-250, -28)]) if sides[s] else (-180, [(-196, -82), (-182, -66), (-204, -50), (-188, -36)])
        h.add([(0, -92), *end, (0, 10)], "obsidian", 8, 6, z=0)  # the arm, or its torn stump
        h.panels((-20, -84), (x, -72), (x, -37), (-20, -4), -x // 25, 3, 5, busy=.25)
        for y in (-66, -40):
            h.tube([(-150, y), (x + (10 if sides[s] else -12), y + 2)], 6, "gunmetal", z=8, clamps=16)
    for k, s in enumerate((-1, 1)):
        if sides[k]:
            with h.at(s * 246, -50):
                tower(h, 84, 4, turn, -step * s, aim, 10, 10, 2, 1)
    tower(h, 186, 6, turn, step, aim, there=there, notch=13)
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def vertigo_fight():
    sc = Scene("alien_wastes")
    me = 566, 466
    h = vertigo(90, 12, me, holes=((-72, 60, 15, 4), (-56, 84, 11, 9), (262, -14, 11, 6)))
    sc.ship(h, .6)
    for k in range(3):  # its corners leave long spirals of shots, the side towers' go the other way
        for j in range(26):
            sc.ball(*pol(480, 150, 198 + j * 17, 90 + k * 120 - j * 5))
        for j in range(9):
            for s in (-1, 1):
                x, y = pol(480 + s * 246, 100, 92 + j * 18, 90 + k * 120 + s * j * 9)
                if math.dist((x, y), (480, 150)) > 190:
                    sc.ball(x, y, 3)
    sc.gun(560, 414, -.12, 5, 36)
    sc.sparks(532, 232, 18, 20, 3)
    sc.me(*me)
    return sc


def vertigo_states():
    sc = Scene("alien_wastes")
    sc.ship(vertigo(30, 0, (480, 300)), .6)
    for a in (30, 150, 270):
        sc.beam(pol(480, 150, 178, a), pol(480, 150, 900, a), 13, "plasma", 14)
    sc.gun(480, 262, 0, 3, 30)
    sc.me(480, 304)
    yield "ITS FLOORS LINE UP: THREE BEAMS, AND A LANE TO THE CORE", sc
    sc = Scene("alien_wastes")
    for k, x, y, turn, tear in ((0, 286, 236, 40, 62), (1, 690, 262, -28, 44)):  # the two floors it has lost
        h = Hull(480, 270)
        tower(h, 186, 6, 90, 12, (480, 540), there=(k,), notch=13)
        h.hole(0, 0, tear, 3 + k)
        at = sc.wreck(h, x, y, turn, .8, .55)
        for i, a in enumerate((80, 200, 320)):
            sc.fire(*at(*pol(480, 270, tear + 12, a + k * 50)), 13 - i * 2, i + k * 4)
    sc.ship(vertigo(90, 12, (480, 320), range(2, 6), (0, 1)), .6)
    sc.fire(286, 88, 13, 3)
    yield "TWO FLOORS GONE: WHAT IS LEFT TURNS FASTER", sc


# --- 8 Zenith --------------------------------------------------------------------------------------
RADIUS, RISE = 640, -378  # a disc so big that its middle lies this far above the screen


def fighter(h, x, y, turn=0, k=1.0):
    """One of its fighters, 30 px wide, nose toward +y."""
    with h.at(x, y, turn, k):
        z = h.level(0, 0) + 3
        for s in (-1, 1):
            h.face([(0, 9, z + 4), (0, -9, z + 4), (s * 15, -14, z), (s * 11, -2, z)], "crimson", .5 if s < 0 else -.4, 2, 5.6)
            h.add([(s * 14, -14), (s * 15.5, -14), (s * 12, 5), (s * 10.5, 5)], "gunmetal", 2, 1, z=z)
        h.add([(-3, -12), (3, -12), (4, 2), (0, 16), (-4, 2)], "obsidian", 5, 3, z=z + 2, tone=1.2)
        h.add(rect(-2, -14, 2, -11), "ember", 0, 1, "flat", z=z + 4)
        h.add([(-1.5, 3), (1.5, 3), (0, 9)], "ember", 0, 1, "flat", solid=False)


def flight(sc, paths, k=1.1):
    """Fighters in the air, each at the end of its path."""
    air = Hull(0, 0)
    for i, q in enumerate(paths):
        c = curve(q, 9)
        turn = bearing(c[-3], c[-1])
        for j, (x, y) in enumerate(c[:-1]):
            t = j / len(c)
            sc.puff(x, y, 3.4 * (1.7 - t), i * 9 + j, (70, 66, 82), .1 + .45 * t)
        with air.at(*c[-1], turn, k):
            sc.plume(*air.pt(0, -12), turn, 24, 4)
        fighter(air, *c[-1], turn, k)
    sc.ship(air)


def triple(h, x, y, turn=0, k=1.0, z=22, barrels=(1, 1, 1), hot=0, back=0):
    """A battleship's turret: three barrels in a thick house. hot: how far the barrels glow; back: how far they have recoiled."""
    with h.at(x, y, turn, k):
        h.add(ngon(0, 0, 60, 16, 11), "obsidian", 5, 4, z=z - 8)
        h.add(ngon(0, 0, 55, 16, 11), "gunmetal", 5, 4, z=z - 4)
        h.bolts(ngon(0, 0, 51, 16))
        for i, dx in enumerate((-22, 0, 22)):
            e = 140 - back if barrels[i] else 66 + i * 5
            h.add(rect(dx - 5.5, 16, dx + 5.5, e), "steel", 6, 5, "dome", z=z + 3, tone=-.4)
            if hot and barrels[i]:
                for q in range(6):
                    h.paint(rect(dx - 6, e - 14 - q * 9, dx + 6, e - 5 - q * 9), "crimson" if q < 5 * hot else None, 1.6 - q * .3)
            h.add(rect(dx - 9, 22 - back * .5, dx + 9, 56 - back * .5, 2), "gunmetal", 8, 6, "dome", z=z + 3)
            for q in (68, 78):
                h.add(rect(dx - 7, q - back, dx + 7, q + 4 - back), "gunmetal", 8, 4, "dome", z=z + 3)
            if barrels[i]:
                h.add(rect(dx - 8.5, e - 17, dx + 8.5, e, 2), "gunmetal", 9, 5, "dome", z=z + 3, tone=-.2)
                h.add(rect(dx - 3, e - 4, dx + 3, e), "ember" if hot else "obsidian", 0, 1, "flat", solid=False, tone=0 if hot else -2)
                h.muzzles.append(h.pt(dx, e + 6))
        h.add(rect(-68, -28, 68, -15, 3), "gunmetal", 10, 4, z=z)
        for s in (-1, 1):
            h.add(rect(s * 64 - 6, -31, s * 64 + 6, -12, 2), "steel", 12, 4, z=z)
            h.add(rect(s * 64 - 3, -13.5, s * 64 + 3, -12), "redglass", 0, 1, "flat", z=z + 8, tone=1)
        o = [(-36, -48), (36, -48), (54, -24), (52, 16), (34, 38), (-34, 38), (-52, 16), (-54, -24)]
        t = [(-27, -34), (27, -34), (38, -17), (37, 6), (25, 20), (-25, 20), (-37, 6), (-38, -17)]
        h.block(o, t, z + 4, z + 17, "steel", up=.3, lo=2.3, hi=5.5)
        for q in ((-37, 5, 37, 5), (-38, -17, 38, -17), (-13, -34, -13, 20), (13, -34, 13, 20)):
            h.groove([q[:2], q[2:]], 1.1)
        h.paint([(-9, -48), (9, -48), (7, -34), (7, 20), (9, 38), (-9, 38), (-7, 20), (-7, -34)], "crimson")
        for s in (-1, 1):
            h.add(disc(s * 25, -6, 6), "steel", 3, 2.5, "dome", solid=False, tone=0)
            h.vent(s * 22, -25.5, 13, 8)
            h.lamp(s * 25, 12, "ember", 1.3)
        h.lamp(0, -6, "ember", 3)


def shots(sc, muzzles, aim, flying=(), fire=True):
    """The barrels of one turret: their fire, and shells so many px on their way."""
    turn = bearing(muzzles[1], aim)
    a = math.radians(turn)
    for k, (x, y) in enumerate(muzzles):
        if fire:
            sc.flash(x, y, turn, 48 if k == 1 else 40)
        for d in flying:
            sc.shell(x - math.sin(a) * (d + k * 9), y + math.cos(a) * (d + k * 9), turn, 50)


def seg(h, r0, z0, r1, z1, a0, a1, metal, tone=0, gap=.1, **k):
    """A plate of the disc between two radii and two angles, z high at each radius."""
    h.face([(*pol(0, 0, r, a), z) for r, a, z in ((r0, a0 + gap, z0), (r1, a0 + gap, z1), (r1, a1 - gap, z1), (r0, a1 - gap, z0))], metal, tone, **k)


def steps(turn, step):
    """Angles all along the part on the screen, and their numbers, which turn with the disc."""
    for k in range(math.ceil((34 - turn) / step) - 1, math.ceil((146 - turn) / step)):
        yield turn + k * step, k


def runways(h, c, parked):
    """A side with three runways, four fighters on each."""
    for a in (c - 13, c, c + 13):
        h.add([pol(0, 0, 482, a - 5.4), pol(0, 0, 482, a + 5.4), pol(0, 0, 568, a + 5.2), pol(0, 0, 568, a - 5.2)], "obsidian", 0, 1, "flat", z=22, tone=-.3)
        with h.at(*pol(0, 0, 524, a), a - 90):
            for y in range(-38, 40, 14):
                h.add([(0, y + 7), (-8, y), (-3, y), (0, y + 3), (3, y), (8, y)], "ember", 0, 1, "flat", solid=False)
            for s in (-1, 1):
                h.windows((s * 17, -38), (s * 17, 40), 9, "ember", .7)
                for y in (-24, 14) if parked else ():
                    fighter(h, s * 33, y, s * 28, .9)


def big_guns(h, c, aim, there):
    """A side with two triple turrets and the command post between them."""
    for a, ok in ((c - 10.5, there), (c + 10.5, there)):
        x, y = pol(0, 0, 516, a)
        if ok:
            triple(h, x, y, bearing(h.pt(x, y), aim), .9, 26)
        else:
            h.add(ngon(x, y, 50, 16, 11), "obsidian", -8, 3, solid=False, tone=-2)
    with h.at(*pol(0, 0, 512, c), c - 90):
        h.block(rect(-22, -30, 22, 34, 6), rect(-14, -22, 14, 24, 5), 24, 40, "steel", up=.2)
        h.vent(0, -8, 20, 14, glow="ember")
        h.lamp(0, 14, "ember", 3)


def silos(h, c):
    """A side with eighteen silos, two missiles in each."""
    n = 0
    for r in (492, 524, 556):
        for d in (-16, -9.6, -3.2, 3.2, 9.6, 16):
            with h.at(*pol(0, 0, r, c + d), c + d - 90):
                h.add(rect(-21, -12, 21, 12, 3), "gunmetal", 3, 3, solid=False, tone=.3)
                if n in (1, 4, 6, 9, 11, 16):
                    h.add(rect(-16, -8, 16, 8), "obsidian", -5, 1, "flat", solid=False, tone=-2)
                    for x in (-8, 8):
                        h.add(disc(x, 0, 6), "ember", 0, 1, "flat", solid=False)
                        h.add(disc(x, 0, 4), "crimson", 4, 3, "dome", solid=False, tone=0)
                else:
                    h.groove([(0, -11), (0, 11)], 1.4)
                    h.paint(rect(-4, -10, 4, -7), "crimson")
            n += 1


def zenith(turn=0, aim=(480, 470), holes=(), guns=True, parked=True):
    """The part of the great disc that fits on the screen. turn: how far it has turned; its sides are 45 degrees each."""
    h = Hull(480, RISE)
    rng = random.Random(5)
    h.add(wedge(0, 0, 350, RADIUS - 2, 30, 150), "obsidian", 6, 5, z=0)
    # the rim: armour that slopes outwards, and a gallery of guns behind it
    for a, k in steps(turn, 3.75):
        seg(h, 616, 26, RADIUS, 8, a, a + 3.75, "crimson" if k % 6 in (2, 3) else "gunmetal", rng.choice((-.2, .1, .1, .4)), .14, lo=2.0, hi=5.6)
        seg(h, 606, 26, 616, 26, a, a + 3.75, "steel", 0, .14)
    h.add(wedge(0, 0, 574, 606, 30, 150), "obsidian", 0, 1, "flat", z=12, tone=-.6)
    for a, k in steps(turn, 3.75):
        x, y = pol(0, 0, 590, a + 1.9)
        if k % 2:
            h.add(disc(x, y, 14), "gunmetal", 2, 2, z=12)
            h.aimed(x, y, aim, r=10, metal="crimson")
        else:
            h.add(bar(pol(0, 0, 575, a + 1.9), pol(0, 0, 606, a + 1.9), 7), "gunmetal", 9, 3, z=12)
            h.lamp(x, y, "ember", 1.6)
    # the deck, with other weapons on every side
    for a, k in steps(turn, 7.5):
        seg(h, 472, 26, 574, 26, a, a + 7.5, "gunmetal", rng.choice((-.4, -.1, .1)), .06)
        h.panels(pol(0, 0, 474, a), pol(0, 0, 474, a + 7.5), pol(0, 0, 572, a + 7.5), pol(0, 0, 572, a), 3, 5, seed=k + 60)
    big_guns(h, 90 + turn, aim, guns)
    runways(h, 135 + turn, parked)
    silos(h, 45 + turn)
    for a in (67.5 + turn, 112.5 + turn):  # where one side ends and the next begins
        h.add(bar(pol(0, 0, 472, a), pol(0, 0, 606, a), 15), "obsidian", 0, 1, "flat", z=14, tone=-1)
        h.add(bar(pol(0, 0, 474, a), pol(0, 0, 604, a), 5), "ember", 0, 1, "flat", z=14)
        for r in (488, 522, 556, 592):
            with h.at(*pol(0, 0, r, a), a - 90):
                h.block(rect(-14, -7, 14, 7, 3), rect(-10, -3, 10, 3, 2), 22, 34, "steel", tone=.1)
    # the lit trench: its power runs round here
    h.add(wedge(0, 0, 452, 472, 30, 150), "obsidian", 0, 1, "flat", z=4, tone=-1)
    h.add(wedge(0, 0, 457, 467, 30, 150), "ember", 0, 1, "flat", z=5)
    for a, k in steps(turn, 1.25):
        h.add(bar(pol(0, 0, 452, a), pol(0, 0, 472, a), 3 if k % 6 else 8), "gunmetal", 0, 1, "flat", z=10 if k % 6 else 22)
    # the towers of the inner ring
    for a, k in steps(turn, 3.75):
        seg(h, 440, 40, 452, 22, a, a + 3.75, "steel", 0, .1)
        seg(h, 370, 40, 440, 40, a, a + 3.75, "gunmetal", -.8, .05)
    for a, k in steps(turn, 1.7):
        rng, r = random.Random(k), 376
        while r < 434:
            deep, w = rng.uniform(9, 20), rng.uniform(4, 6)
            if rng.random() < .82:
                with h.at(*pol(0, 0, r + deep / 2, a), a - 90):
                    h.add(rect(-w, -deep / 2, w, deep / 2), rng.choice(("gunmetal", "gunmetal", "steel", "obsidian")), rng.uniform(3, 14), 2, z=40, tone=rng.uniform(-.6, .8))
                    for _ in range(rng.randrange(4)):
                        x, y = rng.uniform(2 - w, w - 2), rng.uniform(2 - deep / 2, deep / 2 - 2)
                        h.add(rect(x - .6, y - .6, x + .6, y + .6), "ember", 0, 1, "flat", solid=False)
            r += deep + 2
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def heart(aim=(480, 470), at=(480, 150), holes=(), turn=0, h=None):
    """What drops out of the middle when the disc breaks up: the last ship."""
    h = h or Hull(*at)
    with h.at(0, 0, turn):
        for k in range(8):
            a = 22.5 + k * 45
            q = [pol(0, 0, 84, a - 15), pol(0, 0, 112, a - 9), pol(0, 0, 112, a + 9), pol(0, 0, 84, a + 15)]
            h.add(q, "obsidian", 5, 4, z=0)
            h.add(shrink(q, 4), "gunmetal", 5, 4, z=4)
            with h.at(0, 0, k * 45):  # a spoke, torn off, its end still glowing
                h.add([(-15, 70), (15, 70), (12, 120), (7, 134), (3, 123), (-3, 137), (-7, 126), (-12, 131)], "obsidian", 5, 4, z=0)
                h.add([(-11, 70), (11, 70), (8, 118), (4, 124), (0, 115), (-5, 126), (-9, 119)], "ember", 0, 1, "flat", z=5)
                for x in (-9, 0, 9):
                    h.add(rect(x - 3, 70, x + 3, 119 - abs(x)), "gunmetal", 4, 2, z=5)
                h.add(rect(-15, 92, 15, 101, 2), "steel", 5, 3, z=6)
        o, t = ngon(0, 0, 100, 8, 22.5), ngon(0, 0, 74, 8, 22.5)
        for k in range(8):
            j = (k + 1) % 8
            h.face([(*t[k], 30), (*o[k], 8), (*o[j], 8), (*t[j], 30)], "crimson" if k % 2 else "gunmetal", .1, 2.0, 5.6)
            h.panels(t[k], t[j], o[j], o[k], 3, 1, k, busy=0)
        h.add(t, "steel", 0, 1, "flat", z=30, tone=-1.2)
        h.add(ngon(0, 0, 68, 8, 22.5), "obsidian", 0, 1, "flat", z=20, tone=-1)
        for k in range(24):
            h.add(bar(pol(0, 0, 50, k * 15), pol(0, 0, 70, k * 15), 4), "gunmetal", 3, 1.5, z=22)
        h.add(disc(0, 0, 60), "ember", 0, 1, "flat", z=20)
        for k in range(16):
            h.add(bar(pol(0, 0, 46, k * 22.5), pol(0, 0, 66, k * 22.5), 5), "gunmetal", 4, 2, z=22)
        h.add(disc(0, 0, 50), "gunmetal", 9, 7, z=24)
        h.add(disc(0, 0, 36), "obsidian", 0, 1, "flat", z=22, tone=-1.5)
        for k in range(4):
            h.add(bar(pol(0, 0, 30, k * 90 + 45), pol(0, 0, 46, k * 90 + 45), 12, 16), "steel", 5, 4, z=30)
        h.add(disc(0, 0, 28), "ember", 1, 1, "flat", z=22)
        for x, y in ngon(0, 0, 97, 8, 22.5):
            h.add(ngon(x, y, 15, 8, 22), "obsidian", 3, 2, z=12)
            h.aimed(x, y, aim, r=10, metal="crimson")
    for x, y, r, seed in holes:
        h.hole(x, y, r, seed)
    return h


def zenith_fight():
    sc = Scene("alien_city")
    me = 452, 460
    h = zenith(0, me, ((120, 556, 10, 4), (-300, 478, 13, 7)))
    sc.ship(h, 1)
    shots(sc, h.muzzles[-6:-3], me)
    shots(sc, h.muzzles[-3:], me, (68,), False)
    flight(sc, [((190, 120), (150, 250), (196, 340), (276, 380)), ((120, 100), (60, 220), (86, 340), (150, 410)), ((90, 70), (24, 200), (30, 330), (62, 420)), ((214, 150), (214, 236), (290, 290), (360, 330))])
    air = Hull(0, 0)
    for i, q in enumerate((((736, 60), (730, 180), (690, 290), (610, 350)), ((790, 60), (800, 200), (764, 320), (690, 400)), ((822, 30), (880, 180), (862, 330), (786, 440)), ((700, 90), (670, 200), (620, 260), (560, 300)))):
        missile(air, *sc.trail(q, i * 20 + 3), 1.25)
    sc.ship(air)
    for i in range(11):
        sc.volley(pol(480, RISE, 632, 50 + i * 8), me, 3, 20 + i * 17 % 40, 66)
    sc.gun(456, 412, .06, 3, 38)
    sc.me(*me)
    return sc


def zenith_states():
    sc = Scene("alien_city")
    me = 470, 330
    h = zenith(-7, me, ((66, 520, 34, 3), (-30, 540, 22, 5), (20, 590, 26, 9), (120, 560, 17, 7), (160, 500, 20, 4), (60, 628, 24, 6), (-60, 486, 14, 8), (96, 466, 18, 2)), guns=False)
    sc.ship(h, 1)
    for x, y, r, k in ((546, 142, 42, 3), (462, 166, 29, 8), (500, 214, 24, 5), (618, 130, 21, 9)):
        sc.fire(x, y, r, k)
    for p in ((262, 170), (330, 206), (704, 178), (770, 144)):
        sc.volley(p, me, 4, 14, 44)
    for k in range(3):  # it turns
        sc.arc(480, RISE, 654 + k * 9, 70 + k * 6, 112 - k * 3, RGB[NM["ember"], 3], .5 - k * .12, 1.5)
    yield "IT TURNS, AND THE SIDE YOU BROKE COMES ROUND AGAIN", sc
    sc = Scene("alien_city")
    at = 480, 162
    whole = zenith(4, holes=((-150, 520, 26, 3), (150, 540, 24, 5), (-260, 470, 30, 8), (290, 480, 24, 4)), parked=False)
    for x0, to, turn in ((60, (222, 130), 24), (630, (752, 140), -20)):
        now = sc.wreck(whole.piece(rect(x0, 0, x0 + 270, 262)), *to, turn, .92, .55)
        for x, y, r in ((110, 90, 34), (200, 150, 27), (60, 60, 20)):
            sc.fire(*now(x0 + x, y), r, (x + x0) % 9)
    h = heart((480, 420), at, ((-70, 50, 12, 4),), 10)
    sc.ship(h, 1)
    sc.orb(*at, 27, "ember")
    for x, y in h.muzzles[::2]:
        a = math.degrees(math.atan2(y - at[1], x - at[0]))
        for k in range(4):
            sc.ball(*pol(*at, 134 + k * 26, a + k * 9.2))
    yield "THE DISC BREAKS UP, AND ITS HEART DROPS OUT TO FIGHT ON", sc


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
    across: int = 0  # a disc this wide, of which the screen shows only the front


BOSSES = {
    "solstice": Boss(
        "ocean", "A captive star in a ring of armour", "ivory gold gunmetal ember", solstice,
        ("the light of its star burns", "the ring turns, the shafts sweep", "8 twin turrets on the ring"),
        ("eight blocks of thick armour", "the ring turns damage away"),
        ("the magnets, under a lost block", "without them the star breaks out", "and melts its own ship"),
        ((262, 166, "spear"), (430, 46, "twin turret"), (480, 160, "the star"), (564, 46, "armoured block"), (697, 143, "fin")),
        ((396, 252, "its light gets out here"), (501, 246, "magnet"), (566, 292, "plated front"))),
    "amethyst": Boss(
        "earth", "Nine cut stones on one spine", "violet gunmetal steel magenta", amethyst,
        ("nine beams sweep down the screen", "the stones fly off and cage you", "8 twin turrets on the spine"),
        ("each stone shields the next one in", "so they fall from the outside in"),
        ("shoot a mount: the stone falls", "a broken stone cuts the next ones", "the great stone, once it is alone"),
        ((212, 76, "twin turret"), (283, 46, "engine"), (437, 58, "armour"), (480, 92, "the great stone"), (673, 75, "spine"), (712, 98, "outer stone")),
        ((218, 178, "muzzle"), (311, 174, "cut faces"), (480, 200, "slit of light"), (606, 131, "power line"))),
    "nightfall": Boss(
        "clouds", "A black wing full of silos", "obsidian crimson red", lambda: nightfall(range(8), (0, 1, 2)),
        ("16 missiles, wave after wave", "bombs on marked circles", "6 turrets behind trapdoors"),
        ("shut, it turns every shot away", "it opens only what it fires"),
        ("a silo while it is open", "its missile tears up the wing", "a broken silo can't shut again"),
        ((195, 95, "turret, out"), (290, 113, "silo, open"), (413, 78, "engine"), (480, 120, "bomb bay"), (636, 76, "turret, shut"), (740, 60, "fin")),
        ((300, 190, "warning light"), (480, 230, "visor"), (560, 205, "silo, shut"), (732, 122, "mirror-black armour"))),
    "gordian": Boss(
        "edge_of_space", "One endless band, tied in a knot", "steel gunmetal crimson red", gordian,
        ("12 gun cars race round the band", "corners open: its light makes a", "net of beams over the screen"),
        ("the light keeps its shield up", "cut, it finds another way round"),
        ("a gap: the cars run off the end", "cut at both ends, a loop falls", "its core, while the light is out"),
        ((231, 86, "gun car"), (430, 28, "engine"), (520, 56, "the light"), (648, 93, "one of 7 crossings"), (800, 34, "wing tip")),
        ((268, 288, "cap, opens for a beam"), (447, 296, "claw"), (480, 264, "the core"), (508, 303, "coils"), (640, 291, "armour plate"))),
    "phalanx": Boss(
        "space", "31 shields and one mind", "steel teal gold acid", phalanx,
        ("a ring round you, firing inwards", "a spear of ten shields rams you", "6 twin turrets"),
        ("shields move to where you aim", "coils give the rest a forcefield"),
        ("a shield shot away stays a gap", "bomb shields wreck the next ones", "a mast: a sixth of them go blind"),
        ((273, 108, "coil shield"), (332, 108, "bomb shield"), (406, 66, "mast"), (480, 108, "command ship"), (657, 160, "coil shield")),
        ((214, 210, "gun shield"), (303, 262, "gun shield"), (362, 262, "wall shield"), (598, 262, "wall shield"), (627, 212, "bomb shield"))),
    "cyclone": Boss(
        "alien_descent", "Two rotors on one hub", "steel gunmetal obsidian plasma", lambda: cyclone(eye=.45),
        ("its spin turns fire into spirals", "blades fly off and come back", "9 twin turrets on the blades"),
        ("blades sweep past the hub", "while it spins, the hub is shut"),
        ("hits against the spin brake it", "stopped, its eye opens for 4 s", "a lost blade makes it wobble"),
        ((350, 125, "rear blade"), (452, 68, "twin turret"), (480, 200, "eye, shut"), (548, 28, "front blade")),
        ((372, 244, "line of light"), (512, 244, "armoured hub"), (612, 300, "twin turret"))),
    "vertigo": Boss(
        "alien_wastes", "A twisted tower, seen from above", "glass gunmetal steel plasma", vertigo,
        ("spirals of shots, left and right", "3 beams when its floors line up", "15 small turrets aim at you"),
        ("its core is five floors deep", "a hole you shot turns away"),
        ("floor by floor, from outside in", "the lane, when the slots line up", "a lost side tower: less to dodge"),
        ((234, 95, "side tower"), (364, 104, "twin turret"), (431, 50, "engine"), (480, 135, "the core"), (560, 84, "lowest floor"), (655, 95, "arm")),
        ((406, 187, "slot"), (447, 236, "second floor"), (520, 236, "strip of light"))),
    "zenith": Boss(
        "alien_city", "The mothership, one side at a time", "gunmetal steel crimson ember", zenith,
        ("8 sides, 4 kinds of weapons", "triple turrets, fighters, silos", "a gallery of guns round the rim"),
        ("it turns a fresh side to you", "a rim of sloped armour"),
        ("what you break stays broken", "the lit trench behind the deck", "then its heart, a ship of its own"),
        ((195, 55, "runway"), (352, 62, "lit trench"), (481, 34, "inner towers"), (575, 124, "triple turret"), (734, 76, "silo, open")),
        ((201, 140, "gallery gun"), (268, 132, "the next side begins"), (480, 125, "command post"), (612, 232, "rim armour")), RADIUS * 2),
}
SHADOW = {"ocean": .6, "earth": 1, "clouds": .45, "alien_wastes": 1, "alien_city": 1}
BACK, GAP, WIDE = (10, 11, 18), 6, 1400
PANEL = (WIDE - GAP * 3) // 2  # a picture half as wide as the sheet
TALL = 374  # and how high it is in the picture of all eight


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


def sizes(im, x, y, w, hull, across, colour):
    """You, a normal enemy, the Crescent and this boss, all at a quarter of their size; across: far smaller, and the screen
    drawn over the part of the disc it shows."""
    d, row, k = ImageDraw.Draw(im), [], 14 if across else 4
    for n, f in (("you", "player"), ("hammer", "enemies/hammer"), ("crescent", "enemies/crescent")):
        row.append((n, Image.open(os.path.join(REPO, f, "sprite.png")).convert("RGBA").getchannel("A"), SLATE[:3]))
    ys, xs = np.nonzero(hull.s)
    whole = Image.fromarray(hull.s[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8) * 255)
    if across:
        whole = Image.new("L", (across, across))
        ImageDraw.Draw(whole).ellipse((0, 0, across - 1, across - 1), fill=255)
    row.append(("this one", whole, colour))
    row = [(n, m.resize((max(1, m.width // k), max(1, m.height // k)), Image.BOX), c) for n, m, c in row]
    gap, first = (w - sum(m.width for _, m, _ in row)) / 3, x - 2
    for n, m, c in row:
        top = y - m.height // 2 - (18 if m is row[3][1] and across else 0)
        im.paste(Image.new("RGB", m.size, c), (round(x), top), m.point(lambda v: 255 if v > 100 else 0))
        text(d, max(first, x + m.width / 2 - len(n) * 3), y + 52, n, MIST, 1)
        x += m.width + gap
    if across:  # the disc is the last one: its middle, then the screen
        x, top = x - gap - across / 2 / k, top + (across / 2 - RISE) / k
        d.rectangle((x - VW / 2 / k, top, x + VW / 2 / k, top + VH / k), outline=WHITE)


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
    if hull.over:
        sc = Scene()
        sc.c = c.copy()
        for f in hull.over:
            f(sc)
        on, c, glow = on | (sc.c != c).any(2), sc.c, glow + sc.light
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
    sizes(im, x, GAP + VH - 66, w, hull, b.across, accent)
    # two more moments
    for k, (t, sc) in enumerate(globals()[name + "_states"]()):
        u = GAP + k * (PANEL + GAP)
        im.paste(panel(picture(sc), 340), (u, y1))
        text(d, u + 2, y1 + 348, t, WHITE, 2)
    few(im).save(os.path.join(folder, "boss_max_%s.png" % name), optimize=True)
    # for the picture of all eight: the ship on its way in, and you
    sc = Scene(b.stage)
    sc.ship(hull, SHADOW.get(b.stage, 0))
    return name, panel(picture(sc), TALL).tobytes()


def overview(done, folder):
    """All eight ships at the game's size."""
    row = TALL + 42 + GAP  # 42: room for the name
    im = Image.new("RGB", (WIDE, GAP + row * 4), BACK)
    d = ImageDraw.Draw(im)
    for i, (name, raw) in enumerate(done):
        b = BOSSES[name]
        x, y = GAP + i % 2 * (PANEL + GAP), GAP + i // 2 * row
        im.paste(Image.frombytes("RGB", (PANEL, TALL), raw), (x, y))
        n = big(d, x + 2, y + TALL + 9, "%d %s" % (i + 1, name), tuple(int(v) for v in RGB[NM[b.metals.split()[-1]], 3]), 3)
        text(d, x + n + 14, y + TALL + 6, b.kind, WHITE, 2)
        text(d, x + n + 14, y + TALL + 24, b.stage.replace("_", " "), CYAN, 2)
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
