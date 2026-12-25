"""Concept sheet of eight bosses that were not chosen (their plan is gone): each in its stage at the game's true size (960x540), doing
what makes it special, with its part mask under it. Hard-surface style (tools/hs.py), front = bottom.
run: python tools/boss_extra_sketches.py -> docs/todo/sketches/boss_concepts_extra.png
     python tools/boss_extra_sketches.py roc icarus out.png -> only those, into a file of your own
Sketches only: nothing here is used by the game."""
import colorsys
import math
import os
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import hs
import weapon_sketches as ws
from boss_sketches import slab, tank, turret
from gen_ships import arc_poly, box, pol
from weapon_sketches import CYAN, INK, MIST, ORANGE, RED, REPO, SLATE, WHITE, YELLOW, Ship, a, big, hexc, off, text

SKETCHES = os.path.join(REPO, "docs", "todo", "sketches")
VW, VH = 960, 540  # the game's screen
STRIP = 150  # caption under a scene
SHOT = hexc("ff4d6d")
hs.RAMPS["wood"] = ["#120a08", "#2a1812", "#46291b", "#663d26", "#885636", "#aa744a", "#ca9a68", "#ecc894"]
hs.RAMPS["rock"] = ["#0e0b0c", "#1f1a1a", "#352c2a", "#4d423d", "#6a5c53", "#8b7a6d", "#b2a08e", "#dccdb8"]
hs.RAMPS["petal"] = ["#1a0716", "#3a0f30", "#641c50", "#932f70", "#c04c8c", "#e078a8", "#f4aac6", "#ffe2ec"]
PLASMA, VIOLET, PINK = hexc("7ae4ff"), hexc("c48aff"), hexc("ff9a8a")


# --- bodies --------------------------------------------------------------------------------------
class Body(hs.Canvas):
    """One pixel body: a canvas that also keeps its guns and the part regions that go on last (as boss_sketches.Cv)."""

    def __init__(self, w, h):
        super().__init__(w, h)
        self.post, self.guns = [], []

    def mx(self, x):
        return self.w - 1 - x

    def sym(self, left):
        return left + [(self.mx(x), y) for x, y in reversed(left)]

    def add(self, kind, g, mat=None, h=2.0, bevel=2.0, profile="bevel", solid=True, part=None, width=1, mirror=False):
        """hs.Canvas.add, working only on the box round the shape: these canvases are big."""
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            im = Image.new("L", (self.w, self.h), 0)
            d = ImageDraw.Draw(im)
            if kind == "line":
                d.line(geom, fill=255, width=width)
            else:
                {"poly": d.polygon, "ellipse": d.ellipse, "rect": d.rectangle}[kind](geom, fill=255)
            at = im.getbbox()
            if not at:
                continue
            small = hs.Canvas(at[2] - at[0], at[3] - at[1])
            px = im.crop(at).load()
            m = [[px[x, y] > 0 for x in range(small.w)] for y in range(small.h)]
            dist = small._dist(m) if profile != "flat" else m
            for y in range(small.h):
                S, H, M = (row[y + at[1]] for row in (self.S, self.H, self.M))
                for x in range(small.w):
                    X = x + at[0]
                    if not m[y][x] or not solid and not S[X]:
                        continue
                    t = dist[y][x] / bevel
                    k = min(t, 1) if profile == "bevel" else math.sqrt(1 - (1 - min(t, 1)) ** 2) if profile == "dome" else t if profile == "ridge" else 1
                    H[X] += h * k
                    S[X] = True
                    if mat:
                        M[X] = mat
                    if part:
                        self.P[y + at[1]][X] = part

    def finish(self):
        for kind, g, p in self.post:
            self.assign(kind, g, p)
        self.img, self.map = self.render(), self.mask()
        self.steel()
        return self

    def at(self, x, y):
        return self.parts[max(self.P[y][x], 1) - 1]

    def cells(self):
        return [(x, y) for y in range(self.h) for x in range(self.w) if self.S[y][x]]

    def steel(self):
        """Plates look as in the game (destructible._style_plates): dark outline, bright steel face."""
        px = self.img.load()
        old = {(x, y): px[x, y] for x, y in self.cells() if self.at(x, y).get("armor")}
        for (x, y), c in old.items():
            rim = any((x + dx, y + dy) not in old for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            k = min(1.0, 0.35 + sum(c[:3]) / 765 * 0.9)
            px[x, y] = (26, 28, 38, 255) if rim else tuple(int(p + (q - p) * k) for p, q in ((92, 199), (102, 209), (120, 222))) + (255,)

    def mask(self):
        """Part colours; tanks = checker, plates = hatched grey, critical = white-hot, guns = red."""
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = im.load()
        cols = [(235, 235, 235)] + [tuple(int(v * 255) for v in colorsys.hsv_to_rgb((i * 0.381966) % 1, .7, .95)) for i in range(1, len(self.parts))]
        for x, y in self.cells():
            p, c = self.at(x, y), cols[max(self.P[y][x], 1) - 1]
            if p.get("armor"):
                c = (150, 160, 175) if (x + y) % 6 > 1 else (90, 95, 110)
            elif p.get("explosive"):
                c = (255, 60, 30) if (x // 4 + y // 4) % 2 else (255, 200, 40)
            elif p.get("critical"):
                c = (255, 0, 255) if (x // 4) % 2 else (255, 255, 255)
            px[x, y] = c + (255,)
        d = ImageDraw.Draw(im)
        for x, y in self.guns:
            d.rectangle((x - 3, y - 3, x + 3, y + 3), fill=(255, 30, 30), outline=(40, 0, 0))
        return im

    def glow(self, kind, g, mat, width=1, mirror=False):
        self.add(kind, g, mat, 0, 1, "flat", solid=False, width=width, mirror=mirror)


class Thing(Ship):
    """A picture in a scene that can be holed like a ship: an image, turned by rot degrees (counter-clockwise)."""

    def __init__(self, img, pos, rot=0.0, scale=1.0, shadow=1.0):
        if scale != 1.0:
            img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.NEAREST)
        self.img = img.rotate(rot, Image.NEAREST, expand=True) if rot else img.copy()
        self.pos, self.shade = pos, shadow
        self.ox, self.oy = round(pos[0] - self.img.width / 2), round(pos[1] - self.img.height / 2)
        self.px = self.img.load()

    def tint(self, col, k):
        for y in range(self.img.height):
            for x in range(self.img.width):
                c = self.px[x, y]
                if c[3]:
                    self.px[x, y] = tuple(int(c[i] + (col[i] - c[i]) * k) for i in range(3)) + (c[3],)
        return self

    def cut(self, keep):
        """Drops every pixel whose scene position isn't kept."""
        for y in range(self.img.height):
            for x in range(self.img.width):
                if self.px[x, y][3] and not keep(x + self.ox, y + self.oy):
                    self.px[x, y] = (0, 0, 0, 0)
        return self


# --- scenes --------------------------------------------------------------------------------------
# where the stage sketches have ships in them (left, top); covered with a piece of the same ground
COVER = ((180, 80), (628, 55), (440, 190), (735, 250), (410, 400))
STAGES = {  # picture, brightness, how far shadows fall
    "ocean": ("stage_ocean_dynamic.png", 0.8, 0.6), "earth": (None, 0.62, 1.0), "clouds": ("stage_clouds.png", 0.62, 0.45),
    "edge": ("stage_edge_of_space.png", 0.8, 0.0), "space": ("stage_space.png", 1.0, 0.0),
    "descent": ("stage_alien_descent.png", 0.62, 0.0), "wastes": ("stage_alien_wastes.png", 0.6, 1.0),
    "city": ("stage_alien_city.png", 1.0, 1.0)}


def backdrop(stage):
    name, k, _ = STAGES[stage]
    if name is None:
        g = Image.open(os.path.join(REPO, "docs", "screens", "sketch_ground.png")).convert("RGB")
        im = Image.new("RGB", (VW, VH))
        im.paste(g, (0, 0))
        im.paste(g.transpose(Image.FLIP_LEFT_RIGHT), (g.width, 0))
    else:
        im = Image.open(os.path.join(SKETCHES, name)).convert("RGB").crop((0, 0, VW * 2, VH * 2)).resize((VW, VH), Image.NEAREST)
        soft = Image.new("L", (165, 185), 0)
        ImageDraw.Draw(soft).rounded_rectangle((13, 13, 151, 171), 34, fill=255)
        soft = soft.filter(ImageFilter.GaussianBlur(8))
        for i, p in enumerate(COVER if "ocean" not in name else ()):
            bit = im.crop((10, 345, 175, 530)) if i % 2 else im.crop((230, 345, 395, 530))
            im.paste(bit.transpose(Image.FLIP_TOP_BOTTOM) if i > 1 else bit, p, soft)
    im = Image.eval(im, lambda v: int(v * k))
    return im.quantize(48, dither=Image.NONE).convert("RGBA")


class Scene(ws.Scene):
    """weapon_sketches' scene at the size of the screen: things with their shadows, solid stuff, glow, notes on top."""

    def __init__(self, stage):
        self.rng = random.Random(stage)
        self.stage = stage
        self.base = backdrop(stage)
        self.under = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))  # on the ground, below every ship
        self.mid = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
        self.fx = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
        self.top = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
        self.ud, self.md, self.fd, self.td = (ImageDraw.Draw(i) for i in (self.under, self.mid, self.fx, self.top))
        self.things, self.mine = [], None

    def put(self, what, pos, rot=0.0, scale=1.0, shadow=1.0):
        t = Thing(what.img if isinstance(what, Body) else what, pos, rot, scale, shadow)
        self.things.append(t)
        return t

    def me(self, pos, shield=True):
        self.mine = self.put(Ship("player", pos, 1.0, player=True).img, pos)
        self.shield = shield
        return self.mine

    def ball(self, p, r=4):
        """An enemy shot (weapon_fx.gd enemy_shot)."""
        self.dot(p, r + 1, hexc("3a0a18"), 255, self.md)
        self.dot(p, r, SHOT, 255, self.md)
        self.dot(p, r * 0.45, WHITE, 255, self.md)
        self.dot(p, r * 2, SHOT, 70)

    def gun(self, p, ang, n, gap=34, col=YELLOW):
        """A stream of my rounds."""
        dx, dy = ws.heading(ang)
        for i in range(n):
            q = off(p, dx * gap * i, dy * gap * i)
            self.glow_line(q, off(q, dx * 13, dy * 13), col, 2, 235)

    def bolt(self, p, q, col, w=2, jag=9, forks=True):
        n = max(3, int(math.dist(p, q) / 13))
        nx, ny = (q[1] - p[1]) / math.dist(p, q), -(q[0] - p[0]) / math.dist(p, q)
        pts = [p]
        for i in range(1, n):
            k, j = i / n, self.rng.uniform(-jag, jag)
            pts.append((p[0] + (q[0] - p[0]) * k + nx * j, p[1] + (q[1] - p[1]) * k + ny * j))
        pts.append(q)
        self.fd.line(pts, fill=a(col, 130), width=w + 4)
        self.fd.line(pts, fill=a(WHITE, 255), width=w)
        if forks:
            for i in range(1, n, 2):
                ang = math.atan2(q[1] - p[1], q[0] - p[0]) + self.rng.uniform(-1.1, 1.1)
                L = self.rng.uniform(12, 34)
                self.bolt(pts[i], off(pts[i], math.cos(ang) * L, math.sin(ang) * L), col, 1, 4, False)

    def halo(self, p, r, col, alpha=16, n=9):
        """Light that fades out, without an edge."""
        for i in range(1, n + 1):
            lay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
            self.dot(p, r * i / n, col, alpha, ImageDraw.Draw(lay))
            self.fx.alpha_composite(lay)

    def lump(self, p, r, col, layer, rough=0.22, n=18):
        """A ragged blob."""
        layer.polygon([off(p, math.cos(k * math.tau / n) * q, math.sin(k * math.tau / n) * q)
                       for k in range(n) for q in [r * self.rng.uniform(1 - rough, 1 + rough)]], fill=col)

    def boom(self, p, r, smoke=True):
        """An explosion with a shape: smoke, then fire from red to white."""
        if smoke:
            for i in range(9):
                q = self.rng.uniform(0, math.tau)
                self.lump(off(p, math.cos(q) * r * .85, math.sin(q) * r * .85), r * self.rng.uniform(.3, .5), (52, 46, 48, 170), self.md)
        for k, col in ((1.0, "8a2418"), (.82, "d8481c"), (.62, "f58a2c"), (.42, "ffd070"), (.22, "fff6dc")):
            self.lump(p, r * k, hexc(col), self.md)
        self.dot(p, r * 1.1, ORANGE, 60)
        for i in range(16):
            q, u, v = self.rng.uniform(0, math.tau), self.rng.uniform(.9, 1.2), self.rng.uniform(1.3, 1.9)
            self.fd.line([off(p, math.cos(q) * r * u, math.sin(q) * r * u), off(p, math.cos(q) * r * v, math.sin(q) * r * v)], fill=a(YELLOW, 230), width=2)

    def bits(self, p, r, n, col=(70, 78, 96, 255)):
        """Pieces of hull flying off."""
        for i in range(n):
            q, s = self.rng.uniform(0, math.tau), self.rng.uniform(2, 6)
            c = off(p, math.cos(q) * r * self.rng.uniform(.7, 1.5), math.sin(q) * r * self.rng.uniform(.7, 1.5))
            self.md.polygon([off(c, self.rng.uniform(-s, s), self.rng.uniform(-s, s)) for _ in range(4)], fill=col, outline=(20, 22, 30, 255))

    def dash(self, pts, col, on=7, gap=6, w=2, layer=None):
        """A dashed line through points close together."""
        run, seg = 0.0, []
        for p, q in zip(pts, pts[1:]):
            if run % (on + gap) < on:
                (layer or self.fd).line([p, q], fill=col, width=w)
            run += math.dist(p, q)

    def arrow(self, p, q, col=WHITE, w=3):
        self.td.line([p, q], fill=a(col, 235), width=w)
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        self.td.polygon([off(q, math.cos(ang) * 6, math.sin(ang) * 6)] +
                        [off(q, math.cos(ang + s * 2.5) * 11, math.sin(ang + s * 2.5) * 11) for s in (-1, 1)], fill=a(col, 235))

    def note(self, x, y, t, to=None, col=WHITE):
        """A short label (top left at x, y), with a thin line to what it names."""
        w = len(t) * 12
        if to:
            p = (min(max(to[0], x), x + w), y - 5 if to[1] < y else y + 19)
            self.td.line([p, to], fill=INK, width=4)
            self.td.line([p, to], fill=a(col, 230), width=2)
            self.td.ellipse((to[0] - 3, to[1] - 3, to[0] + 3, to[1] + 3), fill=col, outline=INK)
        self.td.rectangle((x - 5, y - 5, x + w + 2, y + 18), fill=(16, 18, 28, 205))
        text(self.td, x, y, t, col, 2)

    def render(self):
        out, far = self.base, STAGES[self.stage][2]
        out.alpha_composite(self.under)
        if far:
            sh = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
            for t in self.things:
                if t.shade <= 0:
                    continue
                k = 1.0 - 0.4 * t.shade
                m = t.img.getchannel("A").resize((max(1, int(t.img.width * k)), max(1, int(t.img.height * k))), Image.NEAREST)
                s = Image.new("RGBA", m.size, (0, 0, 0, 0))
                s.putalpha(m.point(lambda v: 105 if v else 0))
                at = int(t.pos[0] + 26 * far * t.shade - m.width / 2), int(t.pos[1] + 44 * far * t.shade - m.height / 2)
                lay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
                lay.paste(s, at)
                sh = ImageChops.lighter(sh, lay)
            out.alpha_composite(sh)
        for t in self.things:
            lay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
            lay.paste(t.img, (t.ox, t.oy))
            out.alpha_composite(lay)
        if self.mine and self.shield:
            self.ring(self.mine.pos, 41, CYAN, 90)
        out.alpha_composite(self.mid)
        pre = Image.alpha_composite(Image.new("RGBA", (VW, VH), ws.BLACK), self.fx).convert("RGB")
        out = ImageChops.add(ImageChops.add(out.convert("RGB"), pre.filter(ImageFilter.GaussianBlur(4))), pre).convert("RGBA")
        out.alpha_composite(self.top)
        return out


# --- 1 Galleon -----------------------------------------------------------------------------------
MASTS = ((136, 88), (264, 105), (390, 86))  # x and half height of its three sails
GUNS = tuple(104 + 36 * i for i in range(10))


def sail(c, x, half, y=112, puff=64):
    """A sail seen from above, full of wind blowing to the right."""
    n = 16
    curve = [(x + puff * math.sin(math.pi * k / n) ** .8, y - half + 2 * half * k / n) for k in range(n + 1)]
    c.add("poly", [(x - 3, y - half), (x - 3, y + half)] + curve[::-1], "crimson", 11, 24, "dome")
    for k in range(3, n - 1, 3):  # seams of the cloth
        c.groove([(x - 2, curve[k][1]), curve[k]], .9)
    c.add("line", [(x - 4, y - half - 5), (x - 4, y + half + 5)], "gold", 5, 2, width=7)  # the yard
    for s in (-1, 1):
        c.add("ellipse", box(x - 4, y + s * (half + 5), 5), "gold", 3, 2)


def galleon_hull(masts=(0, 1, 2)):
    c = Body(562, 226)
    y = 112
    c.part("hull", lift=.4)
    hold = [c.part("powder_%d" % i, parent="hull", explosive=18) for i in range(3)]
    cab = c.part("cabin", parent="hull", critical=.5)
    port = [c.part("battery_%d" % i, parent="hull") for i in range(5)]
    star = [c.part("battery_far_%d" % i, parent="hull") for i in range(5)]
    sl = [c.part("sail_%d" % i, parent="hull", lift=.2, thrust=.33) for i in range(3)]
    bow = [c.part("bow_%d" % i, parent="hull", armor=7) for i in range(2)]
    side = [c.part("side_%d" % i, parent="hull", armor=6) for i in range(4)]
    for i, x in enumerate(GUNS):  # the guns of both sides
        for s, bank in ((1, port), (-1, star)):
            c.add("line", [(x, y + s * 40), (x, y + s * 62)], "gunmetal", 5, 2, width=9)
            c.add("rect", (x - 6, y + s * 60 - 2, x + 6, y + s * 60 + 2), "steel", 3, 1)
            c.post.append(("rect", (x - 7, min(y + s * 49, y + s * 66), x + 7, max(y + s * 49, y + s * 66)), bank[i // 2]))
        c.guns.append((x, y + 62))
    c.add("line", [(500, y), (559, y)], "gold", 6, 3, width=8)  # bowsprit
    top = [(10, 80), (34, 66), (150, 60), (330, 60), (430, 68), (492, 88), (528, y)]
    low = [(x, 2 * y - q) for x, q in reversed(top[:-1])]
    c.add("poly", top + low, "obsidian", 8, 7)
    inner = [(18, 86), (38, 75), (150, 69), (330, 69), (426, 77), (484, 94), (510, y)]
    c.add("poly", inner + [(x, 2 * y - q) for x, q in reversed(inner[:-1])], "wood", -3, 2, solid=False)
    for k in range(-4, 5):  # planks
        c.groove([(20, y + k * 9), (506 - abs(k) * 12, y + k * 9)], .7)
    for s in (-1, 1):  # gold rail and lit gun ports
        c.add("line", [(12, y + s * 30), (36, y + s * 44), (150, y + s * 50), (330, y + s * 50), (430, y + s * 42), (492, y + s * 23), (524, y)], "gold", 2, 1, solid=False, width=3)
    for i, x in enumerate((222, 350, 472)):
        c.add("rect", (x - 20, y - 21, x + 20, y + 21), "obsidian", 3, 3, solid=False)
        tank(c, x, y, 15, 15, "ember", hold[i])
    c.add("rect", (22, 74, 96, 150), "wood", 7, 4)  # sterncastle
    c.add("rect", (30, 82, 88, 142), "crimson", 3, 4, solid=False)
    c.add("ellipse", box(60, y, 21, 19), "obsidian", 2, 2, solid=False)
    c.add("ellipse", box(60, y, 16, 14), "glass", 7, 9, "dome", solid=False)
    c.post.append(("ellipse", box(60, y, 21, 19), cab))
    for q in (92, 112, 132):
        c.glow("rect", (6, q - 5, 14, q + 5), "ember")
    for s in (-1, 1):
        c.add("ellipse", box(16, y + s * 40, 7), "gold", 5, 5, "dome")
        c.glow("ellipse", box(16, y + s * 40, 3), "ember")
    for i, s in enumerate((-1, 1)):
        slab(c, "poly", [(440, y + s * 42), (492, y + s * 24), (528, y), (514, y), (484, y + s * 17), (440, y + s * 33)], bow[i])
    for i, (x0, x1) in enumerate(((100, 176), (184, 266), (274, 356), (364, 428))):
        slab(c, "rect", (x0, y + 42, x1, y + 51 - (i == 3) * 5), side[i])
    for i, (x, half) in enumerate(MASTS):
        if i in masts:
            sail(c, x, half)
            c.post += [("poly", [(x - 9, y - half - 11), (x + 66, y - half - 11), (x + 66, y + half + 11), (x - 9, y + half + 11)], sl[i])]
        c.add("ellipse", box(x - 4, y, 10), "wood", 5, 6, "dome")
        c.add("ellipse", box(x - 4, y, 5), "gold", 2, 3, solid=False)
    return c.finish()


def loose_sail():
    c = Body(110, 226)
    c.part("sail")
    sail(c, 20, 104)
    c.add("line", [(16, 112), (104, 112)], "wood", 7, 4, width=9)
    return c.finish()


def galleon():
    sc, c, down = Scene("ocean"), galleon_hull(), galleon_hull((0, 2))
    X, Y = 470, 146
    ox, oy = X - 281, Y - 113
    sea = (190, 220, 235)
    for s in (-1, 1):  # bow wave and wake
        for k in range(120):
            u = k / 120
            p = ox + 520 - u * 760, Y + s * (22 + u * 92) + sc.rng.uniform(-7, 7)
            r = sc.rng.uniform(1.5, 5) * (1 - u * .5)
            sc.ud.ellipse((p[0] - r * 1.6, p[1] - r * .7, p[0] + r * 1.6, p[1] + r * .7), fill=sea + (int(210 * (1 - u)) + 20,))
    for k in range(70):
        p = ox + sc.rng.uniform(-190, 10), Y + sc.rng.gauss(0, 24)
        r = sc.rng.uniform(2, 6)
        sc.ud.ellipse((p[0] - r * 1.8, p[1] - r * .6, p[0] + r * 1.8, p[1] + r * .6), fill=sea + (90,))
    hull = sc.put(down, (X, Y), shadow=.45)
    # the middle mast fell across the guns
    base = ox + MASTS[1][0], oy + 112
    rag = loose_sail()
    t = sc.put(rag, (base[0] + 26, base[1] + 78), -74, 1.0, .35)
    for p, r in (((-44, 26), 12), ((36, 14), 15), ((62, 34), 10), ((0, 40), 9)):
        t.hole(off(t.pos, *p), r, sc.rng)
    hull.hole((base[0] - 4, base[1] + 2), 9, sc.rng)
    for dx in (-6, 32):
        hull.hole((base[0] + dx, oy + 160), 10, sc.rng)
    sc.boom((base[0] + 14, oy + 166), 15)
    sc.bits((base[0] + 14, oy + 166), 28, 12, (112, 74, 44, 255))
    # holes in the first sail
    for p, r in (((178, 60), 7), ((184, 150), 9), ((168, 172), 6)):
        hull.hole((ox + p[0], oy + p[1]), r, sc.rng)
    # the broadside rolls from stern to bow
    for i, x in enumerate(GUNS):
        if i in (5, 6):
            continue
        far = 8 - i
        if far >= 0:
            q = ox + x, oy + 184 + far * 27
            sc.md.line([off(q, 0, -20), q], fill=(255, 150, 120, 70), width=5)
            sc.ball(q, 6)
        if i in (7, 8):
            for k in range(5):
                sc.smoke((ox + x + sc.rng.uniform(-8, 8), oy + 180 + k * 5), 5 + k, 80)
        if i == 8:
            sc.boom((ox + x, oy + 180), 9, False)
    sc.me((ox + GUNS[4] + 34, 470))
    sc.arrow((ox + GUNS[4] + 84, 474), (ox + GUNS[4] + 146, 474), CYAN, 4)
    sc.gun((ox + GUNS[4] + 34, 430), 0, 2, 32)
    sc.note(20, 330, "THE BROADSIDE ROLLS", (ox + GUNS[0] - 8, oy + 384), PINK)
    sc.note(20, 352, "FROM STERN TO BOW", None, PINK)
    sc.note(640, 330, "CUT A MAST: IT FALLS", (base[0] + 62, base[1] + 74), YELLOW)
    sc.note(640, 352, "ON ITS OWN GUNS", None, YELLOW)
    return sc, [(c, (0, 0), 0)]


# --- 2 Express -----------------------------------------------------------------------------------
def coupler(c, y, *xs):
    for x in xs:
        c.add("rect", (x - 6, y - 5, x + 6, y + 5), "gold", 4, 2)


def engine():
    """Its locomotive, heading left."""
    c = Body(226, 104)
    y = 51.5
    c.part("loco", lift=.3)
    boil = c.part("boiler", parent="loco", explosive=22)
    cab = c.part("cab", parent="loco", critical=.5)
    skirt = [c.part("pads_%d" % i, parent="loco", lift=.35, thrust=.5) for i in range(2)]
    plow = [c.part("plow_%d" % i, parent="loco", armor=8) for i in range(2)]
    gun = c.part("turret", parent="loco")
    coupler(c, y, 218)
    c.add("poly", [(48, 12), (210, 12), (214, 20), (214, 84), (210, 91), (48, 91)], "gunmetal", 5, 5)
    for i, s in enumerate((-1, 1)):  # the pads it rides on
        g = [(54, y + s * 32), (204, y + s * 32), (198, y + s * 50), (62, y + s * 50)]
        c.add("poly", g, "crimson", 4, 5)
        c.assign("poly", g, skirt[i])
        for k in range(5):
            x = 78 + k * 26
            c.glow("rect", (x - 7, y + s * 43 - 2, x + 7, y + s * 43 + 2), "plasma")
    c.add("poly", [(2, y), (40, 4), (54, 4), (54, 99), (40, 99)], "steel", 7, 10)
    for k in range(1, 5):
        for s in (-1, 1):
            c.groove([(8, y + s * 3), (50, y + s * (6 + k * 9))], 1.2)
    for i, s in enumerate((-1, 1)):
        slab(c, "poly", [(2, y), (40, y + s * 47), (54, y + s * 47), (54, y + s * 36), (44, y + s * 36), (16, y)], plow[i])
    c.add("rect", (46, 27, 160, 76), "obsidian", 11, 24, "dome")  # the boiler
    for x in (60, 88, 116, 144):
        c.add("rect", (x - 3, 26, x + 3, 77), "gold", 2, 2, solid=False)
    tank(c, 102, y, 34, 9, "ember", boil)
    c.add("ellipse", box(62, y, 13), "gunmetal", 7, 4)
    c.add("ellipse", box(62, y, 8), "obsidian", -5, 2, solid=False)
    c.glow("ellipse", box(62, y, 4), "ember")
    c.glow("ellipse", box(42, y, 4), "plasma")
    c.add("rect", (156, 16, 206, 87), "crimson", 9, 5)
    c.add("rect", (162, 24, 200, 79), "gold", 2, 2, solid=False)
    c.add("rect", (166, 28, 196, 75), "obsidian", -1, 2, solid=False)
    c.add("rect", (169, 31, 193, 72), "glass", 4, 6, "dome", solid=False)
    c.assign("rect", (164, 26, 198, 77), cab)
    return c.finish()


def wagon(kind):
    c = Body(172, 118)
    y = 51.5
    c.part("wagon", lift=.4)
    coupler(c, y, 7, 165)
    c.add("rect", (12, 14, 160, 89), "gunmetal", 5, 5)
    for s in (-1, 1):
        c.add("rect", (22, min(y + s * 36, y + s * 47), 150, max(y + s * 36, y + s * 47)), "crimson", 3, 4)
        for k in range(5):
            x = 34 + k * 26
            c.glow("rect", (x - 7, y + s * 42 - 1, x + 7, y + s * 42 + 1), "plasma")
    if kind == "gun":
        c.add("rect", (22, 24, 150, 79), "steel", 2, 3, solid=False)
        for x in (54, 118):
            t = c.part("turret_%d" % x, parent="wagon")
            for s in (-1, 1):
                c.add("line", [(x + s * 7, y + 8), (x + s * 7, 113)], "gunmetal", 7, 2, width=7)
                c.guns.append((x + s * 7, 112))
            c.add("ellipse", box(x, y, 25), "gold", 7, 9, "dome")
            c.add("ellipse", box(x, y, 14), "gunmetal", 3, 5, "dome", solid=False)
            c.glow("ellipse", box(x, y, 4), "red")
            c.post += [("ellipse", box(x, y, 26), t), ("rect", (x - 12, y, x + 12, 117), t)]
    elif kind == "tank":
        for i, q in enumerate((33, 70)):
            c.add("rect", (18, q - 17, 154, q + 17), "ivory", 9, 17, "dome")
            for x in (32, 62, 110, 140):
                c.add("rect", (x - 2, q - 17, x + 2, q + 17), "gunmetal", 1.5, 1, solid=False)
            tank(c, 86, q, 17, 9, "ember", c.part("fuel_%d" % i, parent="wagon", explosive=24))
    elif kind == "cargo":
        for i, x in enumerate((52, 120)):
            p = c.part("container_%d" % i, parent="wagon", cargo="ammo")
            g = (x - 30, 20, x + 30, 83)
            c.add("rect", g, "teal", 7, 4)
            for k in range(-2, 3):
                c.groove([(x + k * 11, 24), (x + k * 11, 79)], 1.4, 2)
            c.add("rect", (x - 12, 42, x + 12, 61), "gold", 2, 2, solid=False)
            c.post.append(("rect", g, p))
    else:  # armoured
        c.add("rect", (18, 18, 154, 85), "gunmetal", 6, 6)
        for i, x in enumerate((41, 86, 131)):
            slab(c, "rect", (x - 20, 20, x + 20, 83), c.part("plate_%d" % i, parent="wagon", armor=8))
    return c.finish()


TRACK_Y, TURN = 104, 142  # height of its first line, radius of its turn


def track(s):
    """Where its track is s px along, and which way it goes (screen degrees)."""
    x0 = 268
    if s < 960 - x0:
        return (960 - s, TRACK_Y), 180
    s -= 960 - x0
    if s < math.pi * TURN:
        t = s / TURN
        return (x0 - math.sin(t) * TURN, TRACK_Y + TURN - math.cos(t) * TURN), 180 - math.degrees(t)
    return (x0 + s - math.pi * TURN, TRACK_Y + 2 * TURN), 0


def express():
    sc = Scene("earth")
    loco, cars = engine(), {k: wagon(k) for k in ("gun", "tank", "cargo", "plate")}
    head = 858
    # the track it lays: lit ahead, fading behind
    for s in range(0, 1960, 14):
        (x, y), h = track(s)
        nx, ny = -math.sin(math.radians(h)), math.cos(math.radians(h))
        lit = s > head
        k = max(.25, 1 - (s - head) / 1200) if lit else .4
        sc.ud.line([(x - nx * 30, y - ny * 30), (x + nx * 30, y + ny * 30)], fill=(122, 228, 255, int(150 * k)), width=4)
    for side in (-22, 22):
        for on, col, w in ((True, a(PLASMA, 120), 7), (True, a(WHITE, 220), 2), (False, a(PLASMA, 110), 2)):
            pts = []
            for s in range(head if on else 0, 1960 if on else head + 6, 6):
                (x, y), h = track(s)
                pts.append((x - math.sin(math.radians(h)) * side, y + math.cos(math.radians(h)) * side))
            sc.fd.line(pts, fill=col, width=w)
    row = [("gun", 212), ("tank", 386), ("cargo", 560), ("gun", 734)]
    for kind, back in reversed(row):
        p, h = track(head - back)
        sc.put(cars[kind], off(p, 0, 7) if h == 180 else p, 180 - h, 1.0, .5)
    p, h = track(head)
    sc.put(loco, p, 180 - h, 1.0, .5)
    front = off(p, math.cos(math.radians(h)) * 112, math.sin(math.radians(h)) * 112)
    sc.halo(front, 34, PLASMA, 24)
    # one car cut loose
    q = (812, 262)
    lost = sc.put(cars["tank"], q, -19, .92, .5)
    lost.hole(off(q, -78, -26), 13, sc.rng)
    lost.hole(off(q, 34, 14), 12, sc.rng)
    sc.sparks(off(q, -80, -26), 26, YELLOW)
    for i in range(26):
        sc.smoke(off(q, 40 + sc.rng.uniform(-14, 14) + i * 3.4, 6 - i * 3.2), 6 + i * .45, 110 - i * 3)
    sc.boom(off(q, 38, 14), 15)
    for (k, back) in row:
        if k == "gun" and back == 212:
            at = track(head - back)[0]
            for i in range(3):
                for dx in (-39, -25, 25, 39):
                    if i or abs(dx) > 30:
                        sc.ball(off(at, dx + i * 3, 74 + i * 38))
    sc.me((566, 478))
    sc.gun((566, 440), 0, 4, 40)
    sc.note(20, 462, "THE TRACK LIGHTS UP", (300, 404), CYAN)
    sc.note(20, 484, "BEFORE THE TRAIN COMES", None, CYAN)
    sc.note(652, 336, "CUT A COUPLING: THE REST", (736, 292), YELLOW)
    sc.note(652, 358, "IS LEFT BEHIND", None, YELLOW)
    sc.note(652, 20, "LONGER THAN THE SCREEN", None, WHITE)
    x, model = 0, []
    for b in (loco, cars["gun"], cars["tank"], cars["cargo"], cars["plate"]):
        model.append((b, (x + b.w / 2, 60 if b is loco else 67), 0))
        x += b.w - 8
    return sc, model


# --- 3 Roc ---------------------------------------------------------------------------------------
def quill(root, ang, L, w):
    """Outline of a feather: from its root, L px toward ang (screen degrees), round at the tip."""
    t = math.radians(ang)
    ux, uy = math.cos(t), math.sin(t)
    side = [(0, .5), (.35, .9), (.7, 1), (.88, .8), (.97, .4)]
    return [(root[0] + ux * L * u - uy * w / 2 * k, root[1] + uy * L * u + ux * w / 2 * k) for u, k in side] + [(root[0] + ux * L, root[1] + uy * L)] + \
           [(root[0] + ux * L * u + uy * w / 2 * k, root[1] + uy * L * u - ux * w / 2 * k) for u, k in reversed(side)]


def plumage():
    """The feathers of its left wing, back to front: (root, angle, length, width, row)."""
    out = []
    for i in range(9):  # along the arm
        u = i / 8
        out.append(((238 - u * 104, 142 + u * 20), 276 - u * 20, 108 + 16 * math.sin(u * 3), 22, "long"))
    for i in range(8):  # the hand
        u = i / 7
        out.append(((130 - u * 40, 164 + u * 4), 252 - u * 74, 142 - u * 56 + 10 * math.sin(u * 3), 21, "long"))
    for i in range(11):
        u = i / 10
        out.append(((240 - u * 138, 150 + u * 18), 270 - u * 62, 58 - u * 10, 21, "short"))
    return out


def feather(c, g, root, ang, L, long, mirror=False):
    t = math.radians(ang)
    tip = root[0] + math.cos(t) * L, root[1] + math.sin(t) * L
    at = lambda u: (root[0] + (tip[0] - root[0]) * u, root[1] + (tip[1] - root[1]) * u)
    c.add("poly", g, "ivory" if long else "gold", 2.2, 6, "ridge", mirror=mirror)
    if long:
        c.paint("poly", [q for q in g if math.dist(q, root) > L * .66], "crimson", mirror=mirror)
    c.groove([at(.1), at(.93)], 1.6, mirror=mirror)


def roc_hull(gone=()):
    c = Body(562, 280)
    m = 280.5
    c.part("body", lift=.2)
    wing = [c.part("wing_l", parent="body"), c.part("wing_r", parent="body")]
    tl = [c.part("tail_%d" % i, parent="body", thrust=.2) for i in range(5)]
    tk = [c.part("tank_%d" % i, parent="wing_l" if i < 2 else "wing_r", explosive=18) for i in range(4)]
    head = c.part("head", parent="body", critical=.5)
    pl = [c.part("bone_%d" % i, parent="wing_l" if i < 2 else "wing_r", armor=7) for i in range(4)]
    tu = [c.part("gun_%d" % i, parent="wing_l" if i < 2 else "wing_r") for i in range(4)]
    for i, q in enumerate((238, 254, 302, 286, 270)):  # tail
        g = quill((m, 108), q, 104 - abs(q - 270) * .4, 27)
        c.add("poly", g, "ivory", 3, 7, "ridge")
        c.paint("poly", [p for p in g if math.dist(p, (m, 108)) > 66], "crimson")
        t = math.radians(q)
        c.groove([(m, 108), (m + math.cos(t) * 90, 108 + math.sin(t) * 90)], 1.6)
        c.assign("poly", g, tl[i])
    n = 0
    for root, q, L, w, row in plumage():
        g = quill(root, q, L, w)
        for s, name in ((0, "l"), (1, "r")):
            if (name, n) in gone:
                continue
            gg = c._mirror("poly", g) if s else g
            rr, qq = ((c.mx(root[0]), root[1]), 180 - q) if s else (root, q)
            feather(c, gg, rr, qq, L, row == "long")
            c.assign("poly", gg, c.part("feather_%s%d" % (name, n), parent="wing_" + name, lift=.013) if row == "long" else wing[s])
        n += 1
    arm = [(250, 118), (196, 140), (128, 156), (84, 160), (80, 176), (122, 182), (190, 172), (250, 176)]
    c.add("poly", arm, "gunmetal", 8, 11, "dome", mirror=True)
    c.assign("poly", arm, wing[0])
    c.assign("poly", c._mirror("poly", arm), wing[1])
    for i, g in enumerate(([(84, 168), (80, 176), (122, 183), (158, 178), (158, 169), (122, 173)], [(166, 168), (166, 177), (190, 173), (246, 176), (246, 167), (190, 164)])):
        slab(c, "poly", g, pl[i])
        slab(c, "poly", c._mirror("poly", g), pl[3 - i])
    for i, (x, y) in enumerate(((150, 160), (212, 152))):
        tank(c, x, y, 15, 7, "ember", tk[i])
        tank(c, c.mx(x), y, 15, 7, "ember", tk[3 - i])
    for i, (x, y) in enumerate(((108, 170), (184, 164))):
        turret(c, x, y, 7, "steel", tu[i], length=20)
        turret(c, c.mx(x), y, 7, "steel", tu[3 - i], length=20)
    c.add("ellipse", box(m, 146, 40, 64), "gunmetal", 10, 26, "dome")
    for k in range(7):  # down on its back, laid toward the tail
        for j in range(4 - k % 2):
            x, y = m + (j - 1.5 + (k % 2) * .5) * 17, 196 - k * 14
            if abs(x - m) < 34 - k * 2:
                g = quill((x, y), 270 + (x - m) * .5, 27, 17)
                c.add("poly", g, "gold" if k < 1 else "ivory", 1.8, 5, "ridge", solid=False)
    for k in range(7):  # ruff
        q = 180 + k * 30
        c.add("poly", quill((m, 212), q, 34, 17), "gold", 3, 5, "ridge")
    c.add("ellipse", box(m, 216, 24, 27), "ivory", 9, 17, "dome")
    c.add("poly", [(m - 13, 232), (m + 13, 232), (m + 8, 254), (m + 1, 276), (m - 1, 276), (m - 8, 254)], "gold", 7, 8, "ridge")
    c.groove([(m, 236), (m, 270)], 1)
    c.add("poly", [(m - 24, 206), (m - 7, 219), (m - 8, 223), (m - 24, 213)], "obsidian", 3, 2, mirror=True)
    c.glow("poly", [(m - 21, 215), (m - 9, 223), (m - 12, 227), (m - 20, 223)], "red", mirror=True)
    c.assign("poly", [(m - 27, 196), (m + 27, 196), (m + 27, 232), (m, 279), (m - 27, 232)], head)
    return c.finish()


def one_feather():
    c = Body(150, 26)
    c.part("feather")
    feather(c, quill((4, 12.5), 0, 142, 22), (4, 12.5), 0, 142, True)
    return c.finish()


def roc():
    gone = {("l", 3), ("l", 4), ("l", 5), ("l", 11), ("l", 12), ("r", 13)}
    sc, c, hurt = Scene("clouds"), roc_hull(), roc_hull(gone)
    X, Y = 480, 152
    # the gust: air thrown down the screen by both wings
    for i in range(150):
        s = sc.rng.choice((-1, 1))
        x, y = X + s * sc.rng.uniform(30, 270), sc.rng.uniform(262, 500)
        L, lean = sc.rng.uniform(22, 70), (x - X) / 270 * 16
        al = int(sc.rng.uniform(70, 190) * (1 - max(0, y - 400) / 160))
        sc.md.line([(x, y), (x + lean * .3, y + L * .5), (x + lean, y + L)], fill=(222, 236, 246, al), width=2 if i % 3 else 3)
    for k in range(3):
        for s in (-1, 1):
            pts = [(X + s * (36 + u * 246), Y + 118 + k * 62 + 26 * math.sin(u * math.pi) + k * 12 * u) for u in [j / 24 for j in range(25)]]
            sc.fd.line(pts, fill=a(WHITE, 130 - k * 32), width=5 - k)
    for i in range(46):  # torn cloud
        x, y = X + sc.rng.uniform(-300, 300), sc.rng.uniform(300, 520)
        sc.lump((x, y), sc.rng.uniform(6, 20), (196, 206, 214, 46), sc.ud, .3)
    bird = sc.put(hurt, (X, Y))
    for p, r in (((-140, 26), 7), ((-120, 6), 9), ((66, -4), 6)):
        bird.hole(off((X, Y), *p), r, sc.rng)
    f = one_feather()
    for p, q, k in (((250, 372), 62, .9), ((150, 330), 128, .82), ((330, 440), 20, .8), ((760, 400), -58, .85)):
        sc.put(f, p, q, k, .8)
    sc.me((566, 452))
    sc.arrow((624, 446), (624, 504), WHITE, 5)
    path = [bend([(566, 408), (566, 300), (640, 330), (652, 408)], k / 60)[0] for k in range(61)]  # my rounds, blown back
    sc.dash(path, a(YELLOW, 245), 12, 11, 3)
    sc.arrow(path[-6], path[-1], YELLOW, 3)
    for i in range(3):
        sc.ball((X - 172 - i * 5, Y + 60 + i * 44))
        sc.ball((X + 172 + i * 8, Y + 60 + i * 44))
    sc.note(676, 446, "A WINGBEAT BLOWS YOU", (632, 470), WHITE)
    sc.note(676, 468, "AND YOUR SHOTS BACK", None, WHITE)
    sc.note(20, 420, "EVERY FEATHER GONE", (196, 356), YELLOW)
    sc.note(20, 442, "MAKES IT WEAKER", None, YELLOW)
    return sc, [(c, (0, 0), 0)]


# --- 4 Icarus ------------------------------------------------------------------------------------
CELLS = [(8 + i * 34 + i // 2 * 5, 34 + j * 44) for i in range(6) for j in range(3)]  # left panel, 31 x 41 each


def icarus_hull():
    c = Body(562, 214)
    m = 280.5
    c.part("bus")
    seg = [[c.part("panel_%s%d" % (n, i), parent="bus" if i == 2 else "panel_%s%d" % (n, i + 1), lift=.12) for i in range(3)] for n in "lr"]
    bat = [c.part("battery_%d" % i, parent="bus", explosive=18) for i in range(4)]
    lens = c.part("lens", parent="bus")
    brain = c.part("brain", parent="bus", critical=.5)
    dish = c.part("dish", parent="bus")
    tu = [c.part("turret_%d" % i, parent="panel_%s%d" % ("lr"[i % 2], i // 2 * 2)) for i in range(4)]
    pl = [c.part("shroud_%d" % i, parent="bus", armor=7) for i in range(4)]
    c.add("rect", (10, 94, 270, 104), "gold", 4, 3, mirror=True)
    for i in range(3):
        x = 5 + i * 73
        c.add("rect", (x, 30, x + 69, 168), "gunmetal", 4, 3, mirror=True)
        for s in (0, 1):
            g = (x - 2, 28, x + 71, 170)
            c.assign("rect", c._mirror("rect", g) if s else g, seg[s][i])
    for x, y in CELLS:
        c.add("rect", (x, y, x + 31, y + 41), "obsidian", -1, 1, "flat", solid=False, mirror=True)
        c.add("rect", (x + 1, y + 1, x + 30, y + 40), "glass", 3, 3, solid=False, mirror=True)
        for k in (10, 20):
            c.groove([(x + k, y + 1), (x + k, y + 40)], .8, mirror=True)
        c.groove([(x + 1, y + 20), (x + 30, y + 20)], .8, mirror=True)
        c.glow("rect", (x + 14, y + 19, x + 16, y + 21), "plasma", mirror=True)
    c.add("line", [(m, 4), (m, 40)], "gunmetal", 4, 2, width=6)  # antenna
    c.add("ellipse", box(m, 20, 34, 16), "steel", 4, 4)
    c.add("ellipse", box(m, 20, 28, 11), "gunmetal", -4, 8, "dome", solid=False)
    c.add("ellipse", box(m, 18, 4), "gold", 6, 3, "dome", solid=False)
    c.assign("ellipse", box(m, 20, 35, 17), dish)
    c.add("poly", c.sym([(248, 38), (230, 56), (230, 142), (248, 160)]), "gold", 8, 8)
    for y in (66, 82, 116, 132):
        c.groove([(232, y), (329, y)], 1.1)
    for x in (246, 262):
        c.groove([(x, 40), (x, 158)], 1.1, mirror=True)
    for i, (x, y) in enumerate(((248, 74), (c.mx(248), 74), (248, 124), (c.mx(248), 124))):
        tank(c, x, y, 9, 16, "ember", bat[i], "rect")
    c.add("ellipse", box(m, 78, 17), "obsidian", 2, 2, solid=False)
    c.add("ellipse", box(m, 78, 12), "redglass", 7, 8, "dome", solid=False)
    c.post.append(("ellipse", box(m, 78, 17), brain))
    c.add("poly", c.sym([(254, 150), (244, 176), (246, 196), (258, 208)]), "gunmetal", 7, 6)
    c.add("ellipse", box(m, 178, 27), "steel", 5, 4)
    c.add("ellipse", box(m, 178, 21), "obsidian", -4, 2, solid=False)
    c.glow("ellipse", box(m, 178, 16), "ember")
    c.glow("ellipse", box(m, 178, 8), "plasma")
    c.assign("poly", c.sym([(254, 151), (243, 176), (245, 196), (257, 209)]), lens)
    c.guns.append((m, 206))
    for i, g in enumerate(([(230, 146), (248, 162), (256, 152), (242, 140)], [(243, 176), (245, 197), (257, 209), (262, 203), (253, 193), (251, 176)])):
        slab(c, "poly", g, pl[i])
        slab(c, "poly", c._mirror("poly", g), pl[3 - i])
    for i, x in enumerate((40, c.mx(40), 186, c.mx(186))):
        c.add("rect", (x - 12, 164, x + 12, 176), "gunmetal", 4, 3)
        turret(c, x, 172, 8, "gold", tu[i], length=20)
    return c.finish()


def icarus():
    sc, c = Scene("edge"), icarus_hull()
    X, Y = 470, 142
    ox, oy = X - 281, Y - 107
    sun = (930, 26)
    for k in range(14):
        q = 96 + k * 8.2
        r = 420 if k % 3 == 0 else 250
        sc.fd.line([pol(*sun, 46, q), pol(*sun, r, q)], fill=a(hexc("ffe6b0"), 34 if k % 3 else 52), width=3)
    sc.halo(sun, 200, hexc("ffc878"), 7, 40)
    sc.dot(sun, 30, WHITE, 255)
    sat = sc.put(c, (X, Y))
    dead = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 1), (2, 2), (3, 2), (3, 1)]
    for i, j in dead:  # cells without power
        x, y = CELLS[i * 3 + j]
        for yy in range(y, y + 42):
            for xx in range(x, x + 32):
                p = sat.px[xx, yy]
                if p[3]:
                    v = sum(p[:3]) // 3
                    sat.px[xx, yy] = (v // 4 + 8, v // 4 + 8, v // 3 + 12, 255)
        for _ in range(2 if (i, j) in ((0, 0), (3, 1), (2, 1)) else 4):
            sat.hole((ox + x + sc.rng.uniform(5, 27), oy + y + sc.rng.uniform(6, 36)), sc.rng.uniform(4, 10), sc.rng)
    sat.cut(lambda x, y: not (x < ox + 77))
    # the outer piece of the panel burns up on its way down
    bit = sc.put(c.img.crop((3, 28, 76, 178)), (122, 396), 34, .86)
    bit.tint((255, 110, 30), .45)
    for p, r in (((-20, -30), 13), ((12, 20), 14), ((18, -26), 9)):
        bit.hole(off((122, 396), *p), r, sc.rng)
    for i in range(46):
        p = off((122, 396), sc.rng.uniform(-48, 48), -20 - sc.rng.random() * 96)
        sc.fd.line([p, off(p, 3, -sc.rng.uniform(14, 34))], fill=a(ORANGE if i % 2 else YELLOW, 200), width=2)
    # the beam: what is left of its width
    lx, ly = X, oy + 194
    for w, col, al in ((34, "f07418", 70), (26, "ffb860", 140), (17, "ffe6a8", 210), (9, "ffffff", 255)):
        sc.fd.rectangle((lx - w, ly, lx + w, VH), fill=a(hexc(col), al))
    for i in range(60):
        x, y = lx + sc.rng.uniform(-40, 40), sc.rng.uniform(ly, VH)
        sc.fd.line([(x, y), (x, y + 14)], fill=a(YELLOW, 200), width=1)
    for s in (-1, 1):
        sc.dash([(lx + s * 66, y) for y in range(int(ly) + 24, VH, 4)], a(ORANGE, 200), 10, 9, 2)
    for y in (300, 420):
        for s in (-1, 1):
            sc.arrow((lx + s * 64, y), (lx + s * 46, y), ORANGE, 3)
    sc.me((ox + 144, 466))
    sc.gun((ox + 144, 426), 0, 7, 34)
    sc.sparks((ox + 144, oy + 172), 14, YELLOW)
    for i in range(3):
        sc.ball((ox + 186 - i * 4, oy + 214 + i * 42))
        sc.ball((ox + 522 - i * 20, oy + 214 + i * 42))
        sc.ball((ox + 376 + i * 10, oy + 214 + i * 42))
    sc.note(580, 366, "DASHED: ITS BEAM WITH", (lx + 68, 372), ORANGE)
    sc.note(580, 388, "EVERY CELL WHOLE", None, ORANGE)
    sc.note(20, 246, "DARK CELLS:", (ox + 92, oy + 170), CYAN)
    sc.note(20, 268, "LESS POWER", None, CYAN)
    return sc, [(c, (0, 0), 0)]


# --- 5 Geode -------------------------------------------------------------------------------------
def crust():
    """A hollow asteroid: eight pieces of rock."""
    c = Body(380, 300)
    m, n = 189.5, 149.5
    rng = random.Random(12)
    rim = []
    for k in range(48):
        t = k * math.tau / 48
        r = 1 + .05 * math.sin(3 * t + 1) + .045 * math.sin(5 * t) + rng.uniform(-.025, .025)
        rim.append((m + math.cos(t) * 180 * r, n + math.sin(t) * 140 * r))
    pc = [c.part("crust_%d" % i, parent="crust_0" if i else None) for i in range(8)]
    c.add("poly", rim, "rock", 26, 120, "dome")
    for _ in range(150):  # lumps
        t, u = rng.uniform(0, math.tau), math.sqrt(rng.random()) * .96
        r = rng.uniform(5, 26)
        g = [(m + math.cos(t) * 176 * u + math.cos(k * .7) * r * rng.uniform(.7, 1.1), n + math.sin(t) * 136 * u + math.sin(k * .7) * r * .85 * rng.uniform(.7, 1.1)) for k in range(9)]
        c.add("poly", g, None, rng.uniform(-1.6, 2.6), rng.uniform(3, 8), solid=False)
    for x, y, r in ((96, 92, 24), (250, 62, 18), (300, 190, 26), (140, 214, 20), (206, 128, 14), (60, 170, 12), (330, 118, 11), (222, 236, 13)):
        c.add("ellipse", box(x, y, r, r * .86), None, 2.4, 3, solid=False)
        c.add("ellipse", box(x, y, r * .76, r * .64), None, -6, r * .5, "dome", solid=False)
    for t0 in range(8):  # cracks, lit from inside
        t = t0 * math.tau / 8 + rng.uniform(-.2, .2)
        pts, u = [(m + math.cos(t) * 30, n + math.sin(t) * 24)], .16
        while u < .86:
            u += .1
            t += rng.uniform(-.16, .16)
            pts.append((m + math.cos(t) * 180 * u, n + math.sin(t) * 140 * u))
        c.groove(pts, 3, 4)
        c.glow("line", pts[2:-1], "magenta", 2)
    for i in range(8):
        c.assign("poly", [(m, n)] + [(m + math.cos(q) * 260, n + math.sin(q) * 260) for q in [(i + k / 4) * math.tau / 8 for k in range(5)]], pc[i])
    return c.finish()


def heart():
    """What sleeps in it: a ship grown out of crystal."""
    c = Body(270, 214)
    m, n = 134.5, 106.5
    rng = random.Random(4)
    c.part("ship")
    tk = [c.part("crystal_%d" % i, parent="ship", explosive=18) for i in range(5)]
    core = c.part("heart", parent="ship", critical=.5)
    gun = [c.part("gun_%d" % i, parent="ship") for i in range(10)]
    pl = [c.part("ring_%d" % i, parent="ship", armor=6) for i in range(5)]
    for k in range(26):  # spikes
        q = k * 360 / 26 + rng.uniform(-5, 5)
        L = rng.uniform(.66, 1)
        x, y = m + math.cos(math.radians(q)) * 130 * L, n + math.sin(math.radians(q)) * 102 * L
        ax, ay = -math.sin(math.radians(q)) * 11, math.cos(math.radians(q)) * 11
        bx, by = m + math.cos(math.radians(q)) * 48, n + math.sin(math.radians(q)) * 40
        c.add("poly", [(bx + ax, by + ay), (x, y), (bx - ax, by - ay)], "petal" if k % 2 else "violet", 8, 7, "ridge")
    c.add("ellipse", box(m, n, 78, 64), "obsidian", 8, 14, "dome")
    for k in range(10):
        q = k * 36 + 18
        x, y = m + math.cos(math.radians(q)) * 66, n + math.sin(math.radians(q)) * 53
        ex, ey = m + math.cos(math.radians(q)) * 88, n + math.sin(math.radians(q)) * 73
        c.add("line", [(x, y), (ex, ey)], "gunmetal", 6, 2, width=7)
        c.add("ellipse", box(x, y, 8), "steel", 5, 5, "dome")
        c.glow("ellipse", box(x, y, 3), "red")
        c.guns.append((ex, ey))
        c.post += [("ellipse", box(x, y, 9), gun[k]), ("line", [(x, y), (ex, ey)], gun[k])]
    for k in range(5):
        x, y = pol(m, n, 40, k * 72 - 90)
        tank(c, x, y, 11, 11, "magenta", tk[k])
        slab(c, "poly", arc_poly(22, 29, k * 72 - 78, k * 72 - 30, m, n, 6), pl[k])
    c.add("ellipse", box(m, n, 20), "gold", 4, 3, solid=False)
    c.glow("ellipse", box(m, n, 15), "ember")
    c.add("ellipse", box(m, n, 5, 13), "obsidian", 1, 2, solid=False)
    c.post.append(("ellipse", box(m, n, 20), core))
    return c.finish()


def geode():
    sc, rock, ship = Scene("space"), crust(), heart()
    X, Y = 450, 186
    sc.put(ship, (X, Y + 4))
    sc.halo((X + 34, Y + 34), 70, hexc("e030c8"), 6)
    shell = sc.put(rock, (X, Y)).tint((34, 26, 44), .2)
    # one big hole dug, one small
    big_, small = (X + 40, Y + 42), (X - 104, Y + 62)
    for p, r in (((0, 0), 56), ((44, -30), 38), ((-44, 12), 36), ((48, 38), 40), ((4, 62), 36), ((82, 14), 34), ((-32, -36), 36), ((8, -44), 34), ((84, 50), 30)):
        shell.hole(off(big_, *p), r, sc.rng)
    for p, r in (((0, 0), 17), ((-12, 14), 13), ((-22, 30), 12), ((-30, 44), 12)):
        shell.hole(off(small, *p), r, sc.rng)
    for p, r in (((-30, -86), 9), ((-60, -40), 7), ((110, -60), 8)):
        shell.hole(off((X, Y), *p), r, sc.rng)
    # pieces of crust drift off as asteroids
    for (x0, y0, x1, y1), p, q, k in (((250, 160, 336, 250), (742, 322), 40, .8), ((206, 176, 276, 236), (650, 404), 100, .7), ((70, 190, 130, 250), (244, 356), 24, .72)):
        chip = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        shape = Image.new("L", chip.size, 0)
        w, h = chip.size
        ImageDraw.Draw(shape).polygon([(w / 2 + math.cos(j * .698) * w * sc.rng.uniform(.32, .5), h / 2 + math.sin(j * .698) * h * sc.rng.uniform(.32, .5)) for j in range(9)], fill=255)
        chip.paste(rock.img.crop((x0, y0, x1, y1)), (0, 0), shape)
        sc.put(chip, p, q, k)
    for i in range(26):
        q = sc.rng.uniform(-.2, 1.9)
        r = sc.rng.uniform(120, 220)
        sc.lump(off(big_, math.cos(q) * r, math.sin(q) * r), sc.rng.uniform(1.5, 5), (104, 91, 82, 255), sc.md)
    # it can only fire out of the holes
    for q in (18, 36, 54, 72, 90, 108):
        t = math.radians(q)
        for i in range(4):
            r = 84 + i * 50 + (q // 18 % 2) * 22
            sc.ball((X + 44 + math.cos(t) * (r + 34), Y + 34 + math.sin(t) * (r + 24)))
    for i in range(3):
        sc.ball((small[0] - 32 - i * 22, small[1] + 60 + i * 44))
    sc.me((376, 474))
    sc.gun((376, 434), -.12, 6, 38)
    sc.note(600, 470, "IT CAN ONLY FIRE OUT OF", (576, 420), PINK)
    sc.note(600, 492, "THE HOLES YOU MAKE", None, PINK)
    sc.note(20, 420, "A SMALL HOLE:", (small[0] - 26, small[1] + 42), YELLOW)
    sc.note(20, 442, "LITTLE COMES OUT,", None, YELLOW)
    sc.note(20, 464, "BUT LITTLE GETS IN", None, YELLOW)
    return sc, [(rock, (0, 0), 0), (ship, (340, 0), 0)]


# --- 6 Bloom -------------------------------------------------------------------------------------
def petal_at(m, q, r0, r1, w):
    """A pointed petal from r0 to r1 px off the middle, w wide."""
    t = math.radians(q)
    ux, uy = math.cos(t), math.sin(t)
    pts = []
    for k in range(13):
        u = k / 12
        pts.append((r0 + (r1 - r0) * u, w / 2 * (math.sin(math.pi * u ** .8) * .92 + .3 * (1 - u))))
    return [(m + ux * r - uy * s, m + uy * r + ux * s) for r, s in pts] + [(m + ux * r + uy * s, m + uy * r - ux * s) for r, s in reversed(pts)]


def bloom_open():
    c = Body(340, 340)
    m = 169.5
    c.part("disc")
    sep = [c.part("sepal_%d" % i, parent="disc", armor=6) for i in range(8)]
    out = [c.part("petal_%d" % i, parent="disc", lift=.09) for i in range(8)]
    inn = [c.part("inner_%d" % i, parent="disc", lift=.035) for i in range(8)]
    tk = [c.part("nectar_%d" % i, parent="disc", explosive=14) for i in range(4)]
    core = c.part("pistil", parent="disc", critical=.5)
    st = [c.part("stamen_%d" % i, parent="disc") for i in range(8)]
    for i in range(8):
        g = petal_at(m, i * 45 + 22.5, 60, 160, 34)
        c.add("poly", g, "teal", 4, 8, "ridge")
        c.assign("poly", g, sep[i])
    for i in [0, 2, 4, 6, 1, 3, 5, 7]:
        q = i * 45
        g = petal_at(m, q, 34, 168, 88)
        c.add("poly", g, "petal", 7, 26, "dome")
        for s in (-24, -12, 12, 24):
            c.groove([pol(m, m, 52, q), pol(m, m, 104, q + s * .62), pol(m, m, 146, q + s * .28)], .9)
        c.glow("line", [pol(m, m, 60, q), pol(m, m, 138, q)], "magenta", 2)
        c.assign("poly", g, out[i])
    for i in [1, 3, 5, 7, 0, 2, 4, 6]:
        q = i * 45 + 22.5
        g = petal_at(m, q, 20, 96, 48)
        c.add("poly", g, "violet", 6, 14, "dome")
        c.groove([pol(m, m, 34, q), pol(m, m, 84, q)], 1.2)
        c.assign("poly", g, inn[i])
    c.add("ellipse", box(m, m, 39), "gold", 7, 12, "dome")
    for i in range(4):
        x, y = pol(m, m, 25, i * 90 + 45)
        tank(c, x, y, 7, 7, "ember", tk[i])
    for i in range(8):
        x, y = pol(m, m, 41, i * 45)
        c.add("line", [pol(m, m, 28, i * 45), pol(m, m, 54, i * 45)], "gold", 5, 2, width=5)
        c.add("ellipse", box(*pol(m, m, 55, i * 45), 6), "crimson", 6, 5, "dome")
        c.glow("ellipse", box(*pol(m, m, 55, i * 45), 2.5), "red")
        c.guns.append(pol(m, m, 58, i * 45))
        c.assign("line", [pol(m, m, 36, i * 45), pol(m, m, 60, i * 45)], st[i], width=12)
    c.add("ellipse", box(m, m, 14), "obsidian", 2, 2, solid=False)
    c.glow("ellipse", box(m, m, 11), "acid")
    c.post.append(("ellipse", box(m, m, 14), core))
    return c.finish()


def bloom_core():
    c = Body(120, 150)
    c.part("disc")
    c.add("ellipse", box(59.5, 74.5, 46, 60), "obsidian", 6, 20, "dome")
    c.add("ellipse", box(59.5, 82, 32), "gold", 7, 10, "dome")
    c.glow("ellipse", box(59.5, 82, 17), "acid")
    c.add("ellipse", box(59.5, 82, 5, 14), "obsidian", 1, 2, solid=False)
    return c.finish()


def bloom_bud():
    """Closed: its petals folded over the middle, plated backs outside, point down."""
    c = Body(190, 270)
    m = 94.5
    c.part("disc")
    pt = [c.part("petal_%d" % i, parent="disc", **({"armor": 6} if i < 2 else {})) for i in range(5)]
    c.add("line", [(m, 4), (m, 40)], "teal", 6, 4, width=14)
    for k in range(5):  # sepals round the stem
        q = 200 + k * 35
        c.add("poly", petal_at(m, q, 10, 84, 30), "teal", 3, 6, "ridge")
    # (it is drawn round m, m: the bud hangs lower)
    fold = lambda x0, x1, w: [(m, 30), (x0, 66), (x0 - w * .1, 128), ((x0 + m) / 2 - w * .1, 200), (m, 266), ((x1 + m) / 2 + w * .1, 200), (x1 + w * .1, 128), (x1, 66)]
    c.add("poly", fold(16, 173, 0), "petal", 12, 60, "dome")
    for i, (x0, x1) in enumerate(((14, 66), (123, 175), (36, 96), (93, 153), (62, 127))):
        c.add("poly", fold(x0, x1, 10), "petal", 5, 16, "dome")
        c.assign("poly", fold(x0, x1, 10), pt[i])
    for x0, x1 in ((30, 50), (62, 78)):
        c.groove([(m - (m - x0) * .5, 52), (x0, 110), (x1, 180), (m - 3, 250)], 1.4, 2, mirror=True)
    c.glow("line", [(m, 60), (m, 236)], "magenta", 2)
    return c.finish()


def bloom():
    sc, o, b, k_ = Scene("descent"), bloom_open(), bloom_bud(), bloom_core()
    X, Y = 270, 178
    flower = sc.put(o, (X, Y), 11)
    holes = (((86, 46), 13), ((104, 62), 11), ((70, 66), 9), ((-104, -30), 10), ((-30, 118), 12), ((-44, 106), 9))
    for p, r in holes:
        flower.hole(off((X, Y), *p), r, sc.rng)
    for ring, r in ((0, 196), (1, 244), (2, 292)):
        for i in range(24):
            q = i * 15 + ring * 7.5
            p = pol(X, Y, r, q)
            if p[0] < 560 and 0 < p[1] < 530 and p[0] > 6:
                sc.ball(p)
    for s in (-1, 1):  # the air it catches
        for k in range(4):
            x = X + s * (60 + k * 34)
            sc.fd.line([(x, 420 - k * 16), (x + s * 5, 380 - k * 16), (x + s * 16, 350 - k * 16)], fill=a(WHITE, 90), width=3)
    p1 = (302, 474)
    sc.me(p1)
    sc.gun((302, 434), 0, 3, 36)
    # closed, diving
    U, V = 762, 196
    for i in range(70):
        x = U + sc.rng.uniform(-88, 88)
        y = V - 60 - sc.rng.uniform(0, 160) + abs(x - U) * .7
        sc.fd.line([(x, y), (x, y - sc.rng.uniform(26, 80))], fill=a(PINK if i % 2 else YELLOW, 120), width=2)
    sc.put(k_, (U, V - 14))
    bud = sc.put(b, (U, V))
    for p, r in (((30, 6), 17), ((46, 20), 13), ((20, 24), 14), ((-46, -34), 8), ((-20, 62), 9)):
        bud.hole(off((U, V), *p), r, sc.rng)
    sc.halo((U + 30, V + 14), 40, hexc("6cd828"), 24)
    sc.arrow((U, V + 142), (U, V + 204), WHITE, 6)
    old = sc.mine
    p2 = (846, 446)
    sc.put(Ship("player", p2, 1.0, player=True).img, p2)
    sc.ring(p2, 41, CYAN, 90)
    ang = math.atan2(U + 34 - p2[0], p2[1] - V - 14)
    sc.gun(off(p2, -14, -40), ang, 6, 34)
    sc.mine = old
    sc.td.line((556, 0, 556, VH), fill=INK, width=8)
    sc.td.line((556, 0, 556, VH), fill=YELLOW, width=2)
    big(sc.td, 14, 12, "1", YELLOW, 3)
    big(sc.td, 572, 12, "2", YELLOW, 3)
    sc.note(20, 474, "OPEN: BRAKES", None, WHITE)
    sc.note(20, 496, "AND FIRES", None, WHITE)
    sc.note(576, 330, "CLOSED:", None, WHITE)
    sc.note(576, 352, "IT DIVES", None, WHITE)
    sc.note(790, 60, "YOUR HOLES", (U + 42, V + 2), YELLOW)
    sc.note(790, 82, "STAY OPEN", None, YELLOW)
    return sc, [(o, (0, 0), 0), (b, (290, 0), 0)]


# --- 7 Scorpion ----------------------------------------------------------------------------------
def scorpion_hull():
    c = Body(420, 262)
    m = 209.5
    c.part("body", lift=.3)
    leg = [[c.part("leg_%s%d" % (n, i), parent="body", lift=.06) for i in range(4)] for n in "lr"]
    arm = [c.part("claw_l", parent="body"), c.part("claw_r", parent="body")]
    tk = [c.part("gland_%d" % i, parent="body", explosive=17) for i in range(4)]
    eye = c.part("eyes", parent="body", critical=.5)
    back = [c.part("back_%d" % i, parent="body", armor=6) for i in range(3)]
    pin = [c.part("pincer_%d" % i, parent="claw_l" if i < 2 else "claw_r", armor=7) for i in range(4)]
    tu = [c.part("turret_%d" % i, parent="body") for i in range(2)]
    for i, (a0, kx, ky, fx, fy) in enumerate(((128, 82, 66, 34, 28), (142, 66, 100, 12, 82), (156, 70, 138, 22, 146), (168, 92, 164, 60, 196))):
        for g, w, mat in (([(m - 36, a0 - 8), (kx + 34, ky + 8)], 13, "chitin"), ([(kx + 34, ky + 8), (kx, ky)], 11, "chitin"), ([(kx, ky), (fx, fy)], 7, "gold")):
            for s in (0, 1):
                gg = c._mirror("line", g) if s else g
                c.add("line", gg, mat, 6, 4, "dome", width=w)
                c.assign("line", gg, leg[s][i], width=w + 1)
        c.add("ellipse", box(kx, ky, 7), "gold", 4, 4, "dome", mirror=True)
    # arms and claws, reaching forward
    for g, w in (([(m - 34, 178), (m - 88, 188)], 20), ([(m - 88, 188), (m - 118, 168)], 18)):
        c.add("line", g, "chitin", 8, 8, "dome", width=w, mirror=True)
    c.add("ellipse", box(m - 88, 188, 12), "gold", 4, 6, "dome", mirror=True)
    palm = [(m - 144, 150), (m - 108, 152), (m - 92, 178), (m - 98, 204), (m - 116, 216), (m - 146, 208), (m - 160, 180)]
    c.add("poly", palm, "chitin", 11, 18, "dome", mirror=True)
    outer = [(m - 158, 186), (m - 166, 214), (m - 156, 242), (m - 130, 260), (m - 138, 240), (m - 138, 218), (m - 130, 204)]
    inner = [(m - 100, 190), (m - 88, 212), (m - 92, 236), (m - 116, 254), (m - 106, 232), (m - 112, 212), (m - 122, 204)]
    for g in (outer, inner):
        c.add("poly", g, "gold", 7, 7, "ridge", mirror=True)
    for s in (0, 1):
        for g in (palm, outer, inner):
            c.assign("poly", c._mirror("poly", g) if s else g, arm[s])
        c.assign("line", c._mirror("line", [(m - 44, 180), (m - 88, 188), (m - 118, 168)]) if s else [(m - 44, 180), (m - 88, 188), (m - 118, 168)], arm[s], width=24)
    for i, g in enumerate(([(m - 146, 160), (m - 118, 158), (m - 124, 184), (m - 152, 184)], [(m - 114, 158), (m - 106, 162), (m - 97, 180), (m - 120, 184)])):
        slab(c, "poly", g, pin[i])
        slab(c, "poly", c._mirror("poly", g), pin[3 - i])
    # abdomen, back to front
    for k, (y, r) in enumerate(((22, 24), (42, 33), (64, 41), (88, 47), (112, 50))):
        c.add("ellipse", box(m, y, r, 17), "chitin", 7, 12, "dome")
        c.groove([(m - r + 5, y + 10), (m, y + 15), (m + r - 5, y + 10)], 1.6, 2)
    c.add("poly", c.sym([(m - 42, 112), (m - 60, 140), (m - 56, 176), (m - 32, 202), (m - 12, 208)]), "chitin", 9, 18, "dome")
    for i, (y, r) in enumerate(((44, 20), (68, 27), (93, 31))):
        slab(c, "poly", c.sym([(m - r, y - 8), (m - r - 3, y + 5), (m - 8, y + 11)]), back[i])
    for i, (x, y) in enumerate(((m - 34, 124), (m + 34, 124), (m - 36, 160), (m + 36, 160))):
        tank(c, x, y, 11, 11, "acid", tk[i])
    c.groove([(m, 112), (m, 172)], 1.6, 2)
    c.add("ellipse", box(m, 180, 25, 18), "obsidian", 3, 3, solid=False)
    for x, y, r in ((m - 9, 184, 5), (m + 9, 184, 5), (m - 18, 176, 3), (m + 18, 176, 3), (m - 5, 172, 2.5), (m + 5, 172, 2.5)):
        c.glow("ellipse", box(x, y, r), "red")
    c.post.append(("ellipse", box(m, 180, 25, 18), eye))
    for s in (-1, 1):  # jaws
        c.add("poly", [(m + s * 5, 198), (m + s * 15, 200), (m + s * 13, 218), (m + s * 4, 224)], "gold", 5, 4, "ridge")
    for i, s in enumerate((-1, 1)):
        turret(c, m + s * 20, 142, 7, "gold", tu[i], length=18)
    return c.finish()


def tail_link(r, name="link"):
    c = Body(int(r * 2) + 10, 48)
    m = (c.w - 1) / 2
    c.part(name)
    c.add("ellipse", box(m, 23.5, r, 22), "chitin", 9, r * .8, "dome")
    c.add("rect", (m - r * .7, 2, m + r * .7, 8), "gold", 3, 3)
    c.groove([(m - r + 4, 32), (m, 38), (m + r - 4, 32)], 1.8, 2)
    slab(c, "poly", [(m - r * .55, 13), (m + r * .55, 13), (m + r * .4, 27), (m - r * .4, 27)], c.part("plate", parent=name, armor=6))
    return c.finish()


def sting():
    c = Body(58, 108)
    m = 28.5
    c.part("bulb")
    sac = c.part("venom", parent="bulb", explosive=26)
    c.add("poly", c.sym([(m - 9, 46), (m - 8, 66), (m - 3, 92), (m - 1, 106)]), "gold", 9, 8, "ridge")
    c.add("ellipse", box(m, 28, 25, 26), "chitin", 10, 18, "dome")
    c.add("rect", (m - 12, 0, m + 12, 7), "gold", 3, 3)
    tank(c, m, 29, 15, 16, "acid", sac)
    return c.finish()


def crack(sc, p, r, lit, n=9):
    """The crust splits in a star."""
    for i in range(n):
        q = i * math.tau / n + sc.rng.uniform(-.25, .25)
        pts, L, c = [p], r * sc.rng.uniform(.65, 1.15), p
        for k in range(4):
            q += sc.rng.uniform(-.45, .45)
            c = off(c, math.cos(q) * L / 4, math.sin(q) * L / 4)
            pts.append(c)
        sc.ud.line(pts, fill=(20, 6, 16, 255), width=6)
        sc.ud.line(pts, fill=(212, 120, 255, 255) if lit else (134, 60, 170, 255), width=2)
        if lit:
            sc.fd.line(pts, fill=a(VIOLET, 150), width=2)


def bend(pts, u):
    """A point on a Bezier curve, and the way it goes (screen degrees)."""
    q, last = list(pts), None
    while len(q) > 1:
        last = q
        q = [(p[0] + (r[0] - p[0]) * u, p[1] + (r[1] - p[1]) * u) for p, r in zip(q, q[1:])]
    p, r = last
    return q[0], math.degrees(math.atan2(r[1] - p[1], r[0] - p[0]))


def tail_of(root, to, swing):
    """The links of its tail from root over its back to the point of the sting at to: (body, centre, turn)."""
    ctl = [root, off(root, swing * .25, -70), off(root, swing * 1.25, -60), (to[0] + swing * .3, to[1] - 190), off(to, 0, -96)]
    n, out = 200, []
    pts = [bend(ctl, k / n) for k in range(n + 1)]
    run, dist = 0.0, [0.0]
    for (p, _), (q, _) in zip(pts, pts[1:]):
        run += math.dist(p, q)
        dist.append(run)
    links = round(run / 36)
    for k in range(links):
        want = (k + .5) * run / links
        i = min(range(n + 1), key=lambda j: abs(dist[j] - want))
        out.append((tail_link(21 - 6 * k / links), pts[i][0], 90 - pts[i][1]))
    out.append((sting(), off(to, 0, -52), 0))
    return out


def scorpion():
    sc, c = Scene("wastes"), scorpion_hull()
    X, Y = 420, 168
    root = (X, Y - 108)
    tip = (694, 436)
    crack(sc, tip, 78, True, 12)
    for i in range(16):
        sc.lump(off(tip, sc.rng.gauss(0, 24), sc.rng.gauss(0, 12)), sc.rng.uniform(4, 13), (92, 190, 40, 90), sc.ud, .2)
    sc.put(c, (X, Y))
    links = tail_of(root, tip, 196)
    for b, p, q in links:
        sc.put(b, p, q, 1.0, .8)
    hurt = sc.things[-3]  # two links from the end
    for p, r in (((-15, -6), 9), ((-13, 9), 8)):
        hurt.hole(off(hurt.pos, *p), r, sc.rng)
    sc.sparks(off(hurt.pos, -12, 0), 14, YELLOW)
    sc.halo(off(tip, 0, -76), 34, hexc("6cd828"), 22)
    for i in range(20):  # crust thrown up
        q, u = sc.rng.uniform(math.pi, math.tau), sc.rng.uniform(16, 62)
        sc.lump(off(tip, math.cos(q) * u * 1.3, math.sin(q) * u * .55 + 6), sc.rng.uniform(2, 6), (74, 38, 40, 255), sc.md)
    me_ = (560, 452)
    sc.me(me_)
    ang = math.atan2(hurt.pos[0] - me_[0], me_[1] - hurt.pos[1])
    sc.gun(off(me_, 16, -38), ang, 3, 32)
    for i in range(3):
        sc.ball((X - 20 - i * 5, Y + 58 + i * 46))
        sc.ball((X + 20 + i * 5, Y + 58 + i * 46))
    sc.note(702, 474, "STUCK IN THE GROUND:", (tip[0] + 14, tip[1] + 6), YELLOW)
    sc.note(702, 496, "NOW CUT ITS TAIL", None, YELLOW)
    sc.note(738, 330, "VENOM SAC", (tip[0] + 14, tip[1] - 80), hexc("b4ff6a"))
    sc.note(20, 400, "CLAWS GUARD", (X - 134, Y + 112), WHITE)
    sc.note(20, 422, "ITS EYES", None, WHITE)
    return sc, [(c, (X, Y), 0)] + links


# --- 8 Colossus ----------------------------------------------------------------------------------
FACE = [(66, 26), (32, 48), (16, 98), (20, 150), (42, 196), (78, 232), (112, 250)]


def skull():
    c = Body(264, 262)
    m = 131.5
    c.part("skull")
    brain = c.part("mind", parent="skull", critical=.5)
    c.add("poly", c.sym([(x + (m - x) * .07, y + 3) for x, y in FACE]), "obsidian", 14, 50, "dome")
    for k in range(5):
        c.groove([(40 + k * 18, 40), (34 + k * 20, 100)], 1.2, mirror=True)
    for g in ([(30, 70), (70, 60), (112, 74)], [(26, 160), (62, 176), (96, 170), (118, 188)], [(58, 214), (100, 224)], [(m - 8, 40), (m - 8, 100)]):
        c.glow("line", g, "plasma", 2, True)
    c.add("ellipse", box(80, 124, 31, 25), "obsidian", -9, 8, solid=False, mirror=True)
    c.glow("ellipse", box(80, 126, 10), "red", mirror=True)
    c.add("poly", c.sym([(m - 9, 150), (m - 14, 172)]), "gunmetal", -6, 4, solid=False)
    c.add("rect", (70, 192, 193, 226), "gunmetal", -4, 2, solid=False)
    for k in range(9):  # teeth
        x = 78 + k * 13.4
        c.add("rect", (x - 5, 194, x + 5, 208), "steel", 5, 3, solid=False)
        c.add("rect", (x - 5, 211, x + 5, 224), "steel", 5, 3, solid=False)
    c.add("ellipse", box(m, 66, 18, 15), "obsidian", 1, 2, solid=False)
    c.glow("ellipse", box(m, 66, 13, 10), "magenta")
    c.post.append(("ellipse", box(m, 66, 18, 15), brain))
    return c.finish()


def face():
    c = Body(264, 262)
    m = 131.5
    c.part("mask")
    half = [c.part("cheek_l", parent="mask"), c.part("cheek_r", parent="mask")]
    chin, brow = c.part("chin", parent="mask"), [c.part("brow_%d" % i, parent="mask", armor=8) for i in range(2)]
    ey = [c.part("eye_%d" % i, parent="mask", explosive=16) for i in range(2)]
    gem = c.part("seal", parent="mask", armor=9)
    crown = [c.part("tower_%d" % i, parent="mask") for i in range(7)]
    for i, (x, top, w) in enumerate(((52, 30, 11), (78, 14, 12), (105, 20, 11), (m, 2, 13), (c.mx(105), 20, 11), (c.mx(78), 14, 12), (c.mx(52), 30, 11))):
        c.add("rect", (x - w, top, x + w, 70), "obsidian", 8, 3)  # a crown of towers
        c.add("rect", (x - w + 4, top + 4, x + w - 4, 60), "gunmetal", 3, 2, solid=False)
        for y in range(int(top) + 9, 44, 7):
            c.glow("rect", (x - 3, y, x - 2, y + 1), "plasma")
            c.glow("rect", (x + 2, y, x + 3, y + 1), "plasma")
        c.assign("rect", (x - w - 1, top, x + w + 1, 48), crown[i])
    c.add("poly", c.sym(FACE), "gold", 15, 46, "dome")
    for g in ([(20, 146), (52, 160), (84, 196), (92, 236)], [(30, 176), (62, 186), (76, 226)], [(44, 60), (70, 84), (m - 16, 92)]):
        c.groove(g, 2, 2, mirror=True)
    c.assign("rect", (0, 134, 100, 230), half[0])
    c.assign("rect", (163, 134, 263, 230), half[1])
    c.assign("poly", c.sym([(92, 190), (74, 200), (78, 236), (112, 252)]), chin)
    c.add("poly", c.sym([(m - 9, 104), (m - 13, 140), (m - 23, 172), (m - 11, 182)]), "gold", 9, 11, "ridge")  # nose
    c.add("poly", [(38, 116), (76, 112), (114, 134), (106, 148), (72, 150), (46, 138)], "obsidian", -8, 5, solid=False, mirror=True)
    for i in range(2):
        g = [(52, 126), (78, 122), (104, 135), (98, 143), (74, 144), (58, 137)]
        gg = c._mirror("poly", g) if i else g
        c.glow("poly", gg, "plasma")
        c.add("ellipse", box(c.mx(80) if i else 80, 133, 5, 9), "obsidian", 1, 2, solid=False)
        c.assign("poly", c._mirror("poly", [(38, 116), (76, 112), (114, 134), (106, 148), (72, 150), (46, 138)]) if i else [(38, 116), (76, 112), (114, 134), (106, 148), (72, 150), (46, 138)], ey[i])
        c.guns.append((c.mx(80) if i else 80, 142))
    for i in range(2):
        g = [(24, 98), (66, 94), (120, 118), (120, 132), (76, 112), (30, 116)]
        gg = c._mirror("poly", g) if i else g
        c.add("poly", gg, "steel", 9, 6, "ridge", solid=False)
        slab(c, "poly", gg, brow[i])
    c.add("poly", c.sym([(82, 200), (70, 206), (84, 222), (112, 226)]), "obsidian", -6, 3, solid=False)
    for x in range(88, 132, 11):
        c.glow("rect", (x, 206, x + 5, 218), "plasma", mirror=True)
    c.guns.append((m, 222))
    slab(c, "poly", c.sym([(m - 5, 58), (m - 22, 76), (m - 5, 98)]), gem)
    c.add("ellipse", box(m, 78, 9), "redglass", 4, 5, "dome", solid=False)
    return c.finish()


def hand(pose):
    """Its right hand seen from the back, fingers down. pose: length of each finger."""
    c = Body(204, 270)
    c.part("palm", lift=.5)
    c.add("rect", (62, 2, 142, 26), "obsidian", 5, 4)
    for k in range(4):
        c.glow("rect", (70 + k * 18, 2, 80 + k * 18, 7), "plasma")
    names, x0 = ("little", "ring", "middle", "index"), (54, 87, 120, 153)
    spread = {"open": (13, 5, -3, -11), "point": (3, 1, 0, -1), "fist": (2, 1, 0, -1)}[pose]
    length = {"open": (84, 104, 110, 96), "point": (38, 42, 42, 116), "fist": (40, 44, 44, 40)}[pose]
    for i in range(4):
        p = c.part(names[i], parent="palm")
        t = math.radians(90 + spread[i])
        ux, uy = math.cos(t), math.sin(t)
        at = lambda d, i=i: (x0[i] + ux * d, 118 + uy * d)
        L = length[i]
        cuts = (0, .42, .74, 1) if L > 60 else (0, .55, 1)
        for u, v in zip(cuts, cuts[1:]):
            w = 27 - 4 * u
            g = [off(at(L * u + 5), -uy * w / 2, ux * w / 2), off(at(L * v - 2), -uy * (w - 3) / 2, ux * (w - 3) / 2),
                 off(at(L * v + 3), 0, 0), off(at(L * v - 2), uy * (w - 3) / 2, -ux * (w - 3) / 2), off(at(L * u + 5), uy * w / 2, -ux * w / 2)]
            c.add("ellipse", box(*at(L * u + 2), 11), "obsidian", 4, 6, "dome")
            c.add("poly", g, "gold", 9, 11, "dome")
            c.assign("poly", g, p)
            c.assign("ellipse", box(*at(L * u + 2), 11), p)
        c.add("ellipse", box(*at(L - 4), 7), "obsidian", 2, 3, "dome", solid=False)
        c.glow("ellipse", box(*at(L - 4), 4), "plasma")
        c.guns.append(at(L - 1))
    th = c.part("thumb", parent="palm")
    path = [(168, 66), (190, 100), (188, 136)] if pose == "open" else [(164, 70), (178, 104), (156, 134)]
    for p, q in zip(path, path[1:]):
        c.add("line", [p, q], "gold", 9, 11, "dome", width=24)
        c.assign("line", [p, q], th, width=26)
    for q in path[:2]:
        c.add("ellipse", box(*q, 12), "obsidian", 3, 6, "dome")
        c.assign("ellipse", box(*q, 12), th)
    palm = [(50, 28), (154, 28), (172, 62), (170, 124), (40, 124), (38, 62)]
    c.add("poly", palm, "gold", 11, 18, "dome")
    c.add("poly", [(66, 42), (138, 42), (150, 70), (146, 96), (60, 96), (56, 70)], "gunmetal", 3, 4, solid=False)
    tank(c, 103, 68, 19, 15, "ember", c.part("tendon", parent="palm", explosive=20))
    for i in range(4):  # plated knuckles
        slab(c, "rect", (x0[i] - 13, 102, x0[i] + 13, 121), c.part("knuckle_%d" % i, parent="palm", armor=7))
    return c.finish()


def colossus():
    sc, f, s = Scene("city"), face(), skull()
    point, flat = hand("point"), hand("open")
    X, Y = 480, 142
    # the eye that is left looks down its side; the other side is blind
    sc.fd.polygon([(X - 52, Y + 4), (4, 520), (300, 540)], fill=a(PLASMA, 26))
    sc.ud.polygon([(X + 52, Y + 4), (650, 540), (956, 540), (956, 330)], fill=(0, 0, 0, 90))
    sc.put(s, (X, Y))
    mask = sc.put(f, (X, Y))
    for p, r in (((54, 4), 20), ((74, 24), 22), ((92, 2), 16), ((62, 52), 24), ((44, 76), 17), ((92, 40), 14), ((30, 58), 9)):
        mask.hole(off((X, Y), *p), r, sc.rng)
    for p, r in (((-88, 44), 6), ((-14, -44), 5), ((-60, 66), 7)):
        mask.hole(off((X, Y), *p), r, sc.rng)
    for i in range(20):
        sc.smoke((X + 60 + sc.rng.uniform(-10, 10) + i * 1.6, Y + 4 - i * 5), 5 + i * .7, 80 - i * 3)
    sc.bits((X + 78, Y + 70), 60, 12, (184, 131, 43, 255))
    # one hand points where the eye looks, and fires
    L = (212, 176)
    sc.put(point.img.transpose(Image.FLIP_LEFT_RIGHT), L, 0)
    tip = L[0] - (153 - 102), L[1] - 135 + 236
    for w, col, al in ((13, "1278b0", 90), (9, "2ab8f0", 160), (5, "e8fcff", 255)):
        sc.fd.rectangle((tip[0] - w, tip[1], tip[0] + w, VH), fill=a(hexc(col), al))
    sc.halo(tip, 26, PLASMA, 28)
    # the other gropes for the player with a finger gone
    R = (752, 178)
    rh = sc.put(flat, R, 0)
    ix = R[0] - 102 + 153
    rh.cut(lambda x, y: not (y > R[1] - 135 + 126 and x > ix - 16 and x < ix + 44 and y < R[1] + 110) or x > ix + 27 and y < R[1] + 10)
    rh.hole((ix, R[1] - 6), 8, sc.rng)
    sc.sparks((ix, R[1] + 2), 16, YELLOW)
    bit = flat.img.crop((136, 138, 192, 226))
    ImageDraw.Draw(bit).rectangle((38, 0, 56, 13), fill=(0, 0, 0, 0))  # a corner of the thumb
    sc.put(bit, (878, 392), 38, .95)
    sc.me((660, 462))
    sc.gun((652, 422), -.36, 6, 38)
    for i in range(4):
        sc.ball((X - 20 - i * 22, Y + 128 + i * 50))
        sc.ball((X + 4 - i * 4, Y + 128 + i * 50))
    sc.note(216, 474, "IT FIRES WHERE IT", (tip[0] + 12, 480), CYAN)
    sc.note(216, 496, "LAST SAW YOU", None, CYAN)
    sc.note(720, 474, "EYE SHOT OUT:", (694, 460), YELLOW)
    sc.note(720, 496, "BLIND ON THIS SIDE", None, YELLOW)
    sc.note(704, 300, "NO FINGER, NO BEAM", (ix, R[1] + 10), WHITE)
    return sc, [(f, (0, 0), 0), (point, (-250, 10), 0), (flat, (250, 10), 0)]


# --- the sheet -----------------------------------------------------------------------------------
DESIGNS = [
    ("galleon", galleon, "OCEAN", ("FIRES ITS TEN GUNS ONE AFTER THE OTHER,", "THEN COMES ABOUT TO SHOW ITS OTHER SIDE,", "AND ITS CABIN SWINGS PAST YOU.")),
    ("express", express, "EARTH", ("AN ARMOURED TRAIN THAT LAYS ITS OWN TRACK.", "GUNS, FUEL, CARGO: EACH CAR DOES ONE THING.", "WHAT YOU SHOOT OFF IS GONE NEXT TIME ROUND.")),
    ("roc", roc, "CLOUDS", ("A GREAT BIRD WITH 34 FEATHERS IN ITS WINGS.", "THEY CARRY IT, AND THEY MAKE THE WIND.", "PLUCK ONE SIDE AND IT VEERS.")),
    ("icarus", icarus, "EDGE OF SPACE", ("A SATELLITE THAT BURNS YOU WITH SUNLIGHT.", "36 CELLS FEED ITS BEAM: EVERY ONE YOU", "BREAK MAKES IT THINNER.")),
    ("geode", geode, "SPACE", ("AN ASTEROID WITH A SHIP INSIDE. DIG IT", "OUT, BUT CHOOSE WHERE: EVERY HOLE LETS", "YOUR SHOTS IN AND ITS SHOTS OUT.")),
    ("bloom", bloom, "ALIEN DESCENT", ("ITS PETALS ARE ITS PARACHUTE. FULL OF", "HOLES THEY BRAKE LESS AND SHIELD LESS,", "UNTIL IT DROPS OUT OF THE SKY.")),
    ("scorpion", scorpion, "ALIEN WASTES", ("STABS AT YOU WITH A TAIL AS LONG AS THE", "SCREEN IS HIGH. IF IT MISSES, IT IS STUCK,", "AND THE VENOM SAC IS A BOMB.")),
    ("colossus", colossus, "ALIEN CITY - FINAL", ("A GOLDEN FACE AND TWO HANDS THAT POINT,", "PUNCH AND GUARD. SHOOT OUT AN EYE TO BLIND", "THAT SIDE. BEHIND THE MASK IS ANOTHER FACE.")),
]


def card(i):
    """One boss: its scene, and under it the name, what is new, and its parts."""
    name, fn, stage, lines = DESIGNS[i]
    sc, bodies = fn()
    im = Image.new("RGBA", (VW, VH + STRIP), INK)
    im.alpha_composite(sc.render(), (0, 0))
    d = ImageDraw.Draw(im)
    d.line((0, VH, VW, VH), fill=SLATE, width=2)
    x = big(d, 16, VH + 16, "%d %s" % (i + 1, name), YELLOW, 3)
    text(d, 16 + x + 14, VH + 25, stage, CYAN, 2)
    for k, t in enumerate(lines):
        text(d, 16, VH + 62 + k * 26, t, MIST, 2)
    x0 = min(p[0] - b.w / 2 for b, p, _ in bodies)
    y0 = min(p[1] - b.h / 2 for b, p, _ in bodies)
    x1 = max(p[0] + b.w / 2 for b, p, _ in bodies)
    y1 = max(p[1] + b.h / 2 for b, p, _ in bodies)
    parts = Image.new("RGBA", (int(x1 - x0) + 40, int(y1 - y0) + 40), (0, 0, 0, 0))
    for n, (b, p, rot) in enumerate(bodies):
        m = b.map.copy()
        if b.w * b.h < max(q.w * q.h for q, _, _ in bodies):  # every small body in a colour of its own
            tone = tuple(int(v * 255) for v in colorsys.hsv_to_rgb(n * 0.381966 % 1, .55, .95)) + (255,)
            px = m.load()
            for x, y in b.cells():
                if px[x, y] == (235, 235, 235, 255):
                    px[x, y] = tone
        m = m.rotate(rot, Image.NEAREST, expand=True)
        parts.alpha_composite(m, (int(p[0] - x0 + 20 - m.width / 2), int(p[1] - y0 + 20 - m.height / 2)))
    parts = parts.crop(parts.getbbox())
    k = min(330 / parts.width, (STRIP - 16) / parts.height, 0.6)
    parts = parts.resize((int(parts.width * k), int(parts.height * k)), Image.NEAREST)
    im.alpha_composite(parts, (VW - 176 - parts.width // 2, VH + STRIP // 2 - parts.height // 2 + 1))
    solid = sum(len(b.cells()) for b, _, _ in bodies)
    plated = sum(1 for b, _, _ in bodies for x, y in b.cells() if b.at(x, y).get("armor"))
    print("%s: %d bodies, %d px, %d%% plates, %d guns" % (name, len(bodies), solid, round(100 * plated / solid), sum(len(b.guns) for b, _, _ in bodies)))
    return im.tobytes()


def sheet(picked):
    M, HEAD = 12, 58
    cols = 2 if len(picked) > 1 else 1
    rows = -(-len(picked) // cols)
    im = Image.new("RGBA", (M + cols * (VW + M), HEAD + rows * (VH + STRIP + M)), (10, 11, 18, 255))
    d = ImageDraw.Draw(im)
    x = big(d, M, 16, "EIGHT MORE BOSSES", WHITE, 3)
    text(d, M + x + 24, 14, "SCENES AT GAME SIZE. PARTS: CHECKER - TANK, HATCHED - PLATE,", MIST, 2)
    text(d, M + x + 24, 34, "PINK STRIPES - CRITICAL, RED DOTS - GUNS", MIST, 2)
    with Pool(min(4, len(picked))) as pool:
        for n, raw in enumerate(pool.imap(card, picked)):
            im.alpha_composite(Image.frombytes("RGBA", (VW, VH + STRIP), raw), (M + n % cols * (VW + M), HEAD + n // cols * (VH + STRIP + M)))
    return im.convert("RGB").point(lambda v: min(255, (v + 4) // 8 * 8))  # fewer shades: the file is a third smaller


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args.pop() if args and args[-1].endswith(".png") else os.path.join(SKETCHES, "boss_concepts_extra.png")
    if args and out.startswith(SKETCHES):
        sys.exit("some of them only: name an out.png as well, the sheet has all eight")
    sheet([i for i, g in enumerate(DESIGNS) if not args or g[0] in args]).save(out, optimize=True)
    print("sheet written")
