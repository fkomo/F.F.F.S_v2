"""Concept art of the eight bosses in docs/todo/bosses-max.md. Each is made of something no ship in the game is made of.
run: python tools/boss_max_sketches.py -> docs/todo/sketches/boss_concepts_max.png and boss_max_<name>.png
     python tools/boss_max_sketches.py veil eden out/ -> only those, into a folder of your own
Needs NumPy as well as Pillow. Everything is drawn at the game's true size (960x540), front = bottom; the grounds are
screenshots of the real stages without ships (docs/todo/sketches/ground_<stage>.png). Nothing here is used by the game."""
import functools
import math
import os
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from weapon_sketches import CYAN, MIST, REPO, SLATE, WHITE, YELLOW, Ship, a, big, hexc, text

SKETCHES = os.path.join(REPO, "docs", "todo", "sketches")
VW, VH = 960, 540  # the game's screen
F = np.float32
Y, X = (np.mgrid[0:VH, 0:VW] + 0.5).astype(F)  # pixel centres
SHOT = hexc("ff4d6d")


# --- painting ------------------------------------------------------------------------------------
def rgb(s):
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], F)


def ramp(s):
    """Colours from dark to bright, "0c0b12 3a3a4c ..."."""
    return np.array([rgb(c) for c in s.split()], F)


BAYER = np.tile((np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], F) + .5) / 16, (VH // 4, VW // 4))


def tone(v, colours, mix=1.0):
    """0..1 -> a colour of the ramp for every pixel. Neighbouring tones are dithered; mix 0 gives hard steps."""
    n = len(colours)
    return colours[np.clip(np.floor(v * n + (BAYER[:v.shape[0], :v.shape[1]] - .5) * mix), 0, n - 1).astype(int)]


def lerp(p, q, k):
    return p + (q - p) * k


def clamp(v, lo=0.0, hi=1.0):
    return np.clip(v, lo, hi)


def smooth(lo, hi, v):
    k = clamp((v - lo) / (hi - lo))
    return k * k * (3 - 2 * k)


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


def fbm(u, v, seed=0, octaves=4):
    out, k = 0.0, 0.5
    for i in range(octaves):
        out = out + noise(u * 2 ** i, v * 2 ** i, seed + i) * k
        k /= 2
    return out / (1 - k * 2)


def poly(points):
    """The pixels inside a polygon."""
    im = Image.new("1", (VW, VH))
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in points], fill=1)
    return np.array(im)


def curve(points, closed=False, n=16):
    """A smooth line (Catmull-Rom) through the points."""
    p = [np.array(q, float) for q in points]
    p = [p[-1]] + p + p[:2] if closed else [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for a0, a1, a2, a3 in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * a1 + (a2 - a0) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t * t + (3 * a1 - a0 - 3 * a2 + a3) * t ** 3))
    if not closed:
        out.append(p[-2])
    return np.array(out)


def grow(m, n=1):
    """The mask n px bigger all round."""
    for _ in range(n):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    return m


def shrink(m, n=1):
    return ~grow(~m, n)


def depth(m, n):
    """How many px (up to n) a pixel lies inside the mask."""
    d = np.zeros(m.shape, F)
    for _ in range(n):
        d += m
        m = shrink(m)
    return d


def shift(m, dx, dy):
    out = np.zeros_like(m)
    out[max(dy, 0):VH + min(dy, 0), max(dx, 0):VW + min(dx, 0)] = m[max(-dy, 0):VH - max(dy, 0), max(-dx, 0):VW - max(dx, 0)]
    return out


def blur(c, r):
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), F)


def around(x, y, r):
    """The part of the screen within r px of a point. It starts on a multiple of 4, so the dither pattern still fits."""
    x0, y0 = max(0, int(x - r)) // 4 * 4, max(0, int(y - r)) // 4 * 4
    return np.s_[y0:max(y0, min(VH, int(y + r) + 2)), x0:max(x0, min(VW, int(x + r) + 2))]


def bite(x, y, r, seed, rough=.45):
    """A ragged hole."""
    out, at = np.zeros((VH, VW), bool), around(x, y, r * (1 + rough / 2) + 1)
    dx, dy = X[at] - x, Y[at] - y
    n = noise(np.arctan2(dy, dx) * 8 / math.pi + 16, np.hypot(dx, dy) / 9, seed)
    out[at] = np.hypot(dx, dy) < r * (1 - rough / 2 + rough * n)
    return out


class Pic:
    """A layer the size of the screen: its colours and which pixels are there."""

    def __init__(self):
        self.c, self.m = np.zeros((VH, VW, 3), F), np.zeros((VH, VW), bool)
        self.night = np.zeros((VH, VW), bool)  # stays dark whatever glows round it

    def put(self, colour, where):
        self.c[where] = colour[where] if getattr(colour, "ndim", 1) == 3 else colour
        self.m |= where
        return self


class Scene:
    def __init__(self, stage):
        self.c = np.asarray(Image.open(os.path.join(SKETCHES, "ground_%s.png" % stage)).convert("RGB"), F).copy()
        self.light, self.night = np.zeros((VH, VW, 3), F), np.zeros((VH, VW), bool)
        self.jobs = []  # shots and the like: drawn last, over every ship

    def put(self, pic, alpha=1.0):
        self.c[pic.m] = lerp(self.c[pic.m], pic.c[pic.m], alpha)
        self.night = self.night & ~pic.m | pic.night

    def dim(self, where, k):
        """Darkens: a shadow, or where = 0..1 for a soft one."""
        self.c *= (1 - where.astype(F) * (1 - k))[..., None]

    def halo(self, where, colour, r, k=1.0):
        """Light around the pixels of a mask, under whatever is put next."""
        self.c += blur(where.astype(F) * 255, r)[..., None] / 255 * np.asarray(colour, F)[:3] * k

    def glow(self, where, colour, r, k=1.0):
        """The same over everything."""
        self.light += blur(where.astype(F) * 255, r)[..., None] / 255 * np.asarray(colour, F)[:3] * k

    def shadow(self, mask, far):
        """The ship's shadow on the ground, as in the game: smaller, down and to the right."""
        ys, xs = np.nonzero(mask)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        sx = ((X - cx - 26 * far) / .6 + cx).astype(int).clip(0, VW - 1)
        sy = ((Y - cy - 44 * far) / .6 + cy).astype(int).clip(0, VH - 1)
        self.dim(mask[sy, sx], 1 - 105 / 255)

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
                dot(fd, x, y, k * 2, a(SHOT, 70))
                dot(sd, x, y, k + 1, hexc("3a0a18"))
                dot(sd, x, y, k, SHOT)
                dot(sd, x, y, k * .45, WHITE)
            elif kind == "round":
                dx, dy = math.sin(k), -math.cos(k)
                fd.line((x, y, x + dx * 13, y + dy * 13), fill=a(YELLOW, 235), width=2)
            else:
                s = Ship("player", (x, y), 1.0, player=True).img
                solid.alpha_composite(s, (round(x - s.width / 2), round(y - s.height / 2)))
                if k:
                    fd.ellipse((x - 41, y - 41, x + 41, y + 41), outline=a(CYAN, 90))
        c = self.c
        s = np.asarray(solid, F)
        c = lerp(c, s[..., :3], s[..., 3:] / 255)
        g = np.asarray(fx, F)
        g = g[..., :3] * g[..., 3:] / 255
        return np.clip(c + self.light * ~self.night[..., None] + g + blur(g, 4), 0, 255)


# --- 1 Rosette: stained glass --------------------------------------------------------------------
GLASS = {
    "amber": ramp("2a1004 5c2a08 a05a10 e09a20 ffc94a fff0b0"), "ruby": ramp("1e030c 4c0814 8c1224 d02436 ff5a50 ffc0a8"),
    "violet": ramp("14062e 321062 5c249c 9048d8 c088ff ecd0ff"),
    "cobalt": ramp("040a26 0a1c56 143c9c 2468dc 5aa4ff c4e8ff"), "aqua": ramp("04202a 08485c 107c94 24b8cc 70ecf0 dcfffc")}
LEAD = ramp("08080e 14141e 2a2a38 50506a 9090ac")


class Window:
    """Its panes: a number for every pixel and a colour for every number. Later panes lie over earlier ones."""

    def __init__(self, cx, cy):
        self.id, self.col = np.zeros((VH, VW), int), [""]
        self.bar, self.n = np.zeros((VH, VW), int), 0  # what the thick bars go round
        self.dx, self.dy = X - cx, Y - cy
        self.r, self.a = np.hypot(self.dx, self.dy), np.arctan2(self.dy, self.dx)
        self.rose()

    def pane(self, where, col):
        self.col.append(col)
        self.id[where] = len(self.col) - 1
        self.bar[where] = self.n

    def ring(self, n, turn, lo, hi, cols, arch=0.0):
        """n panes round the middle; arch px of them make a pointed top."""
        for k in range(n):
            q = (self.a - math.tau * (k + turn) / n + math.pi) % math.tau - math.pi
            top = hi - arch * (np.abs(q) * n / math.pi) ** 1.4
            self.pane((np.abs(q) <= math.pi / n + .001) & (self.r >= lo) & (self.r < top), cols[k % len(cols)])

    def discs(self, n, turn, at, r, cols):
        for k in range(n):
            q = math.tau * (k + turn) / n
            self.pane(np.hypot(self.dx - math.cos(q) * at, self.dy - math.sin(q) * at) < r, cols[k % len(cols)])

    def rose(self):
        for k in range(24):  # the rays: long ones for wings, three at the front, spikes all round
            self.n = k + 1
            q = math.tau * k / 24
            side = abs(math.cos(q + (.12 if math.cos(q) < 0 else -.12)))  # the wings lean back a little
            front = max(0, math.sin(q) - .95) / .05
            L = 134 + 150 * max(0, (side - .66) / .34) ** .8 + 48 * front
            s, t = self.dx * math.cos(q) + self.dy * math.sin(q), -self.dx * math.sin(q) + self.dy * math.cos(q)
            s1 = 112 + (L - 112) * .42
            full = math.tan(math.pi / 24)
            w = np.where(s < s1, s * full, s1 * full * (1 - clamp((s - s1) / (L - s1)) ** 1.6))
            ray = (s > 100) & (s < L) & (np.abs(t) <= w + .5)
            run = (s + np.abs(t) * .9 - 112) / (L - 112)
            if L > 175:
                for at, col in zip((0, .17, .4, .62, .84) if k % 2 else (0, .24, .5, .74), ("amber", "ruby", "violet", "cobalt", "aqua")):
                    self.pane(ray & (run >= at), col)
                at = 112 + (L - 112) * (.29 if k % 2 else .37)
                self.pane(np.hypot(s - at, t) < at * full * .42, "amber")
            else:
                self.pane(ray, "ruby" if k % 2 else "cobalt")
                self.pane(ray & (run > .5), "cobalt" if front else "amber")
            self.pane((s > L - 9) & (s < L + 11) & (np.abs(t) < (L + 11 - s) * .13), "lead")  # its point
        self.n = 30
        self.pane(self.r < 118, "lead")
        self.ring(48, 0, 107.5, 114.5, ("amber", "amber", "ruby"))
        self.n = 31
        self.ring(16, .5, 77, 104.5, ("cobalt",))
        self.discs(16, .5, 91, 12, ("ruby",))
        self.discs(16, .5, 91, 5.5, ("amber",))
        self.n = 32
        self.ring(16, 0, 45, 77, ("ruby",))
        self.ring(16, 0, 45, 76, ("cobalt", "violet"), 19)
        self.n = 33
        self.ring(8, 0, 20, 45, ("cobalt",))
        self.ring(8, 0, 20, 44, ("amber",), 13)
        self.pane(self.r < 21, "lead")

    def paint(self, broken=(), lit=(), gone=None, seed=1):
        """-> the picture, its light (what shines through) and which pixels are open."""
        rng = np.random.default_rng(seed)
        here = self.id > 0
        lead = np.zeros((VH, VW), bool)
        for dx, dy in ((1, 0), (0, 1)):
            lead |= (self.id != shift(self.id, dx, dy)) | grow(self.bar != shift(self.bar, dx, dy))
        lead &= here
        lead |= here & ~shrink(here, 2) | here & (np.array(self.col)[self.id] == "lead")
        glass = here & ~lead
        inside = depth(glass, 7)
        open_ = np.isin(self.id, list(broken)) & glass
        # splinters left in the frame of a broken pane
        open_ &= ~((noise(X / 5, Y / 5, 40 + seed) > .62) & (inside < 5))
        if gone is not None:
            open_ |= gone & here
            lead &= ~gone
        glass &= ~open_
        each = rng.random(len(self.col))[self.id]
        glare = np.isin(self.id, list(lit))
        q = each * 40  # every pane is cut from another sheet: its streaks run another way
        streak = fbm((X * np.cos(q) + Y * np.sin(q)) / 17 + q, (Y * np.cos(q) - X * np.sin(q)) / 4 + q, 6, 3) - .5
        v = .08 + .3 * np.exp(-(self.r / 110) ** 2) + .2 * each + .34 * streak + .5 * (1 - np.exp(-inside / 3.2)) + .28 * glare
        p, light = Pic(), np.zeros((VH, VW, 3), F)
        names = np.array(self.col)[self.id]
        for name, tones in GLASS.items():
            w = glass & (names == name)
            p.put(tone(clamp(v, 0, .999), tones, .9), w)
            light[w] = tones[3 if name not in ("cobalt", "violet") else 4]
        for k in range(1, len(self.col)):  # a glint in the upper left of many panes
            ys, xs = np.nonzero((self.id == k) & glass & (inside > 2))
            if len(xs) > 24 and rng.random() < .75:
                i = np.argmin(xs + ys + (xs - ys) ** 2 * .004)
                x, y = xs[i], ys[i]
                for j in range(3 if len(xs) > 70 else 2):
                    if glass[y - j, x + j]:
                        p.c[y - j, x + j] = 255
        p.put(LEAD[1], lead)
        p.put(LEAD[3], lead & ~shift(here & (glass | lead), 1, 1) | lead & shift(glass, 1, 1) & ~shift(lead, 1, 1) & (each > .3))
        p.put(LEAD[0], lead & shift(glass, -1, -1))
        big_ = lead & (np.abs(self.r - 111) < 7)
        p.put(tone(clamp(.62 - (self.dx + self.dy) / 300), LEAD), big_)
        # the lamp in the middle: white-hot, with a slit
        p.put(tone(clamp(1.35 - self.r / 18), ramp("8a4a10 ffb83c ffe890 fffbe4 ffffff")), self.r < 17.5)
        return p, light, open_


def pupil(p, x, y, h=9, w=3.2, col="180408"):
    """The slit every one of them looks at you with."""
    m = (np.abs(X - x) < w * (1 - ((Y - y) / h) ** 2)) & (np.abs(Y - y) < h)
    p.put(rgb(col), m)
    p.night |= m


def chips(sc, n, at, size, colours, seed=8):
    """Splinters: n small triangles where at(rng) puts them."""
    rng = random.Random(seed)
    im = Image.fromarray(np.clip(sc.c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for _ in range(n):
        (x, y), z = at(rng), rng.uniform(*size)
        d.polygon([(x + rng.uniform(-z, z), y + rng.uniform(-z, z)) for _ in range(3)], fill=tuple(int(v) for v in rng.choice(colours)))
    sc.c = np.asarray(im, F).copy()


def rosette_on(sc, cx, cy, hurt=1, aim=None):
    """aim: which way (degrees) the lamp looks: the panes there light up."""
    win = Window(cx, cy)
    rng = np.random.default_rng(3)
    ids = np.arange(1, len(win.col))
    ys, xs, of = *np.nonzero(win.id), win.id[win.id > 0]
    size = np.maximum(np.bincount(of, minlength=len(win.col)), 1)
    mx, my = np.bincount(of, xs - cx, len(win.col)) / size, np.bincount(of, ys - cy, len(win.col)) / size
    lit = [k for k in ids if aim is not None and abs(math.degrees(math.atan2(my[k], mx[k])) - aim) < 7 and my[k] > 60]
    luck = rng.random(len(win.col))
    gone, broken = None, []
    if hurt == 1:
        gone = bite(cx + 272, cy + 6, 38, 3) | bite(cx + 206, cy - 62, 22, 5)
        broken = [k for k in ids if k not in lit and (mx[k] > 118 and luck[k] < .55 or mx[k] > 40 and luck[k] < .14)]
    elif hurt == 2:
        gone = bite(cx + 262, cy + 6, 74, 3) | bite(cx + 196, cy - 82, 50, 5) | bite(cx - 250, cy - 50, 56, 6) | bite(cx - 200, cy + 96, 40, 7) | bite(cx + 90, cy + 120, 30, 8)
        broken = [k for k in ids if luck[k] < .86]
    p, light, open_ = win.paint(broken, lit, gone)
    pupil(p, cx + (-1 if aim else 0), cy + (4 if aim else 0), 11, 3.6)
    # what falls through it on the sea: bigger than itself, and it sways with the waves
    k = 1.66
    sway = (fbm(X / 24, Y / 6, 31, 3) - .5) * 30
    sx = ((X - cx - 6 + sway) / k + cx).astype(int).clip(0, VW - 1)
    sy = ((Y - cy - 70 + sway * .3) / k + cy).astype(int).clip(0, VH - 1)
    fall = light * 1.15 + open_[..., None] * rgb("fff4d8")
    fall[win.r < 18] = rgb("fff4d8")
    fall = blur(fall[sy, sx], 2)
    crest = (sc.c.sum(2) / 330)[..., None]
    sc.c += fall * (.08 + .56 * crest) * smooth(600, 220, np.hypot(X - cx, (Y - cy - 60) * 1.3))[..., None]
    return win, p, light, open_


def rosette_put(sc, win, p, light, open_):
    sc.halo(p.m & ~open_, (255, 170, 120), 16, .3)
    sc.put(p)
    sc.light += blur(light, 5) * .16
    sc.glow(win.r < 17, (255, 220, 150), 14, .8)


def rosette():
    sc = Scene("ocean")
    cx, cy = 480, 164
    parts = rosette_on(sc, cx, cy, 1, 101)
    # the pane it looks through lights up and burns
    top = cy + 116
    lean = np.abs(X - (cx - 24 - (Y - top) * .19))
    for w, col, al in ((17, "a01028", .5), (12, "f0304a", .85), (6, "ff9a8a", .95), (2.5, "fff4ec", 1)):
        on = (lean < w) & (Y > top)
        sc.c[on] = lerp(sc.c[on], rgb(col), al)
    sc.glow((lean < 14) & (Y > top), (255, 50, 70), 12, .5)
    rosette_put(sc, *parts)
    chips(sc, 64, lambda r: (cx + r.uniform(130, 330), cy + r.gauss(24, 76)), (2, 6), [GLASS[g][k] for g in ("ruby", "amber", "cobalt", "violet", "aqua") for k in (3, 4, 5)])
    sc.me(290, 462)
    sc.gun(300, 420, .5, 7)
    return sc


def rosette_states():
    out = []
    for t, hurt in (("WHOLE", 0), ("AT THE END: LEAD ROUND A WHITE LAMP", 2)):
        sc = Scene("ocean")
        rosette_put(sc, *rosette_on(sc, 480, 164, hurt))
        if hurt:
            chips(sc, 90, lambda r: (480 + r.uniform(-300, 300), 164 + r.gauss(30, 80)), (2, 5), [GLASS[g][k] for g in ("ruby", "amber", "cobalt", "violet") for k in (2, 3, 4)])
        out.append((t, sc))
    return out


# --- 2 Dazzle: black and white stripes -----------------------------------------------------------
DV = dict(N=(0, 132), A=(34, 76), B=(82, 122), C=(108, 62), D=(188, 96), E=(212, 38), T=(286, 58), U=(258, -30), V=(190, -34), W=(204, -104),
          Q=(112, -66), R=(64, -132), S=(0, -84), a=(0, 48), b=(50, 24), c=(0, -34), d=(54, -46), e=(118, 2), g=(198, 2))
FACETS = (  # corners, kind of stripes, their direction (degrees), width of a pair, how light the face is
    ("NAba", "bend", 62, 13, .95), ("ABCb", "line", 118, 15, .8), ("bCed", "bend", 20, 14, 1.0), ("CDEe", "line", 74, 17, .9),
    ("eEg", "line", 150, 12, .74), ("gETU", "fan", 0, 15, 1.0), ("gUV", "line", 40, 11, .86), ("egVWQ", "line", 104, 16, .78),
    ("deQR", "bend", 160, 15, .92), ("cdRS", "line", 50, 13, .72), ("abdc", "line", 0, 10, 1.0))
HOT = ramp("2a0208 5c0610 94101a cc1824 f43a34 ff8a68 ffe0b8")
PAPER = rgb("f6f1e8")


def stripes(kind, x, y, deg, wide, flow):
    """0 or 1 for points of a face."""
    q = math.radians(deg)
    u, v = x * math.cos(q) + y * math.sin(q), y * math.cos(q) - x * math.sin(q)
    if kind == "bend":
        u = u + v * v * .012
    elif kind == "fan":
        u = np.arctan2(y - 20, x - 176) * 46
    return ((u / wide + flow) % 1 < .5).astype(F)


def dazzle_at(cx, cy, hurt=0, flow=0.0, dash=0, spin=0.0):
    """-> its picture, and where the red inside shows. dash -1 or 1: every face shows the way it will go."""
    p = Pic()
    dx, dy = X - cx, Y - cy
    sub = [(i / 3 + 1 / 6 - .5, j / 3 + 1 / 6 - .5) for i in range(3) for j in range(3)]
    for side in (1, -1):
        for n, (names, kind, deg, wide, lit) in enumerate(FACETS):
            m = poly([(cx + side * DV[k][0], cy + DV[k][1]) for k in names])
            m |= grow(m) & (np.abs(dx) < 190) & (dx * side > 0) & poly([(cx + side * DV[k][0], cy + DV[k][1]) for k in "NABCDETUVWQRS"])
            x, y = dx[m] * side, dy[m]
            if dash:
                v = sum((((dx[m] + i) * dash + np.abs(dy[m] + j - 8) * .9) / 44 % 1 < .5).astype(F) for i, j in sub) / 9
            else:
                v = sum(stripes(kind, x + i, y + j, deg, wide, flow * (1 + n % 3)) for i, j in sub) / 9
                v = v if side > 0 else 1 - v  # one half is the negative of the other
            v = np.round(v * 4) / 4
            light = lit if side > 0 else 1.7 - lit
            p.c[m] = lerp(rgb("0a0a10") + 16 * (light - .7), PAPER * light, v[:, None])
            p.m |= m
        # the spinning discs
        ox, oy = cx + side * 152, cy + 16
        r = np.hypot(X - ox, Y - oy)
        for lim, col in ((50, "0a0a10"), (48, "f6f1e8")):
            p.put(rgb(col) if side > 0 else rgb("f6f1e8" if col[0] == "0" else "0a0a10"), r < lim)
        m = r < 46
        v = sum(((np.arctan2(Y[m] + j - oy, (X[m] + i - ox) * side) / math.tau * 3 + np.hypot(X[m] + i - ox, Y[m] + j - oy) / 21 + spin) % 1 < .5).astype(F) for i, j in sub) / 9
        v = np.round((v if side > 0 else 1 - v) * 4) / 4
        p.c[m] = lerp(rgb("0a0a10"), PAPER, v[:, None])
    # the eye
    r = np.hypot(dx, dy - 8)
    m = r < 40
    v = ((r[m] / 11.5 + .1) % 1 < .5).astype(F)
    p.c[m] = lerp(rgb("0a0a10"), PAPER, np.where(dx[m] > 0, v, 1 - v)[:, None])
    p.put(rgb("0a0a10"), (r >= 40) & (r < 42))
    p.put(tone(clamp(1 - r / 13), HOT[2:]), r < 11)
    pupil(p, cx, cy + 8, 9, 2.6)
    red = np.zeros((VH, VW), bool)
    for group in DAZZLE_HITS[:hurt]:
        for x, y, r, n in group:
            red |= bite(cx + x, cy + y, r, n, .7) & p.m
    # under the paint it is a red-hot frame; the ribs hold longest
    ax = np.abs(dx)
    far = [np.abs((q + 9) % 18 - 9) for q in (ax * .82 + dy * .57, dy * .82 - ax * .57)]
    rib = (far[0] < 2) | (far[1] < 2)
    core = (far[0] < 1) | (far[1] < 1)
    node = (far[0] < 3) & (far[1] < 3)
    for group in DAZZLE_HITS[:hurt]:
        for x, y, r, n in group:
            hole = bite(cx + x + 2, cy + y + 1, r * .84, n + 50, .8) & ~rib & ~node | bite(cx + x + 3, cy + y + 1, r * .5, n + 70, .9)
            red &= ~hole
            p.m &= ~hole
    p.put(tone(clamp(.2 + .3 * (fbm(X / 9, Y / 9, 3, 3) - .5)), HOT), red)
    p.put(HOT[3], red & rib)
    p.put(HOT[4], red & core)
    p.put(HOT[5], red & node)
    out = p.m & ~shrink(p.m)
    p.put(rgb("0a0a10"), out & ~red)
    return p, red


DAZZLE_HITS = ((204, -22, 46, 1), (246, 26, 27, 2), (156, -62, 24, 3), (100, 88, 22, 4), (226, 64, 18, 8), (60, -92, 14, 5), (-96, -50, 13, 6), (-214, 30, 16, 7)), \
              ((228, 0, 76, 11), (112, 50, 44, 12), (112, -72, 48, 13), (-216, -44, 62, 14), (-112, 72, 46, 15), (32, -76, 30, 16), (-70, -76, 40, 17), (-250, 40, 40, 18),
               (40, 88, 24, 19), (-44, 62, 20, 20), (160, -14, 26, 21), (-170, 60, 26, 22))


def dazzle():
    sc = Scene("earth")
    cx, cy = 480, 160
    p, red = dazzle_at(cx, cy, 1, .2, spin=.3)
    sc.shadow(p.m, 1)
    sc.put(p)
    sc.glow(red, (255, 60, 40), 9, .7)

    def fly(r):  # paint comes off like confetti
        q, far = r.uniform(-.6, 1.9), 30 + abs(r.gauss(0, 60))
        return cx + 206 + math.cos(q) * far, cy - 6 + math.sin(q) * far

    chips(sc, 90, fly, (1.5, 5), [PAPER, (10, 10, 16), PAPER, (10, 10, 16), (228, 40, 40)], 5)
    for ring in range(3):
        r = 74 + ring * 66
        for k in range(18):
            q = math.tau * (k + ring * .5) / 18
            x, y = cx - 152 + math.cos(q) * r, cy + 16 + math.sin(q) * r
            if y > cy + 60 or x < 190:
                sc.ball(x, y)
    sc.me(612, 456)
    sc.gun(616, 416, .14, 6)
    return sc


def dazzle_states():
    out = []
    for t, hurt, dash in (("ALL STRIPES ONE WAY: IT DASHES", 0, -1), ("AT THE END: A RED-HOT FRAME", 2, 0)):
        sc = Scene("earth")
        p, red = dazzle_at(480, 164, hurt, .2, dash, .5)
        sc.shadow(p.m, 1)
        sc.put(p)
        sc.glow(red, (255, 60, 40), 9, .7)
        out.append((t, sc))
    return out


# --- 3 Glyph: a letter in black ink ----------------------------------------------------------------
INKS = ramp("050509 0d0d15 191924 2a2a3a 44445a 74748e b8b8cc")


class Ink:
    """Brush strokes: black, wet and shining where the brush was full, streaky where it ran dry."""

    def __init__(self):
        self.p, self.wash = Pic(), np.zeros((VH, VW), F)

    def stroke(self, points, width, dry=(0, 0), seed=1, upto=1.0):
        """A brush drawn through the points. width: half of it, along the way; dry: 0 full of ink, 1 empty."""
        q = curve(points, n=24)
        step = np.hypot(*np.diff(q, axis=0).T)
        at = np.concatenate([[0], np.cumsum(step)])
        L = at[-1]
        s = np.arange(0, L * upto, 2.0)
        c = np.stack([np.interp(s, at, q[:, k]) for k in (0, 1)], 1)
        tan = np.gradient(c, axis=0)
        tan /= np.hypot(*tan.T)[:, None] + 1e-6
        pad = max(width) * 1.7 + 8
        x0, y0 = np.maximum((c.min(0) - pad).astype(int), 0)
        x1, y1 = np.minimum((c.max(0) + pad).astype(int), (VW, VH))
        if x1 <= x0 or y1 <= y0:
            return self
        bx, by = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
        near, best = np.zeros(bx.shape, int), np.full(bx.shape, 1e9, F)
        for k in range(len(c)):
            d = (bx - c[k, 0]) ** 2 + (by - c[k, 1]) ** 2
            m = d < best
            best[m], near[m] = d[m], k
        ox, oy = bx - c[near, 0], by - c[near, 1]
        tx, ty = tan[near, 0], tan[near, 1]
        along = ox * tx + oy * ty
        u, v = s[near] + along, oy * tx - ox * ty
        k = clamp(u / L)
        w = np.interp(k, np.linspace(0, 1, len(width)), width)
        d = np.interp(k, np.linspace(0, 1, len(dry)), dry)
        n = lambda a, b, i: noise(a + 100, b + 100, seed * 7 + i)
        edge = w * (.9 + .2 * n(u / 34, np.sign(v) * 3, 0)) + (n(u / 8, np.sign(v) * 9, 6) - .5) * 2.2 + (n(u / 2.5, np.sign(v) * 5, 1) - .5) * 1.4
        hair = .72 * n(v / 1.5, u / 90, 2) + .28 * n(v / .9, u / 26, 3)
        # pressed down round at the start; at the end the hairs lift off one by one
        first, last = near == 0, near == len(c) - 1
        lift_off = (n(v / 1.8, 0 * u, 4) - .25) * 46 * d
        cap = np.where(first, np.hypot(np.minimum(along, 0) * 1.15, v), np.where(last, np.hypot(np.maximum(along + lift_off, 0) * 1.1, v), np.abs(v)))
        body = (cap < edge) & (hair > d * .92 - .1 + .12 * (np.abs(v) / (w + .1)) * d)
        # light from the upper left on ink that is still wet
        lift = (v / (w + .1)) * (ty * .62 - tx * .78)
        wet = clamp(1 - d * 1.8)
        tone_ = .1 + .12 * hair + .1 * d
        shine = np.exp(-((lift - .56) / .13) ** 2) * wet * smooth(.35, .6, n(u / 22, 0 * u, 5))
        tone_ = tone_ + shine * .8 + .16 * np.exp(-((lift - .5) / .34) ** 2) * wet
        box = np.s_[y0:y1, x0:x1]
        col = tone(clamp(tone_, 0, .999), INKS, .7)
        self.p.c[box][body] = col[body]
        self.p.m[box] |= body
        run = clamp(1.6 - np.maximum(cap, np.hypot(np.maximum(along, 0) * last, v)) / (w + 1))
        self.wash[box] = np.maximum(self.wash[box], run * (1 - .5 * d))
        return self

    def blot(self, x, y, r, seed=1, splash=0):
        """A drop that fell: a ragged round, with smaller ones round it."""
        rng = random.Random(seed)
        at = around(x, y, r * 1.7 + 3)
        dx, dy = X[at] - x, Y[at] - y
        d = np.hypot(dx, dy)
        m = d < r * (.82 + .36 * noise(np.arctan2(dy, dx) * 3 + 20, d * 0, seed))
        v = .12 + .75 * np.exp(-(np.hypot(dx + r * .34, dy + r * .4) / (r * .22 + .4)) ** 2)
        self.p.c[at][m] = tone(clamp(v, 0, .999), INKS, .6)[m]
        self.p.m[at] |= m
        self.wash[at] = np.maximum(self.wash[at], clamp(1.7 - d / (r + 1)))
        for _ in range(splash):
            q, far = rng.uniform(0, math.tau), r * rng.uniform(1.2, 3.2)
            self.blot(x + math.cos(q) * far, y + math.sin(q) * far, rng.uniform(.8, max(1, r * .22)), rng.randrange(999))
        return self

    def on(self, sc, seed=5):
        """Puts it on the picture, with the grey it runs into the paper."""
        edge = fbm(X / 7, Y / 7, seed, 3) * .55 + BAYER * .45
        for lim, k in ((.46, .2), (.86, .34)):
            sc.dim((self.wash * 1.25 - .28 > edge * lim / .46 * .62) & ~self.p.m, 1 - k)
        sc.put(self.p)


def seal(p, x, y, r=23, seed=3):
    """The red stamp: its critical part."""
    dx, dy = X - x, Y - y
    worn = fbm(X / 4, Y / 4, seed, 2)
    box = np.maximum(np.abs(dx), np.abs(dy))
    m = (box < r + (noise(X / 3, Y / 3, seed) - .5) * 3) & (np.abs(dx) + np.abs(dy) < r * 1.86)
    p.put(rgb("7c0a18"), m)
    p.put(tone(clamp(.55 + (worn - .5) * 1.3 - (dx + dy) / r * .12), ramp("8c0c1c b01226 d41c30 f03444 ff6a60")), shift(m, -1, -1) & m)
    cut = (box > r - 7) & (box < r - 4.4)
    lens = np.hypot(np.abs(dx), np.abs(dy) + 7)  # an eye: two arcs that meet
    cut |= (np.abs(lens - 14) < 1.3) & (np.abs(dx) < 12)
    p.put(rgb("fff2e4"), cut & m & (worn > .3) | (np.abs(dx) < 2.6 * (1 - (dy / 7) ** 2)) & (np.abs(dy) < 7))


def arc(x, y, rx, ry, a0, a1, n=14):
    return tuple((x + math.cos(math.radians(a0 + (a1 - a0) * k / n)) * rx, y + math.sin(math.radians(a0 + (a1 - a0) * k / n)) * ry) for k in range(n + 1))


LETTER = {  # its strokes: points, half width along the way, dryness along the way
    "ring": (arc(0, 4, 92, 84, 118, 436), (17, 20, 18, 16, 13, 10, 7), (0, 0, .1, .3, .55, .8, .95)),
    "left": (((-74, -40), (-118, -70), (-182, -76), (-244, -40), (-278, 22), (-268, 74)), (5, 15, 19, 14, 9, 1), (0, 0, 0, .2, .3, .2)),
    "right": (((76, -44), (128, -84), (196, -92), (256, -58), (290, 4)), (6, 17, 18, 12, 3), (0, 0, .15, .55, .9)),
    "spine": (((-6, -152), (6, -128), (2, -92), (-3, -40), (0, 30), (-1, 96), (6, 156)), (5, 12, 9, 8, 9, 8, .6), (0, 0, .2, .2, 0, 0, 0)),
    "dash": (((-66, -112), (-20, -120), (34, -120), (72, -134)), (9, 7, 8, 1.5), (0, .1, .3, .8)),
    "comma": (((-168, 2), (-178, 26), (-196, 52)), (3, 10, .8), (0, 0, 0)),
    "drop": (((170, -4), (186, 22), (196, 58)), (2, 11, .8), (0, 0, .2))}


def glyph_at(cx, cy, hurt=0, letter=None, drips=True):
    k = Ink()
    rng = random.Random(6)
    for n, (name, (pts, w, d)) in enumerate((letter or LETTER).items()):
        if hurt == 2 and name in ("left", "drop", "dash"):  # a stroke that is gone: only the drops of it
            for x, y in curve(pts, n=5):
                if rng.random() < .8:
                    k.blot(cx + x + rng.gauss(0, 8), cy + y + rng.uniform(0, 44), rng.uniform(1.2, 6.5), rng.randrange(999), rng.randrange(3))
            continue
        k.stroke([(cx + x, cy + y) for x, y in pts], w, d, n + 2)
    for x, y, r, n in GLYPH_HITS[:(0, 7, 99)[hurt]]:
        gone = bite(cx + x, cy + y, r, n, .9)
        k.p.m &= ~gone
        k.wash *= np.where(gone, .72, 1)
        for _ in range(int(r / 2.4)):  # what comes off is ink again
            q = rng.uniform(0, math.tau)
            k.blot(cx + x + math.cos(q) * r * rng.uniform(.6, 2.2), cy + y + math.sin(q) * r * rng.uniform(.5, 1.6), rng.uniform(1, 4.5), rng.randrange(999))
    if drips:
        for x, y, L, r in ((-196, -58, 46, 3), (-182, -56, 20, 2), (-86, 50, 34, 3), (-74, 66, 60, 3.6), (-240, -26, 26, 2), (-20, -112, 18, 2), (142, -66, 30, 2.6), (0, 150, 26, 2.6)):
            k.stroke([(cx + x, cy + y), (cx + x + .5, cy + y + L * .5), (cx + x, cy + y + L)], (1.6, .9, .8), (0, 0), 3)
            k.blot(cx + x, cy + y + L + r * .6, r, int(L))
    seal(k.p, cx, cy + 6)
    if hurt == 2:  # cracked, a corner gone
        k.p.m &= ~bite(cx + 23, cy + 28, 12, 4, .9)
        for pts in (((-24, -8), (-10, -2), (-3, 9), (8, 12), (12, 30)), ((-3, 9), (-9, 18), (-8, 30))):
            q = curve([(cx + x, cy + 6 + y) for x, y in pts], n=20)
            k.p.c[q[:, 1].astype(int), q[:, 0].astype(int)] = rgb("3a0410")
    return k


GLYPH_HITS = ((214, -84, 13, 1), (246, -62, 16, 2), (266, -34, 10, 3), (178, -92, 7, 4), (188, 30, 9, 5), (-228, -48, 8, 6), (84, -20, 8, 7),
              (128, -76, 24, 11), (278, -14, 36, 12), (-92, -26, 26, 13), (-60, 62, 22, 14), (70, -50, 24, 15), (0, -126, 14, 16), (2, 112, 9, 17), (-20, -84, 13, 18), (84, 36, 14, 19))


def glyph():
    sc = Scene("clouds")
    cx, cy = 480, 172
    k = glyph_at(cx, cy, 1)
    # it paints: first a thin wet line, then the stroke along it
    path = [(990, 300), (872, 372), (730, 414), (590, 408), (450, 392), (310, 424), (160, 468), (-30, 418)]
    k.stroke(path, (1.4, 1.4, 1.2, 1.2), (0, 0), 30)
    k.stroke(path, (15, 19, 22, 24, 25, 25, 25, 25, 25), (.5, .3, .1, 0, 0, 0), 31, upto=.47)
    for x, y, r, n, m in ((508, 372, 4, 1, 3), (486, 426, 5, 2, 4), (462, 404, 3, 3, 2), (560, 446, 4, 4, 3), (700, 452, 5, 5, 4), (820, 432, 4, 6, 3), (640, 366, 3, 7, 2)):
        k.blot(x, y, r, n, m)
    shots = ((-268, 116), (-262, 176), (-150, 118), (-178, 208), (-96, 170), (-74, 112), (-36, 206), (60, 128), (110, 176), (196, 112), (240, 160))
    for x, y in shots:  # its shots are drops
        k.stroke([(cx + x, cy + y - 20), (cx + x, cy + y - 9), (cx + x, cy + y)], (.4, 2.6, 6.5), (0, 0), 8)
        k.blot(cx + x, cy + y, 7, 9)
    k.on(sc)
    for x, y in shots:
        sc.ball(cx + x, cy + y, 3)
    sc.me(196, 392)
    sc.gun(206, 352, .55, 7)
    return sc


def moved(name, x, y, rot):
    """A stroke of the letter, turned round its middle and put somewhere else."""
    pts, w, d = LETTER[name]
    q = np.array(pts, float)
    q -= (q.max(0) + q.min(0)) / 2
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return tuple((x + u * c - v * s, y + u * s + v * c) for u, v in q), w, d


def glyph_states():
    a_ = Scene("clouds")
    other = {"spine": moved("spine", 6, -96, 82), "ring": moved("ring", 0, 26, 172), "left": moved("left", -196, 34, -64), "right": moved("right", 198, 30, 62),
             "dash": moved("dash", 0, 134, -4), "comma": moved("comma", -116, -36, 10), "drop": moved("drop", 118, -40, 6)}
    glyph_at(480, 164, 0, other, False).on(a_)
    b = Scene("clouds")
    glyph_at(480, 168, 2).on(b)
    return [("THE SAME STROKES, ANOTHER LETTER: ANOTHER ATTACK", a_), ("AT THE END: BLOTS AND A SEAL", b)]


# --- 4 Quicksilver: liquid metal -------------------------------------------------------------------
SPACE = ramp("eef8ff c0e2fc 86bef4 5494e0 3068bc 1c4490 102a62 0a1a40 060e28 030614 01020a")
EARTH = ramp("ffffff f2f8fe dceaf8 bcd6f0 94bae4 6c9cd4 4c7ec0 3a68a8 2a5090")
DAWN = ramp("8a3040 d05c3c f49a48 ffcc7c fff0c4")


def smin(p, q, k):
    h = clamp(.5 + .5 * (q - p) / k)
    return lerp(q, p, h) - k * h * (1 - h)


def drop(x, y, r):
    return np.hypot(X - x, Y - y) - r, r


def spike(x0, y0, r0, x1, y1, r1):
    dx, dy = x1 - x0, y1 - y0
    h = clamp(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy))
    r = r0 + (r1 - r0) * h ** .8
    return np.hypot(X - x0 - dx * h, Y - y0 - dy * h) - r, r


def quicksilver_at(shapes, k=30, holes=(), hits=(), seed=2):
    """Drops that flow into each other, and what is mirrored in them: space above, the sun, the edge of the Earth."""
    d, near, size = None, 0, 0
    for e, r in shapes:
        d = e if d is None else smin(d, e, k)
        w = np.exp(-np.maximum(e, -40) / 16)
        near, size = near + w, size + w * r
    for x, y, r in holes:  # it opens round a shot, with a swollen lip
        d = -smin(-d, np.hypot(X - x, Y - y) - r, 14)
    dome = np.clip(size / near, 3, 84)
    gy, gx = np.gradient(blur_f(d, 1))
    g = np.hypot(gx, gy) + 1e-6
    tilt = clamp(1 + d / dome) ** .9
    nx, ny = gx / g * tilt, gy / g * tilt
    rng = random.Random(seed)
    for _ in range(5):  # a slow swell
        q, long, at = rng.uniform(0, math.tau), rng.uniform(60, 150), rng.uniform(0, math.tau)
        s = np.cos((X * math.cos(q) + Y * math.sin(q)) / long * math.tau + at) * .07
        nx, ny = nx + s * math.cos(q), ny + s * math.sin(q)
    for x, y, r, amp in hits:  # rings run over it from every hit
        far = np.hypot(X - x, Y - y) + .01
        ring = np.sin(far / 2.6 - 1) * np.exp(-((far - r * .5) / (r * .45)) ** 2) * amp
        nx, ny = nx + (X - x) / far * ring, ny + (Y - y) / far * ring
    q = np.hypot(nx, ny)
    over = np.maximum(q, 1)
    nx, ny = nx / over, ny / over
    nz = np.sqrt(np.maximum(0, 1 - nx * nx - ny * ny))
    m = d < 0
    p = Pic()
    p.put(mirror(2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1), m)
    p.put(rgb("0a1434"), m & ~shrink(m))
    p.put(rgb("dcecff"), m & ~shift(m, 1, 1) & (nx + ny < -.5))
    return p


def mirror(rx, ry, rz):
    """What a ray that leaves the metal in this direction meets."""
    h = rx * -.16 + ry * -.9 + rz * .4  # above the horizon or below it
    sky = tone(clamp(h * 1.12 + (fbm(rx * 4 + 9, ry * 4 + 9, 3, 2) - .5) * .12), SPACE, .7)
    stars = noise(rx * 34 + 60, ry * 34 + 60, 11)
    sky = np.where(((stars > .92) & (h > .62))[..., None], rgb("a8c0f0"), sky)
    cloud = fbm(rx * 6 + 30, h * 16 + 20, 7, 3) - .5
    land = tone(clamp(-h * .98 + .06 + cloud * .7 * clamp(1.3 + h)), EARTH, .7)
    c = np.where((h > 0)[..., None], sky, land)
    gy, gx = np.gradient(h)
    c = np.where((np.abs(h - .012) < np.clip(np.hypot(gx, gy) * .62, .016, .1))[..., None], rgb("0a1a40"), c)  # the edge of the Earth is a dark line
    s = rx * -.76 + ry * -.16 + rz * .63  # the sun, just up
    warm = clamp((s - .55) / .45) * np.exp(-((h - .1) / .2) ** 2)
    c = np.where((warm > .2 + BAYER * .25)[..., None], tone(clamp(.2 + warm * 1.05), DAWN, .7), c)
    for lim, col in ((.93, "ffb45c"), (.955, "ffe9b0"), (.972, "ffffff")):
        c = np.where((s > lim + (BAYER - .5) * .01)[..., None], rgb(col), c)
    return c


def blur_f(v, r):
    """A blur that keeps the values as they are."""
    for ax in (0, 1):
        for _ in range(r):
            v = (np.roll(v, 1, ax) + 2 * v + np.roll(v, -1, ax)) / 4
    return v


def star(sc, x, y, r, col="ffffff"):
    """A glint: a cross of light."""
    d = np.abs(X - x) * np.abs(Y - y)
    v = np.exp(-d / 1.6) * clamp(1 - np.maximum(np.abs(X - x), np.abs(Y - y)) / r)
    sc.light += (v * 1.2)[..., None] * rgb(col)


def quicksilver():
    sc = Scene("edge_of_space")
    cx, cy = 480, 160
    body = [drop(cx, cy - 4, 88), drop(cx - 118, cy - 8, 44), drop(cx + 118, cy - 10, 42), drop(cx - 188, cy - 14, 31), drop(cx + 186, cy - 22, 27), drop(cx - 240, cy + 6, 22),
            drop(cx - 274, cy + 38, 15), drop(cx - 290, cy + 70, 8), drop(cx + 2, cy - 108, 26), drop(cx + 6, cy - 146, 12), drop(cx + 62, cy + 92, 24),
            spike(cx - 50, cy + 62, 30, cx - 128, cy + 314, 1.5)]
    loose = [drop(cx + 240, cy - 14, 20), drop(cx + 272, cy + 34, 14), drop(cx + 292, cy - 50, 9), drop(cx + 226, cy + 44, 9), drop(cx + 252, cy + 84, 6), drop(cx + 318, cy + 6, 5), drop(cx + 200, cy + 78, 5),
             drop(cx + 84, cy + 142, 7), drop(cx + 104, cy + 170, 4)]
    p = quicksilver_at(body, 24, [(cx + 120, cy - 8, 12), (cx + 164, cy + 2, 6)], [(cx + 42, cy + 30, 40, .45), (cx - 122, cy + 2, 30, .35)])
    me = np.asarray(Ship("player", (0, 0), 1.0, player=True).img.resize((26, 27), Image.NEAREST).transpose(Image.FLIP_TOP_BOTTOM), F)
    y, x = cy + 44, cx - 6
    on = me[..., 3] > 0
    p.c[y:y + 27, x:x + 26][on] = lerp(p.c[y:y + 27, x:x + 26][on], me[..., :3][on], .8)
    sc.put(p)
    sc.put(quicksilver_at(loose, 5, seed=5))
    star(sc, cx - 50, cy - 56, 26)
    star(sc, cx - 142, cy - 30, 18)
    star(sc, cx + 228, cy - 26, 14)
    star(sc, cx - 118, cy + 262, 12)
    sc.me(560, 452)
    sc.gun(556, 412, -.05, 6)
    return sc


def seed_(p, x, y, r):
    """The dark seed that swims in the metal: its critical part."""
    d = np.hypot(X - x, Y - y)
    p.put(rgb("04040a"), d < r + 1.5)
    p.put(tone(clamp(.72 - d / r * .5 - (X - x + Y - y) / r * .24), ramp("0c0814 1c1430 3a2a5c 6a50a0 b8a0f0")), d < r)
    p.put(rgb("ff5a30"), (np.abs(X - x) < r * .34 * (1 - ((Y - y) / (r * .72)) ** 2)) & (np.abs(Y - y) < r * .72))
    pupil(p, x, y, r * .6, r * .13)


def quicksilver_states():
    a_ = Scene("edge_of_space")
    cx, cy = 480, 168
    ring = [drop(cx + math.cos(k * math.tau / 12) * 112, cy + math.sin(k * math.tau / 12) * 96, (30, 21, 26)[k % 3]) for k in range(12)]
    out = [(cx + math.cos(k * math.tau / 12 + .35) * f, cy + math.sin(k * math.tau / 12 + .35) * f * .86, r) for k in range(12) for f, r in ((174, 8), (222, 7), (272, 6))]
    a_.put(quicksilver_at(ring, 26, (), ((cx - 60, cy + 82, 24, .3),), 4))
    a_.put(quicksilver_at([drop(*q) for q in out], 3, seed=3))
    for x, y, r in out:
        a_.ball(x, y, 3)
    p = Pic()
    seed_(p, cx, cy, 15)
    a_.put(p)
    for q in ((-104, -52), (60, -92), (108, 22)):
        star(a_, cx + q[0], cy + q[1], 18)
    b = Scene("edge_of_space")
    cx, cy = 440, 150
    b.put(quicksilver_at([drop(cx, cy, 36), drop(cx + 46, cy + 12, 17), drop(cx + 82, cy + 16, 10), drop(cx + 112, cy + 16, 6), drop(cx + 138, cy + 13, 4)], 26))
    b.put(quicksilver_at([drop(cx + x, cy + y, r) for x, y, r in ((190, -60, 9), (236, 40, 12), (-150, 92, 10), (-196, -40, 7), (40, 112, 8), (150, 104, 6), (-90, -88, 6), (280, -20, 5), (-226, 60, 5), (90, -96, 5), (-60, 130, 4), (212, 118, 4))], 3, seed=7))
    p = Pic()
    seed_(p, cx - 6, cy + 2, 14)
    b.put(p)
    star(b, cx - 18, cy - 20, 20)
    star(b, cx + 230, cy + 34, 12)
    return [("A RING THAT THROWS DROPS", a_), ("AT THE END: ONE DROP, AND THE SEED SHOWS", b)]


# --- 5 Elsewhere: a hole in space ----------------------------------------------------------------
SKIES = {  # from the top of the sky to the horizon
    "noon": ramp("1450b4 1b62c6 2577d8 358ee6 51a6ee 74bef4 9cd4f8 c4e8fa e6f7fa"),
    "evening": ramp("2a3a8c 4a489e 7a56a4 b0669c dc7c84 f49a6c fcbc68 ffdc84 fff2b4"),
    "dusk": ramp("120a30 24103e 40164a 681c50 942450 bc3448 dc5038 f27a34 ffae4c"),
    "night": ramp("02030e 040718 070c26 0b1436 101e4a 172a60 213a78 2e4c90 4060a4")}
CLOUDS = {
    "noon": ramp("6c8cc8 8caad8 b0c8ea d4e4f6 f4f9fd ffffff"),
    "evening": ramp("6a4a8c 9a5e92 cc7a8c f0a084 fcc894 ffeebc"),
    "dusk": ramp("2a1038 4a1848 78224c a8344a d85a40 ff9a50"),
    "night": ramp("0a0f28 101838 182448 24345c 344872 4c628c")}
HILLS = {
    "noon": ramp("1f6a3a 2f8a40 4aa848 74c454 a6dc66"), "evening": ramp("3a3a4c 5a5a48 8a7a44 b89a4c e0bc5c"),
    "dusk": ramp("140a20 20102a 301630 441c34 5c2634"), "night": ramp("03050e 050a16 08101f 0c182a 122238")}
SUN = {"noon": (480, 112), "evening": (480, 206), "dusk": (480, 236), "night": (480, 108)}
BIRDS = ("1.....1 .11.11. ...1...", "..1...1.. .1.1.1.1. 1...1...1", "..11...11.. .1111.1111. 11..111..11 1....1....1",
         "...111.....111... ..11111...11111.. .111..11.11..111. .1......111.....1. 1.......1.......1",
         "....1111.....1111.... ...1111111.1111111... ..111...11111...111.. .11......111......11. .1.......111.......1. 1.........1.........1")


def bird(d, x, y, k, col, under):
    for r, row in enumerate(BIRDS[k].split()):
        for i, ch in enumerate(row):
            if ch == "1":
                q = int(x) + i - len(row) // 2, int(y) + r - 1
                d.point((q[0], q[1] + 1), fill=under)
        for i, ch in enumerate(row):
            if ch == "1":
                d.point((int(x) + i - len(row) // 2, int(y) + r - 1), fill=col)


def cumulus(x, y, w, seed):
    """Height of a heap of cloud with a flat foot, 0 outside."""
    rng = random.Random(seed)
    h = np.zeros((VH, VW), F)
    for i in range(int(w / 5)):
        k = rng.uniform(-1, 1)
        r = w * rng.uniform(.1, .2) * (1.1 - abs(k) ** 1.5 * .75)
        px, py = x + k * w * .5, y - rng.uniform(0, 1) ** 1.3 * w * .42 * (1 - abs(k) ** 1.6)
        d = 1 - ((X - px) ** 2 + (Y - py) ** 2 * 1.15) / (r * r)
        h = np.maximum(h, np.sqrt(np.maximum(d, 0)) * r)
    h += (fbm(X / 11, Y / 9, seed, 3) - .5) * 11 * (h > 0)
    return np.where(Y > y + 3 + noise(X / 14, Y * 0, seed) * 5, 0, np.maximum(h, 0))


def summer(kind):
    """The world on the other side: a whole screen of it. It doesn't move with the ship."""
    v = clamp((Y - 16) / 232)
    c = tone(v + (noise(X / 60, Y / 14, 3) - .5) * .05, SKIES[kind])
    sx, sy = SUN[kind]
    d = np.hypot(X - sx, Y - sy)
    if kind == "night":
        rng = np.random.default_rng(5)
        band = smooth(46, 0, np.abs((Y - 130) - (X - 480) * .32) + (fbm(X / 22, Y / 22, 9) - .5) * 60)
        c = np.where((band * fbm(X / 9, Y / 9, 12) > BAYER * .8 + .12)[..., None], rgb("3a4a8a"), c)
        star = rng.random((VH, VW))
        c = np.where((star > .9955 - band * .014)[..., None], rgb("b8c8ff"), c)
        c = np.where((star > .9986)[..., None], rgb("ffffff"), c)
        moon = (d < 16) & (np.hypot(X - sx - 7, Y - sy + 4) > 13)
        c = c + (blur(moon * 255., 14) / 255 * .8)[..., None] * rgb("a0b8ff")
        c = np.where(moon[..., None], rgb("fff8dc"), c)
    else:
        R = {"noon": 14, "evening": 24, "dusk": 32}[kind]
        warm = rgb({"noon": "fff8d8", "evening": "ffd880", "dusk": "ff7a38"}[kind])
        ray = noise(np.arctan2(Y - sy, X - sx) * 5.1 + 32, d * 0, 21)
        far = d / R + (ray - .5) * 1.2
        for lim, k in ((6.2, .1), (4.2, .15), (2.8, .24), (1.8, .42)):  # rings of light, in steps
            c = np.where((far + (BAYER - .5) * .4 < lim)[..., None], 255 - (255 - c) * (1 - warm / 255 * k), c)
        c = np.where((d < R)[..., None], rgb({"noon": "fffff4", "evening": "fffbe0", "dusk": "ffc870"}[kind]), c)
    for x, y, w, seed in ((322, 142, 138, 4), (662, 170, 170, 8), (590, 78, 70, 3), (236, 216, 90, 6), (410, 212, 84, 11), (760, 116, 84, 5), (402, 78, 46, 14), (548, 214, 60, 12)):
        h = cumulus(x, y, w, seed)
        gy, gx = np.gradient(h)
        ux, uy = sx - x, sy - y - 60
        L = -(gx * ux + gy * uy) / math.hypot(ux, uy)
        s = .66 + L * .2 - clamp((Y - y + w * .22) / (w * .3)) * .42
        c = np.where((h > 0)[..., None], tone(clamp(s, 0, .999), CLOUDS[kind], .8), c)
    hl = HILLS[kind]
    top = 236 + (noise(X / 70, Y * 0, 2) - .5) * 26
    sea = top + 9 + noise(X / 40, Y * 0, 3) * 5
    near = 254 + (noise(X / 90, Y * 0, 7) - .5) * 22
    c = np.where((Y > top)[..., None], tone(clamp(.34 + (fbm(X / 9, Y / 4, 5, 3) - .5) * .5), hl, .6), c)
    c = np.where((Y > sea)[..., None], tone(clamp(.6 + (noise(X / 7, Y / 1.4, 4) - .5) * .8), SKIES[kind][2:8], .5), c)
    c = np.where((Y > near)[..., None], tone(clamp(.8 + (fbm(X / 16, Y / 6, 6, 3) - .5) * .7 - (Y - near) * .012), hl, .6), c)
    lane = 486 + np.sin((Y - 250) / 13) * (Y - 246) * .3
    c = np.where(((Y > near + 1) & (np.abs(X - lane) < 1 + (Y - near) * .09))[..., None], lerp(hl[-1], rgb("f0d8a0"), .7 if kind == "noon" else .3), c)
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    dark, leaf, lit = (tuple(int(v) for v in hl[i]) for i in (0, 1, 3))
    for x, y, r in ((452, 253, 8), (438, 256, 5), (530, 258, 6), (418, 253, 4)):  # trees
        d.rectangle((x - 1, y, x, y + r + 2), fill=dark)
        d.ellipse((x - r, y - r - 3, x + r, y + r - 3), fill=dark)
        d.ellipse((x - r, y - r - 4, x + r - 2, y + r - 6), fill=leaf)
        d.ellipse((x - r + 2, y - r - 3, x + r * .2, y - 3), fill=lit)
    wall, roof, lamp = {"noon": ("fff4e0", "d8402c", "3a5a80"), "evening": ("f4c890", "a8302c", "fff0a0"),
                        "dusk": ("6a3040", "48142a", "ffd060"), "night": ("1c2848", "0c1228", "ffe070")}[kind]
    d.rectangle((499, 252, 511, 259), fill=hexc(wall)[:3])
    d.polygon([(496, 252), (514, 252), (510, 246), (500, 246)], fill=hexc(roof)[:3])
    d.rectangle((503, 254, 505, 256), fill=hexc(lamp)[:3])
    return np.asarray(im, F)


def blades(cx, cy):
    """Its outline: a hull, two wings and two fins, with nothing between them."""
    hull = np.vstack([curve([(0, -138), (17, -104), (42, -44), (52, 18), (36, 84), (0, 142)]), curve([(0, 142), (-36, 84), (-52, 18), (-42, -44), (-17, -104), (0, -138)])])
    wing = np.vstack([curve([(56, -56), (98, -72), (160, -84), (220, -76), (266, -36), (285, 24), (282, 104)]),
                      curve([(282, 104), (258, 52), (214, 26), (160, 26), (108, 44), (62, 68)]), curve([(62, 68), (61, 6), (56, -56)])])
    fin = np.vstack([curve([(27, -100), (60, -104), (102, -122), (140, -150)]), curve([(140, -150), (122, -108), (86, -82), (47, -68)]), curve([(47, -68), (27, -100)])])
    out = np.zeros((VH, VW), bool)
    for p in (hull, wing, fin):
        out |= poly(p + (cx, cy)) | poly(p * (-1, 1) + (cx, cy))
    return out


BITES = ((192, -10, 26, 1), (238, -50, 21, 2), (150, -72, 18, 3), (226, 22, 16, 8), (262, 0, 14, 5), (112, 40, 13, 6), (-116, -66, 8, 7), (66, -20, 7, 9)), \
        ((-230, -30, 44, 11), (-270, 40, 26, 12), (-140, 36, 22, 13), (252, 10, 50, 14), (190, -56, 38, 15), (-28, -70, 13, 16),
         (44, 60, 17, 17), (-196, -84, 24, 18), (120, -110, 22, 19), (120, 60, 26, 20), (284, 90, 24, 21), (-90, 30, 12, 22), (-44, 24, 11, 23))


def window(m, world, rim="eaf8ff"):
    """What a hole in space shows: the world behind it, with a bright rim and the thickness of the cut at the top."""
    p = Pic().put(world, m)
    p.put(lerp(world, rgb("0a1a4a"), .5), m & ~shift(m, 1, 4))
    p.put(lerp(world, rgb(rim), .6), m & ~shrink(m, 2))
    return p.put(rgb(rim), m & ~shrink(m))


def elsewhere_at(hurt, kind, cx=480, cy=165):
    """The pixels of the ship, and the picture they show."""
    m = blades(cx, cy)
    for group in BITES[:hurt]:
        for x, y, r, s in group:
            m &= ~bite(cx + x, cy + y, r, s)
    return m, summer(kind)


def elsewhere():
    sc = Scene("space")
    m, world = elsewhere_at(1, "noon")
    # pieces shot off: scraps of sky, each with its own bit of it
    rng = random.Random(4)
    scraps = np.zeros((VH, VW), bool)
    for x, y, r, s in ((702, 250, 17, 31), (764, 214, 12, 32), (736, 296, 9, 33), (806, 268, 8, 34), (668, 318, 7, 35), (820, 176, 6, 36), (780, 330, 5, 37)):
        scraps |= bite(x, y, r, s, 1.1)
    bits = np.roll(world, (110, 60), (0, 1))  # some other part of it
    # a shaft of daylight, wider the further it falls: gold inside, blue where it ends
    fall = clamp((Y - 186) / 354)
    lean = (X - 318 + fall * 60) / (24 + fall * 40)
    ray = .55 * noise(lean * 3.2 + 9, Y * 0, 8) + .45 * noise(lean * 8 + 40, Y * 0, 9)
    shaft = smooth(1, .15, np.abs(lean)) * (Y > 180) * (1.06 - fall * .5) * (.55 + .75 * ray)
    shaft = np.floor(shaft * 9 + BAYER) / 9
    mote = (np.random.default_rng(6).random((VH, VW)) > .9965) & (shaft > .3)
    under = m | scraps
    sc.halo(under, (60, 130, 255), 24, .7)
    sc.halo(under, (110, 200, 255), 6, .5)
    sc.c += shaft[..., None] * lerp(rgb("2c6cff"), rgb("ffeeb8"), smooth(.12, .6, shaft)[..., None])
    sc.c[mote] = rgb("fffbe8")
    sc.put(window(m, world))
    sc.put(window(scraps, bits))
    # birds: they fly out of it and at you
    im = Image.fromarray(np.clip(sc.c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i in range(40):
        k = (i / 40) ** .85
        x = 482 + math.sin(k * 5.5) * 70 * k + rng.gauss(0, 4 + 34 * k)
        y = 226 + k * 270 + rng.gauss(0, 10 * k)
        bird(d, x, y, min(4, int(k * 5.4)), (255, 255, 255), (130, 160, 210) if y < 300 else (90, 116, 176))
    sc.c = np.asarray(im, F).copy()
    sc.me(664, 468)
    sc.gun(664, 428, .22, 6)
    return sc


def elsewhere_states():
    out = []
    for t, kind, hurt in (("WHOLE: NOON", "noon", 0), ("THE FIRST HOLES: EVENING", "evening", 1), ("HALF DEAD: DUSK", "dusk", 1), ("AT THE END: NIGHT", "night", 2)):
        sc = Scene("space")
        m, world = elsewhere_at(hurt, kind)
        if kind == "dusk":
            for x, y, r, s in ((-250, -40, 40, 41), (-150, -70, 18, 42), (236, 60, 30, 43), (120, 50, 18, 44)):
                m &= ~bite(480 + x, 165 + y, r, s)
        tint = {"noon": (60, 130, 255), "evening": (255, 130, 90), "dusk": (255, 70, 60), "night": (60, 80, 200)}[kind]
        sc.halo(m, tint, 24, .55)
        sc.put(window(m, world, {"noon": "eaf8ff", "evening": "fff0c8", "dusk": "ffc890", "night": "b8c8ff"}[kind]))
        out.append((t, sc))
    return out


# --- 6 Veil: silk ----------------------------------------------------------------------------------
SILK = ramp("04181e 07303a 0b5058 107a7c 1ea8a2 48d4c4 9af4e0 e6fff6")
GOLD = ramp("2a1404 5a340a 8c5a16 c08a2e e8b84c fbdc84 fff4c8 ffffff")


def ribbon(p, path, width, turn, seed=1, frayed=.0, hot=0.0, both=False):
    """A band of cloth along a path that turns over as it goes: turquoise on one side, gold on the other.
    width: half of it along the way; turn: its angle along the way, in half turns; frayed: how much of the end is threads
    (both: of both ends). -> its pixels, and how far along each of them is."""
    q = curve(path, n=30)
    step = np.hypot(*np.diff(q, axis=0).T)
    at = np.concatenate([[0], np.cumsum(step)])
    L = at[-1]
    s = np.arange(0, L, .45)
    k = s / L
    c = np.stack([np.interp(s, at, q[:, j]) for j in (0, 1)], 1)
    tan = np.gradient(blur_f(np.pad(c, ((40, 40), (0, 0)), "edge"), 0)[40:-40], axis=0)
    tan /= np.hypot(*tan.T)[:, None] + 1e-6
    across = np.stack([-tan[:, 1], tan[:, 0]], 1)
    w = np.interp(k, np.linspace(0, 1, len(width)), width)
    knots = curve([(j, t) for j, t in enumerate(turn)], n=20)
    phi = np.interp(k * (len(turn) - 1), knots[:, 0], knots[:, 1]) * math.pi
    v = np.arange(-1, 1.001, .8 / max(width) * .55)[None, :]
    S_, W, K = s[:, None], w[:, None], k[:, None]
    ph = phi[:, None] + .22 * np.sin(S_ / 19 + v * 1.6 + seed)
    co, si = np.cos(ph), np.sin(ph)
    hem = np.abs(v) ** 3 * np.sin(S_ / 7.5 + seed * 2 + np.sign(v)) * 2.2
    x = c[:, None, 0] + across[:, None, 0] * (v * W * co + hem) + tan[:, None, 0] * v * W * si * .35
    y = c[:, None, 1] + across[:, None, 1] * (v * W * co + hem) + tan[:, None, 1] * v * W * si * .35
    z = v * W * si
    face = co > 0
    flip = np.where(face, 1, -1)
    nx, ny, nz = -across[:, None, 0] * si * flip, -across[:, None, 1] * si * flip, np.abs(co)
    light = nx * -.45 + ny * -.62 + nz * .64
    thread = noise(v * W / 1.1 + 90, S_ / 40 + 9, seed) - .5
    fold = np.sin(v * 5.2 + S_ / 46 + seed) * .09 + np.sin(S_ / 27 + seed * 3) * .06
    b = .16 + .5 * np.maximum(light, 0) + .26 * np.maximum(light, 0) ** 12 + fold + thread * .2 + hot * .3
    m = np.abs(v)
    trim = (m > .84) | (m > .7) & (m < .76)
    su, sv = S_ % 44 - 22, v * W  # what is sewn on it: an eye between two dots
    sign = (np.abs(np.hypot(su, np.abs(sv) + 6) - 11.5) < 1.1) & (np.abs(su) < 9.4) | (np.abs(su) < 1.7) & (np.abs(sv) < 3.6) | (np.hypot(np.abs(su) - 16, sv) < 1.7)
    sign &= W > 11
    other = trim | sign
    ends = noise(v * W / 1.4 + 40, K * 0, seed + 5) ** .7
    keep = K < 1 - frayed * ends
    if both:
        keep &= K > frayed * ends[:, ::-1]
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    keep &= (ix >= 0) & (ix < VW) & (iy >= 0) & (iy < VH)
    order = np.argsort(z[keep], kind="stable")
    ix, iy = ix[keep][order], iy[keep][order]
    b, use = b[keep][order], (face ^ other)[keep][order]
    dith = (BAYER[iy, ix] - .5) * .8
    pick = lambda r: r[np.clip(np.floor(b * len(r) + dith), 0, len(r) - 1).astype(int)]
    col = np.where(use[:, None], pick(SILK), pick(GOLD))
    here, along = np.zeros((VH, VW), bool), np.zeros((VH, VW), F)
    here[iy, ix] = True
    along[iy, ix] = np.broadcast_to(K, x.shape)[keep][order]
    under = grow(shift(here, 3, 6), 2) & p.m & ~here
    p.c[under] *= .62
    p.c[iy, ix] = col
    rim = grow(here) & ~here & p.m
    p.c[rim] *= .45
    p.m |= here
    return here, along


VEILS = (  # from the back to the front: path from the core, half width, turns, threads at the end
    (((0, -10), (16, -80), (-10, -150), (12, -210), (-6, -266)), (8, 19, 27, 25, 17), (.1, .3, .9, 1.2, 1.9), .1),
    (((-4, -8), (-46, -74), (-30, -136), (-92, -182), (-108, -252)), (8, 21, 28, 26, 16), (-.1, -.3, .3, .8, 1.1), .1),
    (((4, -8), (52, -70), (36, -132), (98, -172), (118, -248)), (8, 21, 28, 26, 16), (.0, .2, -.3, -.9, -1.2), .12),
    (((-6, -4), (-66, -44), (-116, -38), (-170, -100), (-206, -164), (-190, -238)), (8, 22, 31, 31, 26, 14), (.1, .3, -.1, -.9, -1.3, -1.1), .1),
    (((6, -4), (68, -48), (122, -38), (174, -96), (214, -166), (202, -232)), (8, 22, 31, 31, 26, 14), (.0, -.2, .15, .8, 1.2, 1.0), .1),
    (((-6, 4), (-72, 14), (-142, -14), (-206, -22), (-264, -66), (-292, -140)), (8, 24, 34, 34, 27, 12), (.0, .25, .1, -.25, -.9, -1.2), .1),
    (((6, 4), (74, 16), (146, -10), (210, -26), (266, -62), (294, -134)), (8, 24, 34, 34, 27, 12), (.1, -.2, -.05, .3, .95, 1.2), .1))


def core(p, x, y):
    """What the silk hangs from: a golden spindle with a slit of light. Its critical part."""
    dx, dy = X - x, Y - y
    for k in range(10):  # leaves of gold round it
        q = math.radians(-90 + (k + .5) * 36)
        s, t = dx * math.cos(q) + dy * math.sin(q), dy * math.cos(q) - dx * math.sin(q)
        L = 40 + 14 * abs(math.sin(q))
        leaf = (s > 6) & (s < L) & (np.abs(t) < 9 * np.maximum(0, np.sin(clamp((s - 4) / (L - 4)) * math.pi)) ** .8)
        p.c[grow(shift(leaf, 2, 4), 1) & p.m & ~leaf] *= .6
        p.put(rgb("1a0c04"), grow(leaf))
        p.put(tone(clamp(.42 - t / 9 * (.62 * math.cos(q) - .45 * math.sin(q)) * .6 + s / L * .16), GOLD, .8), leaf)
        p.put(GOLD[1], leaf & (np.abs(t) < .7))
    half = 20 * (1 - np.abs(np.clip(dy / 54, -1, 1)) ** 1.7)
    m = np.abs(dx) < half
    k = dx / (half + .1)
    v = .5 - k * .32 - k ** 2 * .22 - dy / 54 * .12 + .25 * np.exp(-((k + .42) / .16) ** 2)
    p.c[grow(shift(m, 3, 6), 2) & p.m] *= .55
    p.put(rgb("1a0c04"), grow(m))
    p.put(tone(clamp(v - .16 * (np.abs((dy + 100) % 13 - 6) < 1)), GOLD, .8), m)
    slit = np.abs(dx) < 6.6 * (1 - np.abs(np.clip(dy / 36, -1, 1)) ** 1.6)
    p.put(rgb("3a1a06"), grow(slit, 2))
    p.put(tone(clamp(1.1 - np.abs(dx) / 8 - np.abs(dy) / 60), ramp("20c0b4 8af8e4 f4fffa ffffff")), slit)
    pupil(p, x, y, 14, 2.4, "06262a")
    return slit


def veil_at(cx, cy, keep):
    """keep: for every veil how much of it is left (0 to 1)."""
    p, fire = Pic(), np.zeros((VH, VW), bool)
    for n, ((path, w, turn, fr), k) in enumerate(zip(VEILS, keep)):
        if k <= 0:
            continue
        q = curve([(cx + x, cy + y) for x, y in path], n=20)
        q = q[:max(3, int(len(q) * k))][::4]
        wide = np.interp(np.linspace(0, k, 9), np.linspace(0, 1, len(w)), w)
        phase = np.interp(np.linspace(0, k, 9), np.linspace(0, 1, len(turn)), turn)
        here, along = ribbon(p, q, wide, phase, n + 1, fr if k == 1 else .3)
        if k < 1:
            fire &= ~here
            fire |= here & (along > .72) & (here & ~shrink(here, 2) | (noise(X / 3, Y / 3, n) > .74))
    return p, fire


FIRE = ramp("7a1408 d83a10 ff8a28 ffd468 fff6d0")


def burning(sc, p, bits, fire):
    """The silk and its torn pieces, with fire along the edges and sparks that fly up."""
    sc.put(p)
    sc.put(bits)
    sc.put(Pic().put(tone(clamp(.35 + noise(X / 3, Y / 3, 4) * .7), FIRE), fire))
    sc.glow(fire, (255, 120, 40), 6, .9)
    ys, xs = np.nonzero(fire)
    rng = random.Random(2)
    for _ in range(70 if len(xs) else 0):
        i, far = rng.randrange(len(xs)), rng.uniform(4, 70)
        x, y = int(xs[i] + rng.gauss(0, far * .3)) % VW, int(max(0, ys[i] - far))
        sc.light[y:y + 1 + (rng.random() < .3), x] = (255, rng.randrange(110, 220), 60)


def veil():
    sc = Scene("alien_descent")
    cx, cy = 470, 268
    p, fire = veil_at(cx, cy, (1, 1, 1, 1, .5, 1, 0))
    whip = [(6, 4), (84, 34), (190, 22), (274, 66), (250, 146), (130, 170), (10, 176), (-96, 226)]
    turns = (.1, -.2, .1, .5, 1.2, 1.1, .8, 1.2)
    for k in (2, 1):  # where it just was
        g = Pic()
        ribbon(g, [(cx + x * (1 + .03 * k) + 10 * k, cy + y - 13 * k * (i > 1)) for i, (x, y) in enumerate(whip)], (8, 24, 32, 32, 30, 26, 22, 9), turns, 7)
        g.m &= BAYER > .35 + .2 * k
        sc.put(g, .75)
    long_ = Pic()
    here, _ = ribbon(long_, [(cx + x, cy + y) for x, y in whip], (8, 24, 32, 32, 30, 26, 22, 9), turns, 7, .06, .4)
    sc.halo(grow(here), (40, 210, 190), 9, .5)
    sc.put(long_)
    slit = core(p, cx, cy)
    bits = Pic()  # torn off: it flutters up and burns
    for n, (x, y, L, q, w) in enumerate(((716, 92, 70, -70, 20), (640, 40, 40, -130, 13), (772, 150, 34, -30, 11), (690, 170, 26, 20, 9), (800, 60, 28, -100, 8), (742, 24, 20, -60, 6), (832, 116, 14, 10, 5))):
        dx, dy = math.cos(math.radians(q)), math.sin(math.radians(q))
        here, along = ribbon(bits, [(x - dx * L / 2, y - dy * L / 2), (x + dy * L * .14, y - dx * L * .14), (x + dx * L / 2, y + dy * L / 2)], (w * .8, w, w * .7), (n * .7, n * .7 + .5, n * .7 + .8), n + 20, .4, 0, True)
        fire |= here & ~shrink(here, 1) & (noise(X / 6, Y / 6, n + 3) > .4)
    burning(sc, p, bits, fire)
    sc.glow(slit, (120, 255, 230), 8, .8)
    for x, y in ((-30, 96), (-72, 128), (-116, 164), (-162, 204)):
        sc.ball(cx + x, cy + y - 4)
    sc.me(250, 462)
    sc.gun(258, 422, .32, 5)
    return sc


def veil_states():
    a_ = Scene("alien_descent")
    cx, cy = 480, 176
    p = Pic()
    for n, side in enumerate((-1, 1, 0)):  # the ends stream up behind it
        ribbon(p, [(cx + side * 30, cy - 70), (cx + side * 74, cy - 112), (cx + side * 60 + 16, cy - 142), (cx + side * 118 - 10, cy - 176)], (16, 24, 22, 12), (.1 + n, .4 + n, 1.0 + n, 1.4 + n), n + 1, .12)
    q = np.hypot((X - cx) / 93, (Y - cy + 2) / 136)
    p.put(tone(clamp(.42 * np.sqrt(np.maximum(0, 1 - q * q)) - (X - cx) / 600), SILK, .8), q < 1)
    for n in range(8):  # wound round it like a bandage
        y = -104 + n * 30
        w = 94 * math.sqrt(max(0, 1 - ((y - 6) / 140) ** 2))
        t = 15 if n % 2 else -15
        ribbon(p, [(cx - w, cy + y - 16 - t), (cx - w * .66, cy + y + 6 - t * .6), (cx, cy + y + 16), (cx + w * .66, cy + y + 6 + t * .6), (cx + w, cy + y - 16 + t)],
               (9, 23, 27, 23, 9), (.42, .16, 0, -.16, -.42) if n not in (2, 5) else (.6, .84, 1, 1.16, 1.4), n + 11)
    light = (np.abs(X - cx) < 9 * (1 - np.abs(np.clip((Y - cy) / 54, -1, 1)))) & p.m
    a_.halo(p.m, (40, 210, 190), 12, .35)
    a_.put(p)
    a_.glow(light, (190, 255, 240), 5, .9)
    a_.glow(light, (120, 255, 230), 18, 1.2)
    b = Scene("alien_descent")
    cx, cy = 480, 250
    p, fire = veil_at(cx, cy, (0, .55, 0, 0, 0, .7, .34))
    slit = core(p, cx, cy)
    bits = Pic()
    for n, (x, y, L, q, w) in enumerate(((620, 90, 70, -60, 22), (700, 190, 54, -100, 18), (300, 70, 60, -110, 20), (560, 40, 40, -80, 14), (250, 150, 34, -50, 12), (740, 80, 30, -90, 10), (390, 40, 26, -120, 9), (660, 250, 24, -40, 8))):
        dx, dy = math.cos(math.radians(q)), math.sin(math.radians(q))
        here, _ = ribbon(bits, [(x - dx * L / 2, y - dy * L / 2), (x + dy * L * .16, y - dx * L * .16), (x + dx * L / 2, y + dy * L / 2)], (w * .8, w, w * .7), (n * .7, n * .7 + .5, n * .7 + .8), n + 40, .4, 0, True)
        fire |= here & ~shrink(here) & (noise(X / 6, Y / 6, n + 3) > .3)
    burning(b, p, bits, fire)
    b.glow(slit, (120, 255, 230), 8, .8)
    return [("WRAPPED UP: ITS SHIELD", a_), ("AT THE END: ALMOST BARE", b)]


# --- 7 Eden: a garden under glass ------------------------------------------------------------------
BLACK = ramp("04040a 0c0b16 181626 2a2740 46426a 7a74a8 c4c0ec ffffff")
LEAVES = {"oak": ("173c1c", "2c6a2a", "58a03c", "a4d85c"), "pine": ("0e2c22", "1c5038", "348458", "78c890"),
          "cherry": ("6a2448", "c05080", "f294b4", "ffdce8"), "gold": ("5c3410", "b06a1c", "eca838", "ffe488")}


def gloss(p, m, high, tones=BLACK):
    """Smooth black iron: dark, a bright line where the light falls, a dim one on the far side."""
    ys, xs = np.nonzero(m)
    box = np.s_[max(0, ys.min() - 2):ys.max() + 3, max(0, xs.min() - 2):xs.max() + 3]
    d = depth(m[box], high)
    h = blur_f(np.sqrt(np.maximum(0, 1 - (1 - d / high) ** 2)) * high, 1)
    gy, gx = np.gradient(h)
    n = np.sqrt(gx * gx + gy * gy + 1)
    L = (gx * .5 + gy * .66 + .56) / n  # the light comes from the upper left
    v = .1 + .2 * np.maximum(L, 0) + .85 * np.exp(-((L - .97) / .05) ** 2) + .3 * np.exp(-((L + .3) / .16) ** 2)
    full = np.zeros((VH, VW), F)
    full[box] = v
    p.put(tone(clamp(full, 0, .999), tones, .6), m)
    p.put(tones[0], m & ~shrink(m))


def tree(d, x, y, r, kind):
    c = [hexc(k)[:3] for k in LEAVES[kind]]
    d.ellipse((x - r + 2, y - r + 3, x + r + 3, y + r + 4), fill=(20, 44, 24))
    if kind == "pine":
        for k, q in enumerate((r, r * .68, r * .34)):
            d.polygon([(x + math.cos(i * math.tau / 7 + k) * q * (1 if i % 2 else .72), y - k + math.sin(i * math.tau / 7 + k) * q * (1 if i % 2 else .72)) for i in range(7)], fill=c[k])
        d.point((x - 1, y - 2), fill=c[3])
        return
    d.ellipse((x - r, y - r, x + r, y + r), fill=c[0])
    d.ellipse((x - r, y - r, x + r - 1.4, y + r - 1.4), fill=c[1])
    d.ellipse((x - r + .6, y - r + .4, x + r * .45, y + r * .4), fill=c[2])
    if r > 2.6:
        d.ellipse((x - r * .62, y - r * .7, x - r * .1, y - r * .2), fill=c[3])


def house(d, x, y, w, h, roof):
    c = {"red": ("7a1c1c", "c83c30", "f07850"), "blue": ("22345c", "3c5c98", "7ca4d8"), "straw": ("6a4818", "b08030", "e8c468")}[roof]
    d.rectangle((x + 2, y + 2, x + w + 2, y + h + 4), fill=(30, 48, 28))
    d.rectangle((x, y + h // 2, x + w, y + h + 2), fill=(250, 240, 220))
    d.rectangle((x + w // 2 - 1, y + h, x + w // 2, y + h + 2), fill=(92, 58, 40))
    d.rectangle((x + 1, y + h, x + 2, y + h + 1), fill=(255, 214, 110))
    d.rectangle((x - 1, y, x + w + 1, y + h - 1), fill=hexc(c[1])[:3])
    d.rectangle((x - 1, y, x + w + 1, y), fill=hexc(c[2])[:3])
    d.line((x - 1, y + h - 1, x + w + 1, y + h - 1), fill=hexc(c[0])[:3])
    for i in range(x, x + w + 1, 3):
        d.point((i, y + h // 2), fill=hexc(c[0])[:3])


GARDEN = (170, 116)  # half its size


def garden(cx, cy, burnt):
    """The land itself: a piece of the Earth stage, with what lives on it."""
    src = Image.open(os.path.join(SKETCHES, "ground_garden.png")).convert("RGB")
    im = Image.new("RGB", (VW, VH))
    ox, oy = cx - src.width // 2, cy - src.height // 2
    im.paste(src, (ox, oy))
    d = ImageDraw.Draw(im)
    rng = random.Random(12)
    px = src.load()
    for k, (x0, y0) in enumerate(((214, 176), (252, 70))):  # fields
        for i in range(9):
            col = ((226, 190, 84), (196, 156, 58)) if k else ((150, 196, 74), (112, 164, 56))
            d.line((ox + x0 + i * 4, oy + y0, ox + x0 + i * 4 + 9, oy + y0 + 26), fill=col[i % 2], width=2)
    todo = []
    for _ in range(330):
        x, y = rng.uniform(8, src.width - 8), rng.uniform(8, src.height - 8)
        r, g, b = px[int(x), int(y)]
        if b > g * .8 or r > g * 1.02:  # not in the water, not on sand or road
            continue
        wood = r + g + b < 250
        if wood or rng.random() < .3:
            kind = rng.choice(("oak", "pine", "pine", "oak")) if wood else rng.choice(("oak", "oak", "cherry", "gold", "cherry"))
            todo.append((y, x, rng.uniform(2.8, 5.2) if wood else rng.uniform(2.4, 4.2), kind))
    for y, x, r, kind in sorted(todo):
        tree(d, ox + x, oy + y, r, kind)
    for x, y, w, h, roof in ((160, 128, 11, 6, "red"), (182, 116, 9, 5, "blue"), (198, 134, 12, 6, "red"), (176, 146, 8, 5, "straw"), (142, 156, 9, 5, "red"), (216, 122, 8, 5, "straw"), (120, 118, 8, 5, "blue"), (244, 148, 10, 6, "red")):
        house(d, ox + x, oy + y, w, h, roof)
    for _ in range(14):  # sheep
        x, y = ox + rng.gauss(226, 12), oy + rng.gauss(166, 7)
        d.rectangle((x, y + 1, x + 3, y + 2), fill=(60, 110, 50))
        d.rectangle((x, y, x + 2, y + 1), fill=(255, 252, 240))
    c = np.asarray(im, F).copy()
    dead = tone(clamp(c.sum(2) / 760 + .02), ramp("0c0808 1c1210 34221a 523626 7a5638"))
    k = (burnt > .5 + (BAYER - .5) * .7)[..., None]
    c = np.where(k, dead, c)
    return c * (1 - clamp(burnt)[..., None] * .25)


def flame(sc, x, y, r, seed):
    """A tongue of fire, with its light."""
    n = noise(X / 3.2, Y / 5 + seed * 7, seed)
    h = (Y - y) / r
    w = clamp(1 + h * .42) * (h > -2.3) * (h < .75)
    v = clamp(1.15 - np.abs(X - x + np.sin(Y / 3 + seed) * 1.4) / (r * .62 * w + .01)) * w * (.62 + n * .8)
    m = v > .22
    sc.put(Pic().put(tone(clamp(v), FIRE, .5), m))
    sc.glow(m, (255, 130, 40), r * 1.4, .8)


def band(points, width, n=16):
    """The pixels of a bar along the points; width: half of it, along the way."""
    q = curve(points, n=n)
    im = Image.new("1", (VW, VH))
    d = ImageDraw.Draw(im)
    for (x, y), w in zip(q, np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(width)), width)):
        d.ellipse((x - w, y - w, x + w, y + w), fill=1)
    return np.array(im)


def scroll(x, y, r0, r1, a0, turn, n=13):
    """Points of a spiral round (x, y)."""
    return [(x + math.cos(math.radians(a0 + turn * k / n)) * (r0 + (r1 - r0) * (k / n) ** .8),
             y + math.sin(math.radians(a0 + turn * k / n)) * (r0 + (r1 - r0) * (k / n) ** .8)) for k in range(n + 1)]


IRON = (  # the left half of the setting: bars from the ring that end in spirals, their half widths, the lamp in the spiral,
    # and the leaves on it: where along the bar, which side, how long
    ([(-150, -30), (-176, -74)] + scroll(-232, -32, 52, 12, -78, -560, 17), (9, 8, 7, 6, 5, 4), (-232, -32, 7), ((.14, 1, 58), (.36, 1, 46))),
    ([(-146, 46), (-168, 74)] + scroll(-208, 106, 38, 9, -62, -520, 14), (8, 7, 6, 5, 3.5), (-208, 106, 5.5), ((.2, 1, 48), (.42, 1, 44))),
    ([(-92, -92), (-112, -124)] + scroll(-150, -120, 28, 7, -66, -480, 12), (7, 6, 5, 4, 3), (-150, -120, 4.5), ((.16, 1, 42), (.4, 1, 26))),
    ([(-88, 104), (-82, 130)] + scroll(-54, 142, 22, 6, 168, -420, 11), (6, 5, 4, 3, 2.5), (-54, 142, 3.5), ((.24, -1, 34),)),
    ([(-16, -118), (-14, -138)] + scroll(-34, -146, 17, 5, 10, -430, 10), (5, 4, 3.4, 2.6), (-34, -146, 3), ()))


def leaf_on(q, at, side, L):
    """A thorny leaf that grows out of a bar."""
    i = int(at * (len(q) - 1))
    t = q[min(i + 2, len(q) - 1)] - q[max(i - 2, 0)]
    a0 = math.atan2(t[1], t[0]) + side * .3
    pts = [q[i]]
    for k in range(4):
        pts.append(pts[-1] + np.array((math.cos(a0 + side * k * .16), math.sin(a0 + side * k * .16))) * L / 4)
    return pts, (3, 6, 5, 2.5, .4)


def shards(x, y, r, seed, n=17):
    """A hole in glass: all points and edges."""
    rng = random.Random(seed)
    return poly([(x + math.cos(math.tau * k / n) * q, y + math.sin(math.tau * k / n) * q) for k in range(n) for q in [r * (rng.uniform(.55, .8) if k % 2 else rng.uniform(.9, 1.2))]])


BROKEN = ((96, -14, 66, 3), (54, 62, 28, 4), (-52, -70, 11, 5)), ((-74, 24, 78, 6), (6, -62, 62, 7), (20, 30, 56, 8))


def eden_at(cx, cy, hurt=0):
    """-> layers from the bottom up: the setting, the land, the glass, the claws; then where the land burns and its lamps."""
    rx, ry = GARDEN
    e = np.hypot((X - cx) / rx, (Y - cy) / ry)
    iron, land, glass = Pic(), Pic(), np.zeros((VH, VW, 4), F)
    for pts, w, lamp, leaves in IRON:
        for side in (1, -1):
            q = curve(pts, n=12)
            for at, turn_, L in leaves:
                lp, lw = leaf_on(q, at, turn_, L)
                gloss(iron, band([(cx + x * side, cy + y) for x, y in lp], lw), 6)
            gloss(iron, band([(cx + x * side, cy + y) for x, y in pts], w), int(max(w)))
            d = np.hypot(X - cx - lamp[0] * side, Y - cy - lamp[1]) / lamp[2]
            iron.put(BLACK[0], d < 1.25)
            iron.put(tone(clamp(1.15 - np.hypot(X - cx - lamp[0] * side + 1, Y - cy - lamp[1] + 1) / lamp[2]), ramp("4a1488 8a34e8 c48aff f4e4ff ffffff")), d < 1)
    gloss(iron, band([(cx, cy - 112), (cx, cy - 146), (cx, cy - 178)], (5, 7, .5)), 5)
    inner = np.hypot((X - cx) / (rx + 3), (Y - cy) / (ry + 3)) < 1
    ring = (np.hypot((X - cx) / (rx + 14), (Y - cy) / (ry + 14)) < 1) & ~inner
    gloss(iron, ring, 6)
    for k in range(44):
        q = math.tau * (k + .5) / 44
        x, y = cx + math.cos(q) * (rx + 8.5), cy + math.sin(q) * (ry + 8.5)
        iron.put(rgb("9a5cf0"), np.hypot(X - x, Y - y) < 1.8)
        iron.put(rgb("ffffff"), np.hypot(X - x + .5, Y - y + .5) < .8)
    # its critical part hangs at the front like the drop of a brooch
    gloss(iron, poly(curve([(cx, cy + 118), (cx + 19, cy + 140), (cx + 16, cy + 158), (cx, cy + 184), (cx - 16, cy + 158), (cx - 19, cy + 140)], True, 8)), 7)
    eye = np.hypot(X - cx, (Y - cy - 146) * .92)
    iron.put(BLACK[0], eye < 13)
    iron.put(tone(clamp(1.1 - eye / 12), ramp("4a1488 8a34e8 c48aff f4e4ff ffffff")), eye < 11.5)
    pupil(iron, cx, cy + 146, 9, 2.6, "12021c")
    burnt, broken = np.zeros((VH, VW), F), np.zeros((VH, VW), bool)
    for group in BROKEN[:hurt]:
        for x, y, r, n in group:
            broken |= shards(cx + x, cy + y, r, n) & inner
            if r > 20:
                burnt = np.maximum(burnt, clamp(1.35 - np.hypot(X - cx - x, Y - cy - y) / r) * (.45 + noise(X / 9, Y / 9, n) * .9))
    c = garden(cx, cy, burnt)
    ember = (burnt > .62) & (noise(X / 2.2, Y / 2.2, 9) > .84)
    c[ember] = rgb("ff7a28")
    land.put(c * (1 - .5 * smooth(.9, 1.02, e))[..., None], inner)
    # the glass: a dome with ribs, a veil of light near its edge and two reflections
    a_ = .5 * smooth(.8, 1, e)
    line = np.zeros((VH, VW), bool)
    for k in (.36, .78):
        line |= np.abs(np.hypot((X - cx) / (rx * k), (Y - cy) / ry) - 1) * np.abs(X - cx) < .7 * k
        for side in (-1, 1):
            line |= np.abs(Y - (cy + side * k * ry * np.sqrt(np.maximum(0, 1 - ((X - cx) / rx) ** 2)))) < .6
    line |= (np.abs(X - cx) < .6) | (np.abs(Y - cy) < .6)
    turn = np.degrees(np.arctan2(Y - cy, X - cx))
    bow = lambda k, w, lo, hi: (np.abs(np.hypot((X - cx - 9) / (rx * k), (Y - cy - 8) / (ry * k)) - 1) < w) & (turn > lo) & (turn < hi)
    glass[..., :3] = rgb("cfeaff")
    glass[..., 3] = np.where(a_ > BAYER * .9 + .06, .3, 0)
    glass[line, 3] = .4
    glass[bow(.86, .034, -172, -104) | bow(.86, .02, -98, -86) | bow(.72, .017, -160, -122)] = (255, 255, 255, .8)
    ok = inner & ~broken
    glass[grow(broken) & ok] = (255, 255, 255, .95)
    im = Image.new("1", (VW, VH))  # cracks run on from the holes
    d = ImageDraw.Draw(im)
    rng = random.Random(3)
    for group in BROKEN[:hurt]:
        for x, y, r, n in group:
            for k in range(9):
                q, far = math.tau * (k + rng.random()) / 9, r * .8
                pts = [(cx + x + math.cos(q) * far, cy + y + math.sin(q) * far)]
                for _ in range(3):
                    q += rng.uniform(-.6, .6)
                    pts.append((pts[-1][0] + math.cos(q) * r * .3, pts[-1][1] + math.sin(q) * r * .3))
                d.line(pts, fill=1)
    glass[np.array(im) & ok] = (255, 255, 255, .7)
    glass[~ok] = 0
    claws = Pic()  # they hold it as the claws of a ring hold its stone
    for q in (-156, -124, -56, -24, 34, 146, 62, 118):
        q = math.radians(q)
        x0, y0, x1, y1 = cx + math.cos(q) * (rx + 18), cy + math.sin(q) * (ry + 18), cx + math.cos(q) * (rx - 24), cy + math.sin(q) * (ry - 22)
        gloss(claws, band([(x0, y0), (x0 * .5 + x1 * .5, y0 * .5 + y1 * .5), (x1, y1)], (8, 6.5, .6)), 8)
    lamps = [(cx + x, cy + y) for x, y in ((-108, -44), (108, -44), (-90, 56), (92, 56))]
    return iron, land, glass, claws, burnt, lamps


def eden_on(sc, cx, cy, hurt=1):
    iron, land, glass, claws, burnt, lamps = eden_at(cx, cy, hurt)
    sc.shadow(iron.m | land.m, 1)
    sc.halo(land.m, (120, 220, 160), 16, .3)
    sc.put(iron)
    sc.put(land)
    alive = land.m & (burnt < .4)
    # a cloud of its own, with rain and a rainbow
    if hurt < 2:
        arc_ = np.hypot(X - cx + 34, Y - cy - 74)
        hue = ramp("ff5a5a ffa040 ffe060 70e070 50b0ff 7a70ff c070ff")
        on = (arc_ > 84) & (arc_ < 98) & (Y < cy + 40) & (X < cx + 24) & alive & (BAYER > .3)
        sc.c[on] = lerp(sc.c[on], hue[((98 - arc_[on]) / 2).astype(int).clip(0, 6)], .5)
        h = cumulus(cx - 62, cy - 50, 62, 3)
        under = shift(h > 0, 9, 20) & land.m
        sc.dim(under, .72)
        rain = shift(h > 6, 4, 18) & ((X + Y * .35 + noise(X / 3, Y * 0, 3) * 9) % 6 < 1) & ((Y + X * 3.1) % 11 < 7) & land.m
        sc.c[rain] = lerp(sc.c[rain], rgb("d8f0ff"), .75)
        gy, gx = np.gradient(h)
        sc.put(Pic().put(tone(clamp(.72 + (gx * .5 + gy * .62) * .3), CLOUDS["noon"], .8), h > 0))
    for x, y in lamps:
        near = np.hypot(X - x, Y - y)
        sc.c += (land.m * .3 * np.exp(-(near / 38) ** 2))[..., None] * rgb("ffe8a0")
    return glass, claws, burnt, lamps, land


def spill(sc, cx, cy):
    """The lake runs over the rim."""
    x0 = X - cx + 84
    top = cy + (GARDEN[1] + 1) * np.sqrt(np.maximum(0, 1 - ((X - cx) / (GARDEN[0] + 1)) ** 2)) - 7
    fall = clamp((Y - top) / 104)
    streak = noise((x0 + fall * 8) / 1.7 + 30, Y / 16, 6) * .7 + noise(x0 / 4 + 9, Y / 6, 7) * .3
    m = (np.abs(x0 + fall * 8) < 10 + fall * 12) & (Y > top) & (fall < 1) & (streak > fall * .8 - .04 + np.abs(x0 + fall * 8) / 100)
    sc.put(Pic().put(tone(clamp(streak * .75 + fall * .5 - .02), ramp("2c6ca4 4a90c8 7cc0ec b8e4fa eefbff ffffff"), .8), m))


def eden():
    sc = Scene("alien_wastes")
    cx, cy = 480, 180
    glass, claws, burnt, lamps, land = eden_on(sc, cx, cy)
    for n, (x, y, r) in enumerate(((84, -30, 10), (112, -4, 14), (72, 4, 9), (128, -30, 9), (56, 60, 9), (100, 24, 8))):
        flame(sc, cx + x, cy + y, r, n + 2)
    eden_top(sc, glass, claws, lamps)
    spill(sc, cx, cy)
    # air and leaves rush out of the hole
    rng = random.Random(9)
    im = Image.fromarray(np.clip(sc.c, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(34):
        k, y = rng.random(), rng.uniform(-44, 40)
        pts = [(cx + 112 + t * 26 + k * 50, cy + y + (t * t * 3.4 + t * 5) * (1 + y / 60)) for t in range(3 + int(k * 6))]
        d.line(pts, fill=(226, 244, 255, 100))
    for i in range(330):
        k = rng.random() ** .8
        x = cx + 90 + k * 300 + rng.gauss(0, 14)
        y = cy - 6 + k * k * 190 + rng.gauss(0, 14 + 52 * k)
        c = rng.choice(((148, 214, 84), (88, 160, 60), (242, 148, 180), (255, 220, 232), (236, 168, 56), (52, 132, 88)))
        r, q = rng.choice((1.4, 2, 2.6, 3.2)), rng.uniform(0, math.pi)
        dx, dy = math.cos(q) * r, math.sin(q) * r
        d.polygon([(x - dx, y - dy), (x - dy * .55, y + dx * .55), (x + dx, y + dy), (x + dy * .55, y - dx * .55)], fill=c + (255,))
        d.line((x - dx, y - dy, x, y), fill=tuple(min(255, v + 50) for v in c) + (255,))
    sc.c = np.asarray(im, F).copy()
    for x, y in ((-226, 64), (-238, 128), (-196, 178), (-150, 226), (-206, 252)):
        sc.ball(cx + x, cy + y)
    sc.me(420, 476)
    sc.gun(428, 436, .46, 6)
    return sc


def eden_top(sc, glass, claws, lamps, on=(1, 1, 1, 1)):
    """What lies over the land: the glass, the lamps that hang under it, the claws."""
    sc.c = lerp(sc.c, glass[..., :3], glass[..., 3:])
    for (x, y), k in zip(lamps, on):
        near = np.hypot(X - x, Y - y)
        sc.c[near < 10] = BLACK[1]
        sc.c[near < 8.5] = tone(clamp((1.2 if k else .5) - near / 10), ramp("ff9a30 ffd060 fff0b0 ffffff") if k else BLACK)[near < 8.5]
        if k:
            sc.glow(near < 8, (255, 200, 110), 12, .9)
    sc.put(claws)


def eden_states():
    out = []
    for t, hurt in (("WHOLE: THE ONLY GREEN FOR MILES", 0), ("AT THE END: ASH UNDER BROKEN GLASS", 2)):
        sc = Scene("alien_wastes")
        glass, claws, burnt, lamps, land = eden_on(sc, 480, 176, hurt)
        if hurt:
            for n, (x, y, r) in enumerate(((-74, 24, 12), (20, -56, 11), (96, 4, 12), (36, 50, 9), (-110, -8, 8), (-30, 64, 8), (124, -26, 8))):
                flame(sc, 480 + x, 176 + y, r, n + 2)
        eden_top(sc, glass, claws, lamps, (0, 0, 1, 0) if hurt else (1, 1, 1, 1))
        if not hurt:
            spill(sc, 480, 176)
        out.append((t, sc))
    return out


# --- 8 Seraph: light -------------------------------------------------------------------------------
HOLY = ramp("5a1430 94283c d05a3c f49a40 ffcc62 ffeaa0 fffbe0 ffffff")
WRATH = ramp("1e0410 4a0818 86101e c8202a f44a3c ff8c68 ffd0b0 ffffff")
PLUME = ramp("6c2a86 b03c94 e85a90 ff8a84 ffb874 ffdc84 fff4c0 ffffff")


def turned(rx, rz):
    """Two directions that span a ring's plane: tipped back rx degrees, then turned rz in the picture."""
    p, q = math.radians(rx), math.radians(rz)
    e1 = np.array((math.cos(q), math.sin(q), 0))
    e2 = np.array((-math.sin(q) * math.cos(p), math.cos(q) * math.cos(p), math.sin(p)))
    return e1, e2, np.cross(e1, e2)


class Round:
    """Things drawn in depth: the nearest one wins."""

    def __init__(self):
        self.p, self.z = Pic(), np.full((VH, VW), -1e9, F)

    def splat(self, x, y, z, c):
        ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
        ok = (ix >= 0) & (ix < VW) & (iy >= 0) & (iy < VH)
        ix, iy, z, c = ix[ok], iy[ok], z[ok], c[ok]
        ok = z > self.z[iy, ix]
        ix, iy, z, c = ix[ok], iy[ok], z[ok], c[ok]
        o = np.argsort(z, kind="stable")
        self.p.c[iy[o], ix[o]], self.z[iy[o], ix[o]], self.p.m[iy, ix] = c[o], z[o], True


def wheel(r, cx, cy, R, half, lean, tip, spin, n, look, gaps=(), dead=(), tones=HOLY):
    """A ring full of eyes, turning in space. look: where its eyes look; gaps: arcs that are gone (from, to, in degrees);
    dead: which eyes are shot out. -> where its open eyes are."""
    e1, e2, e3 = turned(*tip)
    th = np.arange(0, math.tau, .42 / (R + half))[:, None]
    v = np.arange(-1, 1.001, .42 / half)[None, :]
    q = math.radians(lean)  # how much the band stands up from the ring's plane
    way = lambda a_: np.cos(a_)[..., None] * e1 + np.sin(a_)[..., None] * e2
    tangent = lambda a_: -np.sin(a_)[..., None] * e1 + np.cos(a_)[..., None] * e2
    side = way(th) * math.cos(q) + e3 * math.sin(q)
    pos = way(th) * R + side * (v * half)[..., None]
    nrm = np.cross(tangent(th), side)
    near = pos[..., 2] > 0
    lit = np.abs((nrm * np.array((-.45, -.62, .64))).sum(-1))
    cell = math.tau / n
    k = np.floor((th + spin) / cell).astype(int) % n
    su, sv = ((th + spin) % cell - cell / 2) * R, v * half
    b = .4 + .16 * clamp(.5 + pos[..., 2] / (R * 2)) + .3 * lit
    b = np.where(np.abs(v) > .88, .97, np.where(np.abs(v) > .74, .2, b))
    b = b - .22 * ((np.abs(np.abs(su) - cell * R / 2) < 1.2) & (np.abs(v) < .7)) - .14 * ~near
    col = tone_at(b, pos, cx, cy, tones)
    w, h = min(cell * R * .4, half * 1.6), half * .66
    lid = 1 - np.minimum(1, np.abs(su) / w) ** 1.8
    ang = (np.arange(n) + .5) * cell - spin
    at = way(ang) * R
    aim = np.array((look[0] - cx, look[1] - cy, 60.0)) - at
    far = np.linalg.norm(aim, axis=1)
    rad = way(ang) * math.cos(q) + e3 * math.sin(q)
    ou, ov = (aim * tangent(ang)).sum(1) / far * w * .5, (aim * rad).sum(1) / far * h * .4
    ball = np.abs(sv) < h * lid
    line = (np.abs(sv) < h * lid + 1.7) & ~ball & (np.abs(su) < w + 2)
    iris = np.hypot(su - ou[k], sv - ov[k])
    col[line] = tones[0]
    col[ball] = rgb("fffdf4")
    for lim, c in ((.86, tones[2]), (.66, tones[4]), (.36, rgb("1a0410"))):
        col[ball & (iris < h * lim)] = c
    shot = (ball | line) & np.isin(k, list(dead))
    col[shot] = rgb("14040c")
    keep = ~(shot & (np.hypot(su / w, sv / h) < .6))
    deg = np.degrees(th) % 360
    for lo, hi in gaps:
        rag = noise(v * half / 2.2 + 30, th * 0, int(lo) + 7) * 9
        keep &= ~((deg > lo + rag) & (deg < hi - rag))
    pts = pos[keep]
    r.splat(cx + pts[:, 0], cy + pts[:, 1], pts[:, 2], col[keep])
    flat = np.abs(np.cross(tangent(ang), rad)[:, 2])
    return [(cx + at[i][0], cy + at[i][1]) for i in range(n) if i not in dead and flat[i] > .3 and at[i][2] > -R * .3
            and not any(lo - 6 < math.degrees(ang[i]) % 360 < hi + 6 for lo, hi in gaps)]


def tone_at(b, pos, cx, cy, tones):
    ix, iy = np.floor(cx + pos[..., 0]).astype(int) % 4, np.floor(cy + pos[..., 1]).astype(int) % 4
    return tones[np.clip(np.floor(b * len(tones) + (BAYER[iy, ix] - .5) * .8), 0, len(tones) - 1).astype(int)].copy()


def feather(p, x, y, ang, L, w, bend, seed, tones=PLUME, left=1.0):
    """One feather of light: white at the root, rose and gone at the tip."""
    q, bend = math.radians(ang), math.radians(bend)
    n = 26
    pts = [(x, y)]
    for i in range(n):
        a_ = q + bend * i / n
        pts.append((pts[-1][0] + math.cos(a_) * L / n, pts[-1][1] + math.sin(a_) * L / n))
    c = np.array(pts)
    pad = w + 4
    x0, y0 = np.maximum((c.min(0) - pad).astype(int), 0)
    x1, y1 = np.minimum((c.max(0) + pad).astype(int), (VW, VH))
    if x1 <= x0 or y1 <= y0:
        return
    bx, by = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
    best, s, t = np.full(bx.shape, 1e9, F), np.zeros(bx.shape, F), np.zeros(bx.shape, F)
    for i in range(n):
        (ax, ay), (dx, dy) = c[i], c[i + 1] - c[i]
        h = clamp(((bx - ax) * dx + (by - ay) * dy) / (dx * dx + dy * dy))
        ex, ey = bx - ax - dx * h, by - ay - dy * h
        d = np.hypot(ex, ey)
        m = d < best
        best[m], s[m], t[m] = d[m], ((i + h) / n)[m], (np.sign(ex * dy - ey * dx) * d)[m]
    wide = w * np.minimum(1, .3 + s * 1.9) * np.sqrt(1 - clamp((s - .55) / .45) ** 2.4)
    barb = noise((s * L - np.abs(t) * .9) / 2.2 + 40, np.sign(t) * 4 + 20, seed)
    m = (np.abs(t) < wide) & (s < left)
    m &= ~((barb > .86) & (np.abs(t) > wide * .5))
    v = 1.04 - s * .7 + (barb - .5) * .12 - .12 * t / (wide + .1)
    v = np.where(np.abs(t) < .8, v + .14, v)
    m &= (1.1 - s) * 2.6 > BAYER[y0:y1, x0:x1]
    box = np.s_[y0:y1, x0:x1]
    edge = m & ~shrink(m) & (s > .06)
    col = tone_box(clamp(v, 0, .999), tones, box)
    col[edge] = tone_box(clamp(v - .26, 0, .999), tones, box)[edge]
    p.c[box][m] = col[m]
    p.m[box] |= m


def tone_box(v, tones, box):
    n = len(tones)
    return tones[np.clip(np.floor(v * n + (BAYER[box] - .5) * .8), 0, n - 1).astype(int)]


WINGS = (  # the left ones: the arm the feathers grow on; which way they point and how long they are, from the body to the tip
    (((-30, -52), (-62, -80), (-106, -92), (-146, -82)), (-94, -134, -164), (52, 76, 104), 11, 22),
    (((-34, 50), (-60, 74), (-94, 86), (-128, 80)), (86, 122, 158), (48, 70, 96), 10, -20),
    (((-62, 10), (-104, -20), (-144, -28), (-178, -10)), (148, 172, 196), (62, 84, 92), 12, 16))


def seraph_wings(cx, cy, gone=None, tones=PLUME, count=11):
    """Three pairs, each of three rows of feathers. gone: how much is left of some of them, by wing, side, row and number."""
    p = Pic()
    for n, (arm, turn, long_, w, bend) in enumerate(WINGS):
        q = curve(arm, n=12)
        for side in (1, -1):
            for row, k in enumerate((1, .6, .3)):
                for i in range(count):
                    f = (i + row * .33) / (count - 1 + row * .33)
                    left = (gone or {}).get((n, side, row, i), 1)
                    if left <= 0:
                        continue
                    x, y = q[int(f * (len(q) - 1))]
                    a_, L = (np.interp(f, (0, .5, 1), v) for v in (turn, long_))
                    feather(p, cx + x * side, cy + y, a_ if side > 0 else 180 - a_, L * k + 16, w * (1, .86, .7)[row], bend * side * (1 - row * .3), n * 40 + i + row * 7, tones, left)
    return p


def big_eye(r, cx, cy, R, look, tones=HOLY, iris_=ramp("7a2408 c85a10 f49a20 ffd050 fff0a8")):
    d = np.hypot(X - cx, Y - cy)
    m = d < R
    z = np.sqrt(np.maximum(0, R * R - d * d))
    v = clamp(.62 + .38 * z / R - (X - cx + Y - cy) / R * .1)
    c = tone(v, ramp("f0a070 ffd0a0 fff0d0 fffdf4 ffffff"), .8)
    q = math.atan2(look[1] - cy, look[0] - cx)
    ix, iy = cx + math.cos(q) * R * .2, cy + math.sin(q) * R * .2
    e = np.hypot(X - ix, Y - iy)
    spoke = noise(np.arctan2(Y - iy, X - ix) * 7 + 30, e / 9, 5)
    ir = R * .62
    c = np.where((e < ir)[..., None], tone(clamp(.95 - e / ir * .72 + (spoke - .5) * .5), iris_), c)
    c = np.where(((e < ir) & (e > ir - 1.6))[..., None], iris_[0], c)
    slit = m & (np.abs(X - ix) < R * .15 * (1 - ((Y - iy) / (ir * .86)) ** 2)) & (np.abs(Y - iy) < ir * .86)
    r.p.night |= slit
    c = np.where(slit[..., None], rgb("14020a"), c)
    c = np.where((np.hypot(X - ix + R * .24, Y - iy + R * .28) < R * .1)[..., None], rgb("ffffff"), c)
    m2 = m & (z > r.z)
    r.p.put(c, m2)
    r.z[m2] = z[m2]
    r.p.put(tones[1], m2 & (d > R - 1.3))


def city_light(sc, cx, cy, warm=(1.5, 1.02, .5), k=1.0):
    """It has no shadow: the city under it lies in its light."""
    far = np.hypot(X - cx, (Y - cy - 40) * 1.15)
    g = np.exp(-(far / 240) ** 2)[..., None] * k
    sc.c *= .7 + g * 1.9 * np.array(warm, F)


def rays(sc, cx, cy, col, k=1.0):
    """The glory round it: thin rays, long and short."""
    turn, far = np.arctan2(Y - cy, X - cx), np.hypot(X - cx, Y - cy)
    n = 96
    i = np.floor(turn / math.tau * n).astype(int) % n
    L = 190 + 130 * np.random.default_rng(4).random(n)[i] * np.where(i % 2, .5, 1)
    thin = np.abs((turn / math.tau * n) % 1 - .5) * far * math.tau / n
    on = (thin < .8) & (far > 60) & (far < L) & (1.1 - far / L > BAYER * .9)
    sc.c[on] = lerp(sc.c[on], rgb(col), .6 * k)


def beam(sc, x0, y0, x1, y1, cols, w=8, k=0):
    """Light that burns along a line."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    h = ((X - x0) * dx + (Y - y0) * dy) / (L * L)
    d = np.abs((X - x0) * dy - (Y - y0) * dx) / L
    on = (h > 0) & (h < 1)
    for f, col, al in zip((1, .7, .45, .23), cols, (.35, .7, 1, 1)):
        m = on & (d < w * f * (1 + .16 * np.sin(h * L / 5 + k)))
        sc.c[m] = lerp(sc.c[m], rgb(col), al)
    sc.glow(on & (d < w * .5), rgb(cols[1]), 10, .6)


def burst(sc, x, y, r, cols=("ff9a50", "ffe28a", "ffffff")):
    q, far = np.arctan2(Y - y, X - x), np.hypot(X - x, Y - y)
    for k, col in zip((1, .66, .4), cols):
        sc.c[far < r * k * (.32 + .68 * np.abs(np.cos(q * 4 + 1.2)) ** 7)] = rgb(col)
    sc.glow(far < r * .6, rgb(cols[0]), 16, .9)


def seraph_on(sc, cx, cy, aim, hurt=1):
    """-> where its open eyes are."""
    rng = random.Random(5)
    gone = {}
    if hurt == 1:
        gone = {(2, -1, 0, 6): .3, (2, -1, 0, 7): 0, (2, -1, 0, 8): .4, (2, -1, 1, 7): 0, (0, -1, 0, 8): 0, (0, -1, 0, 9): .35, (0, -1, 0, 10): 0, (1, -1, 0, 9): 0, (2, -1, 0, 10): 0, (2, 1, 0, 9): .4}
    elif hurt == 2:
        for n in range(3):
            for side in (1, -1):
                for row in range(3):
                    for i in range(11):
                        gone[n, side, row, i] = rng.choice((0, 0, 0, .3, .5, 1)) if row else rng.choice((0, 0, 0, 0, 0, .35, 1))
    red = hurt == 2
    city_light(sc, cx, cy, (1.7, .42, .36) if red else (1.5, 1.02, .5))
    rays(sc, cx, cy, "ff5a4a" if red else "ffdc9a", .7 if red else 1)
    wings = seraph_wings(cx, cy, gone, ramp("3a0a2a 701030 a81c30 e04438 ff7a50 ffb080 ffe0c0 ffffff") if red else PLUME)
    sc.halo(wings.m, (255, 60, 50) if red else (255, 150, 90), 18, .4)
    sc.put(wings)
    sc.light += blur(wings.c * wings.m[..., None], 8) * .1
    r = Round()
    if not red:
        seen = wheel(r, cx, cy, 142, 14, 24, (56, -12), .1, 16, aim, ((300, 338),) if hurt else (), (1, 9) if hurt else ())
        seen += wheel(r, cx, cy, 104, 12, 24, (54, 62), .3, 13, aim, (), (4,) if hurt else ())
        seen += wheel(r, cx, cy, 70, 9, 24, (52, 124), .2, 11, aim)
        big_eye(r, cx, cy, 38, aim)
    else:
        dead = [i for i in range(16) if i not in (4,)]
        seen = wheel(r, cx, cy, 142, 14, 24, (56, -12), .1, 16, aim, ((0, 62), (112, 196), (232, 300), (322, 360)), dead, WRATH)
        seen += wheel(r, cx, cy, 104, 12, 24, (54, 62), .3, 13, aim, ((30, 150), (196, 262), (296, 350)), range(13), WRATH)
        seen += wheel(r, cx, cy, 70, 9, 24, (52, 124), .2, 11, aim, ((60, 170), (230, 330)), range(11), WRATH)
        big_eye(r, cx, cy, 38, aim, WRATH, ramp("2a0208 86101e e02a2a ff6a4a ffd0a0"))
    sc.c[grow(r.p.m, 2) & ~r.p.m] *= .5
    sc.put(r.p)
    sc.light += blur(r.p.c * r.p.m[..., None], 5) * .16
    return seen


def loose_feathers(sc, places, tones=PLUME, trail="ffd48a", glow=(255, 160, 110)):
    """Feathers fall like falling stars."""
    p = Pic()
    for n, (x, y, q, L) in enumerate(places):
        t = math.radians(q)
        for k in range(1, 26):
            m = np.hypot(X - x + math.cos(t) * k * 3.4, Y - y + math.sin(t) * k * 3.4) < 1.7 - k * .05
            sc.c[m] = lerp(sc.c[m], rgb(trail), .8 * (1 - k / 26))
        feather(p, x, y, q, L, 8, 14, n + 3, tones)
    sc.halo(p.m, glow, 7, .7)
    sc.put(p)


def seraph():
    sc = Scene("alien_city")
    cx, cy = 480, 180
    aim = (356, 448)
    seen = seraph_on(sc, cx, cy, aim)
    # a thread from every open eye; then light burns along some of them
    for k, (x, y) in enumerate(sorted(seen)):
        dx, dy = aim[0] - x, aim[1] - y
        if k % 6 == 2:
            beam(sc, x, y, *aim, ("c03878", "ff9a50", "ffe28a", "ffffff"), 8, k)
        elif abs((cx - x) * dy - (cy - y) * dx) > 44 * math.hypot(dx, dy):  # not across the great eye
            h = ((X - x) * dx + (Y - y) * dy) / (dx * dx + dy * dy)
            m = (h > 0) & (h < 1) & (np.abs((X - x) * dy - (Y - y) * dx) < .65 * math.hypot(dx, dy))
            sc.c[m] = lerp(sc.c[m], rgb("ffd880"), .7)
    burst(sc, *aim, 34)
    loose_feathers(sc, ((712, 282, 118, 62), (776, 216, 100, 54), (664, 352, 134, 50), (838, 320, 108, 46), (740, 408, 126, 40), (600, 430, 140, 30), (880, 424, 112, 30)))
    sc.me(262, 474)
    sc.gun(272, 434, .5, 4)
    return sc


def seraph_states():
    a_ = Scene("alien_city")
    seraph_on(a_, 480, 172, (480, 700), 0)
    b = Scene("alien_city")
    for x, y in sorted(seraph_on(b, 480, 172, (560, 420), 2)):
        beam(b, x, y, 560, 420, ("5a0818", "d8301c", "ff9a6a", "fff0e0"), 6)
    loose_feathers(b, ((300, 250, 100, 40), (250, 190, 84, 34), (690, 236, 112, 40), (720, 150, 96, 34), (640, 290, 120, 30)), ramp("3a0a2a 701030 a81c30 e04438 ff7a50 ffb080 ffe0c0 ffffff"), "ff8a6a", (255, 70, 50))
    return [("WHOLE: 40 EYES OPEN", a_), ("AT THE END: THE EYE ALONE", b)]


# --- the sheets ------------------------------------------------------------------------------------
BOSSES = [  # name, stage, what it is made of, its colours, two places in the scene worth a closer look
    ("rosette", "OCEAN", "STAINED GLASS", "08080e 2a2a38 d02436 ffc94a 2468dc 9048d8 24b8cc fff0b0", ((438, 126), (612, 110))),
    ("dazzle", "EARTH", "OPTICAL ILLUSION", "0a0a10 1a1a22 f6f1e8 bdb8b0 5c0610 cc1824 f43a34 ff8a68", ((436, 138), (612, 98))),
    ("glyph", "CLOUDS", "WET INK", "050509 191924 44445a b8b8cc 8c0c1c d41c30 ff6a60 fff2e4", ((438, 146), (226, 72))),
    ("quicksilver", "EDGE OF SPACE", "LIQUID METAL", "01020a 102a62 5494e0 c0e2fc ffffff 94bae4 f49a48 ffe9b0", ((400, 106), (458, 160))),
    ("elsewhere", "SPACE", "A HOLE IN SPACE", "1450b4 51a6ee c4e8fa ffffff 4aa848 fcbc68 bc3448 101e4a", ((438, 216), (662, 214))),
    ("veil", "ALIEN DESCENT", "SILK", "07303a 107a7c 48d4c4 e6fff6 5a340a c08a2e fbdc84 ff8a28", ((428, 226), (252, 210))),
    ("eden", "ALIEN WASTES", "A STOLEN GARDEN", "0c0b16 46426a 8a34e8 2c6a2a a4d85c f294b4 5aa4d8 ffd060", ((432, 148), (536, 128))),
    ("seraph", "ALIEN CITY - FINAL", "LIGHT", "ffffff ffeaa0 ffcc62 f49a40 e85a90 b03c94 c8202a 14020a", ((436, 152), (328, 140)))]
BACK, GAP = (10, 11, 18), 6


def picture(sc):
    return Image.fromarray(sc.render().astype(np.uint8))


def few(im):
    """Fewer shades: a smaller file."""
    return im.point(lambda v: min(255, (v + 4) // 8 * 8))


def sheet(job):
    """One boss: its scene, its colours, two close-ups, and what becomes of it."""
    i, folder = job
    name, stage, of, colours, close = BOSSES[i]
    fight = picture(globals()[name]())
    states = [(t, picture(sc)) for t, sc in globals()[name + "_states"]()]
    side, pw, ph, cap = 252, 609, 326, 26
    im = Image.new("RGB", (VW + side + GAP * 3, VH + GAP * 2 + (ph + cap + GAP) * (len(states) // 2)), BACK)
    im.paste(fight, (GAP, GAP))
    d = ImageDraw.Draw(im)
    x, y = VW + GAP * 2, GAP + 2
    big(d, x, y, "%d %s" % (i + 1, name), YELLOW, 3 if len(name) < 8 else 2)
    text(d, x, y + 36, stage, CYAN, 2)
    text(d, x, y + 58, of, WHITE, 2)
    for k, c in enumerate(colours.split()):
        d.rectangle((x + k % 8 * 31, y + 84, x + k % 8 * 31 + 28, y + 112), fill=hexc(c)[:3], outline=SLATE[:3])
    for k, (cx, cy) in enumerate(close):
        im.paste(fight.crop((cx, cy, cx + side // 3, cy + 69)).resize((side, 207), Image.NEAREST), (x, VH + GAP - 207 * (2 - k) - GAP * (1 - k)))
    for k, (t, p) in enumerate(states):
        at = GAP + k % 2 * (pw + GAP), VH + GAP * 2 + k // 2 * (ph + cap + GAP)
        im.paste(p.crop((480 - pw // 2, 4, 480 - pw // 2 + pw, 4 + ph)), at)
        text(d, at[0] + 2, at[1] + ph + 6, t, MIST, 2)
    out = os.path.join(folder, "boss_max_%s.png" % name)
    few(im).save(out, optimize=True)
    return i, fight.resize((VW // 2, VH // 2), Image.BOX).tobytes()


def overview(small, folder):
    """All eight at half their size."""
    w, h, cap = VW // 2, VH // 2, 30
    im = Image.new("RGB", (GAP * 3 + w * 2, GAP + (h + cap + GAP) * 4), BACK)
    d = ImageDraw.Draw(im)
    for i, raw in small:
        name, stage, of = BOSSES[i][:3]
        x, y = GAP + i % 2 * (w + GAP), GAP + i // 2 * (h + cap + GAP)
        im.paste(Image.frombytes("RGB", (w, h), raw), (x, y))
        n = big(d, x + 2, y + h + 7, "%d %s" % (i + 1, name), YELLOW, 2)
        text(d, x + n + 14, y + h + 11, of, WHITE, 1)
        text(d, x + w - len(stage) * 6 - 4, y + h + 11, stage, CYAN, 1)
    few(im).save(os.path.join(folder, "boss_concepts_max.png"), optimize=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    known = [b[0] for b in BOSSES]
    folder = args.pop() if args and args[-1] not in known else SKETCHES
    if args and folder == SKETCHES:
        sys.exit("some of them only: name a folder as well, the overview has all eight")
    os.makedirs(folder, exist_ok=True)
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        done = pool.map(sheet, [(i, folder) for i, n in enumerate(known) if not args or n in args], 1)
    if not args:
        overview(done, folder)
    print("%d sheets written" % len(done))
