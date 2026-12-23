"""Concept sheet of the eight bosses in docs/todo/bosses-extra.md: each in its stage at the game's true size (960x540), doing
what makes it special, with its part mask under it. Hard-surface style (tools/hs.py), front = bottom.
run: python tools/boss_extra_sketches.py -> docs/todo/sketches/boss_concepts_extra.png
     python tools/boss_extra_sketches.py medusa stilt out.png -> only those, into a file of your own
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
        ImageDraw.Draw(soft).rectangle((14, 14, 150, 170), fill=255)
        soft = soft.filter(ImageFilter.GaussianBlur(6))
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

    def wreck(self, name, pos, rot=0.0):
        s = Ship(name, pos, 1.0, rot)
        return self.put(s.img, pos)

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

    def spots(self, pts, r, col=hexc("ff9a3c")):
        """The breathing glow over tanks that can still blow."""
        for p in pts:
            self.dot(p, r * 1.5, col, 38)
            self.ring(p, r * 1.6, col, 70)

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


# --- 1 Dredger -----------------------------------------------------------------------------------
CRANES = (74, 196, 363, 485)  # x of its four crane arms


def dredger_hull():
    c = Body(560, 200)
    c.part("hull", lift=.2)
    pod = [c.part("pod_l", parent="hull", lift=.4), c.part("pod_r", parent="hull", lift=.4)]
    eng = [c.part("engine_%d" % i, parent="hull", thrust=.25) for i in range(4)]
    arm = [c.part("crane_%d" % i, parent="hull") for i in range(4)]
    tk = [c.part("tank_%d" % i, parent="hull", explosive=16) for i in range(4)]
    br = c.part("bridge", parent="hull", critical=.5)
    tu = [c.part("turret_%d" % i, parent="hull") for i in range(4)]
    pl = [c.part("bow_l", parent="hull", armor=6), c.part("bow_r", parent="hull", armor=6),
          c.part("lip_l", parent="hull", armor=6), c.part("lip_r", parent="hull", armor=6)]
    for i, x in enumerate((130, 172, c.mx(172), c.mx(130))):  # engines at the rear edge
        c.add("rect", (x - 13, 14, x + 13, 40), "gunmetal", 4, 5)
        c.add("rect", (x - 9, 12, x + 9, 16), "obsidian", 1, 1)
        c.glow("rect", (x - 7, 13, x + 7, 15), "ember")
        c.post.append(("rect", (x - 14, 8, x + 14, 32), eng[i]))
    c.add("poly", c.sym([(200, 26), (96, 30), (40, 44), (6, 74), (6, 88), (40, 112), (110, 124), (230, 128)]), "crimson", 4, 9)
    c.add("poly", c.sym([(204, 34), (104, 38), (58, 50), (30, 74), (30, 86), (58, 104), (112, 115), (230, 119)]), "gunmetal", 2.5, 3, solid=False)
    for x in range(50, 280, 15):
        c.groove([(x, 36), (x, 122)], .9, mirror=True)
    c.groove([(40, 80), (232, 80)], 1.1, mirror=True)
    c.erase("rect", (236, 62, c.mx(236), 108))  # the open well
    c.add("rect", (231, 57, c.mx(231), 61), "gold", 3, 1.5)
    c.add("rect", (231, 109, c.mx(231), 113), "gold", 3, 1.5)
    for x in (231, c.mx(235)):
        c.add("rect", (x, 57, x + 4, 113), "gold", 3, 1.5)
    for x in (258, 301):  # gantry over the well
        c.add("line", [(x, 58), (x, 112)], "steel", 3, 1, "flat", width=4)
    c.add("line", [(236, 85), (323, 85)], "steel", 3, 1, "flat", width=3)
    c.add("ellipse", box(279.5, 85, 9), "gold", 5, 4, "dome")
    for i, s in enumerate((1, -1)):  # lift pods at both ends
        x = 34 if s > 0 else c.mx(34)
        c.add("ellipse", box(x, 80, 30, 38), "steel", 4, 7, "dome")
        c.add("ellipse", box(x, 80, 20, 27), "obsidian", -3, 2, solid=False)
        for k in range(3):
            c.add("line", [(x, 80), pol(x, 80, 21, k * 120 + 25)], "gunmetal", 3, 1, "flat", solid=False, width=4)
        c.add("ellipse", box(x, 80, 6), "gold", 3, 3, "dome", solid=False)
        c.post.append(("ellipse", box(x, 80, 31, 39), pod[i]))
    for i, x in enumerate(CRANES):
        for dx in (-13, 13):  # two girders that meet at the claw
            c.add("line", [(x + dx, 78), (x + dx * 0.45, 158)], "gold", 4, 1.5, width=5)
        for k in range(4):
            y, w0, w1 = 92 + k * 17, 12 - k * 1.8, 12 - (k + 1) * 1.8
            c.add("line", [(x - w0, y), (x + w1, y + 17)], "gunmetal", 2.5, 1, "flat", width=2)
        c.add("rect", (x - 17, 52, x + 17, 76), "obsidian", 1, 1, "flat", solid=False)  # winch drum
        c.add("rect", (x - 14, 55, x + 14, 73), "steel", 3, 7, "dome", solid=False)
        for k in range(-3, 4):
            c.groove([(x + k * 4, 56), (x + k * 4, 72)], .7)
        c.add("ellipse", box(x, 160, 9), "gunmetal", 4, 4, "dome")
        for dx in (-1, 1):  # claw
            c.add("line", [(x + dx * 6, 160), (x + dx * 19, 172)], "gold", 4, 1.5, width=6)
            c.add("line", [(x + dx * 19, 172), (x + dx * 13, 190)], "gold", 4, 1.5, width=5)
        c.post += [("rect", (x - 24, 124, x + 24, 199), arm[i]), ("rect", (x - 18, 51, x + 18, 77), arm[i])]
        tank(c, x, 101, 9, 12, "ember", tk[i])
    for i, g in enumerate(([(66, 48), (100, 38), (100, 45), (72, 54)], [(108, 116), (176, 119), (176, 126), (110, 123)])):
        slab(c, "poly", g, pl[i * 2])
        slab(c, "poly", c._mirror("poly", g), pl[i * 2 + 1])
    for i, x in enumerate((135, 224, c.mx(224), c.mx(135))):
        turret(c, x, 108 if i in (0, 3) else 120, 8, "steel", tu[i], length=18)
    c.add("rect", (254, 24, 305, 50), "gunmetal", 4, 4)
    c.add("rect", (260, 31, 299, 42), "glass", 3, 4, "dome", solid=False)
    for x in (270, 280, 290):
        c.paint("line", [(x, 31), (x, 42)], "gunmetal")
    c.post.append(("rect", (253, 23, 306, 50), br))
    return c.finish()


def dredger():
    sc, c = Scene("ocean"), dredger_hull()
    X, Y = 480, 122
    ox, oy = X - 280, Y - 100
    sc.put(c, (X, Y))
    claw = [(ox + x, oy + 190) for x in CRANES]
    # wrecks in front of its tanks
    w = sc.wreck("warden", off(claw[0], 0, 42), 14)
    for p, r in (((-38, -20), 13), ((34, 34), 16), ((44, -6), 9), ((-12, 46), 8)):
        w.hole(off(w.pos, *p), r, sc.rng)
    k = sc.wreck("kite", off(claw[1], 4, 44), -9)
    for p, r in (((-46, 8), 19), ((22, -18), 8)):
        k.hole(off(k.pos, *p), r, sc.rng)
    t = sc.wreck("hammer", off(claw[3], 2, 46), 8)
    for p, r in (((44, -14), 17), ((-30, 30), 9), ((4, -40), 8)):
        t.hole(off(t.pos, *p), r, sc.rng)
    for s in (w, k, t):
        s.tint((40, 92, 84), 0.2)  # it has been down there
    # the third crane hauls one up out of the sea
    at = off(claw[2], 0, 96)
    for r, al in ((74, 60), (62, 110), (50, 90)):
        sc.ud.ellipse((at[0] - r, at[1] - r * .8, at[0] + r, at[1] + r * .8), outline=(214, 240, 248, al + 60), width=4)
    for i in range(170):
        q, r = sc.rng.uniform(0, math.tau), sc.rng.gauss(58, 10)
        p = off(at, math.cos(q) * r, math.sin(q) * r * .8)
        sc.dot(p, sc.rng.uniform(1, 4), (226, 244, 250, 255), sc.rng.randint(90, 220), sc.ud)
    st = Thing(Ship("strider", at, 1.0, 25).img, at, 0, 0.72, 0)
    st.tint((22, 66, 92), 0.55)
    st.hole(off(at, 22, -22), 12, sc.rng, False)
    st.hole(off(at, -30, 18), 9, sc.rng, False)
    sc.things.append(st)
    for i in range(26):
        q, r = sc.rng.uniform(0, math.tau), sc.rng.uniform(26, 48)
        sc.dot(off(at, math.cos(q) * r, math.sin(q) * r * .8), sc.rng.uniform(1, 3), (226, 244, 250, 255), 200, sc.md)
    sc.md.line([off(claw[2], 0, -4), off(at, 0, -20)], fill=(20, 22, 30, 255), width=4)
    sc.md.line([off(claw[2], 0, -4), off(at, 0, -20)], fill=(190, 200, 214, 255), width=2)
    # wrecks shoot again, and one still has its reactor
    sc.spots([w.pos], 16)
    for p, v in ((off(k.pos, 30, 40), (.35, 1)), (off(t.pos, -24, 34), (-.5, 1)), (off(w.pos, 30, 30), (.6, 1))):
        for i in range(3):
            sc.ball(off(p, v[0] * i * 44, v[1] * i * 44))
    sc.me((300, 474))
    sc.gun((299, 436), -0.02, 4)
    sc.note(24, 372, "A WRECK YOU SANK:", (w.pos[0] - 34, w.pos[1] + 36), YELLOW)
    sc.note(24, 394, "ITS GUNS FIRE AGAIN", None, YELLOW)
    sc.note(462, 446, "THE NEXT ONE COMES UP", (at[0], at[1] + 52), CYAN)
    sc.note(700, 338, "CUT THE ARM: IT DROPS", (claw[3][0] + 8, claw[3][1] - 24))
    return sc, [(c, (0, 0), 0)]


# --- 2 Bombard -----------------------------------------------------------------------------------
BARRELS = ((142, 17, 214), (279.5, 23, 246), (417, 17, 214))  # x, half width, muzzle y


def bombard_hull():
    c = Body(560, 250)
    c.part("carriage", lift=.3)
    pod = [c.part("pod_l", parent="carriage", lift=.35), c.part("pod_r", parent="carriage", lift=.35)]
    eng = [c.part("engine_%d" % i, parent="carriage", thrust=.25) for i in range(4)]
    ba = [c.part("barrel_%d" % i, parent="carriage") for i in range(3)]
    br = [c.part("breech_%d" % i, parent="barrel_%d" % i, explosive=24) for i in range(3)]
    mz = [c.part("muzzle_%d" % i, parent="barrel_%d" % i, armor=6) for i in range(3)]
    cab = c.part("cabin", parent="carriage", critical=.5)
    tu = [c.part("turret_%d" % i, parent="carriage") for i in range(6)]
    fr = [c.part("front_%d" % i, parent="carriage", armor=6) for i in range(4)]
    for i, x in enumerate((92, 196, c.mx(196), c.mx(92))):
        c.add("rect", (x - 16, 8, x + 16, 40), "gunmetal", 4, 5)
        for dx in (-8, 0, 8):
            c.add("rect", (x + dx - 3, 5, x + dx + 3, 12), "obsidian", 1, 1)
            c.glow("rect", (x + dx - 2, 6, x + dx + 2, 9), "ember")
        c.post.append(("rect", (x - 17, 0, x + 17, 25), eng[i]))
    c.add("poly", c.sym([(250, 20), (78, 26), (44, 44), (30, 70), (44, 104), (90, 122), (250, 128)]), "ivory", 5, 8)
    c.add("poly", c.sym([(250, 34), (88, 38), (66, 52), (66, 92), (96, 108), (250, 114)]), "ivory", 2, 3, solid=False)
    for x in range(76, 280, 17):
        c.groove([(x, 30), (x, 122)], .9, mirror=True)
    c.groove([(60, 72), (500, 72)], 1.1)
    for x0 in (100, 214):  # hazard stripes on the deck
        for k in range(4):
            c.paint("poly", [(x0 + k * 9, 100), (x0 + 5 + k * 9, 100), (x0 - 2 + k * 9, 109), (x0 - 7 + k * 9, 109)], "crimson", mirror=True)
    for i in (0, 1):  # lift pods
        x = 40 if i == 0 else c.mx(40)
        c.add("ellipse", box(x, 74, 37, 46), "gunmetal", 5, 9, "dome")
        c.add("ellipse", box(x, 74, 25, 33), "obsidian", -3, 2, solid=False)
        c.add("ellipse", box(x, 74, 18, 25), "steel", 2, 3, "dome", solid=False)
        for k in range(-2, 3):
            c.glow("line", [(x - 12, 74 + k * 9), (x + 12, 74 + k * 9)], "plasma", 2)
        c.post.append(("ellipse", box(x, 74, 38, 47), pod[i]))
    for i, (x, r, end) in enumerate(BARRELS):
        for dx in (-r - 7, r + 7):  # recoil cylinders
            c.add("line", [(x + dx, 92), (x + dx, 150)], "steel", 3.5, 2, "dome", width=7)
            c.add("line", [(x + dx, 148), (x + dx * .82, 164)], "gunmetal", 3, 1, "flat", width=4)
        c.add("rect", (x - r, 90, x + r, end - 26), "gunmetal", 9, r, "dome")
        for y in (122, 146, 170) if i != 1 else (122, 150, 178, 204):  # bands
            c.add("rect", (x - r - 2, y, x + r + 2, y + 5), "steel", 2.5, 2)
        c.add("poly", [(x - r - 7, end - 28), (x + r + 7, end - 28), (x + r + 4, end), (x - r - 4, end)], "steel", 9, 8, "dome")
        c.post += [("rect", (x - r - 11, 122, x + r + 11, end), ba[i]),
                   ("rect", (x - r - 8, end - 28, x + r + 8, end + 2), mz[i])]
        c.add("rect", (x - r - 9, 46, x + r + 9, 98), "gunmetal", 5, 5, solid=False)
        tank(c, x, 72, r - 1, 17, "ember", br[i], "rect")
        c.guns.append((x, end - 2))
    for i, g in enumerate(((60, 104, 100, 116), (188, 114, 232, 126))):
        slab(c, "rect", g, fr[i])
        slab(c, "rect", c._mirror("rect", g), fr[3 - i])
    for i, x in enumerate((84, 196, 222)):
        turret(c, x, 88 if i else 94, 7, "gold", tu[i], length=17)
        turret(c, c.mx(x), 88 if i else 94, 7, "gold", tu[5 - i], length=17)
    c.add("poly", c.sym([(254, 10), (246, 20), (246, 42), (260, 46)]), "gunmetal", 5, 4)
    c.add("rect", (256, 20, 303, 34), "glass", 3, 4, "dome", solid=False)
    for x in (268, 280, 291):
        c.paint("line", [(x, 20), (x, 34)], "gunmetal")
    c.post.append(("poly", c.sym([(254, 9), (245, 20), (245, 43), (260, 45)]), cab))
    return c.finish()


def shell_body():
    c = Body(30, 44)
    c.part("shell", explosive=20)
    c.add("poly", c.sym([(5, 2), (3, 8), (3, 26), (8, 37), (14, 42)]), "steel", 7, 9, "dome")
    c.paint("rect", (3, 6, 26, 9), "crimson")
    c.glow("rect", (4, 14, 25, 21), "ember")
    for x in (9, 14, 20):
        c.paint("line", [(x, 14), (x, 21)], "obsidian")
    return c.finish()


def bombard():
    sc, c, sh = Scene("earth"), bombard_hull(), shell_body()
    X, Y = 480, 146
    ox, oy = X - 280, Y - 125
    hull = sc.put(c, (X, Y))
    # left: the shell burst at the player's hole and takes the barrel apart
    bx, by = ox + BARRELS[0][0], oy + 150
    end = sc.put(c.img.crop((108, 160, 176, 220)), (bx - 14, oy + 208), -17)
    end.hole((bx - 2, oy + 178), 11, sc.rng)
    hull.cut(lambda x, y: not (y > by + 6 and abs(x - bx) < 40))
    for dx, dy, r in ((-10, 6, 11), (9, 2, 13), (0, 10, 9)):
        hull.hole((bx + dx, by + dy), r, sc.rng)
    sc.boom((bx, by + 8), 22)
    sc.bits((bx, by + 8), 46, 16)
    # middle: fired, the shell on its way to the ring
    mx, my = ox + BARRELS[1][0], oy + BARRELS[1][2]
    for i in range(14):
        sc.smoke(off((mx, my + 14), sc.rng.uniform(-36, 36), sc.rng.uniform(-6, 20)), sc.rng.uniform(5, 13), 85)
    sc.boom((mx, my + 9), 15, False)
    goal = (596, 474)
    at = (mx + (goal[0] - mx) * .55, my + (goal[1] - my) * .55)
    sc.put(sh, at, math.degrees(math.atan2(goal[0] - mx, goal[1] - my)))
    sc.dash([(mx + (goal[0] - mx) * k / 60, my + (goal[1] - my) * k / 60) for k in range(8, 28)], a(ORANGE, 150))
    for r in (46, 40, 14):
        sc.fd.ellipse((goal[0] - r, goal[1] - r, goal[0] + r, goal[1] + r), outline=a(RED if r != 40 else ORANGE, 230), width=3)
    for q in range(4):
        p = pol(*goal, 46, q * 90)
        sc.fd.line([p, pol(*goal, 60, q * 90)], fill=a(ORANGE, 230), width=3)
    # right: loading, the light runs down the barrel
    rx = ox + BARRELS[2][0]
    sc.spots([(rx, oy + 72)], 20)
    for k in range(5):
        sc.dot((rx, oy + 104 + k * 13), 12 - k * 1.8, ORANGE, 90 - k * 16)
    sc.arrow((rx + 44, oy + 100), (rx + 44, oy + 176), YELLOW)
    sc.me((406, 470))
    sc.gun((402, 432), -0.24, 6)
    sc.note(24, 340, "HOLE IN THE BARREL:", (bx - 20, by + 14), YELLOW)
    sc.note(24, 362, "THE SHELL BURSTS INSIDE", None, YELLOW)
    sc.note(640, 382, "SHELL: SHOOT IT DOWN", (at[0] + 14, at[1] + 6), ORANGE)
    sc.note(700, 288, "LOADING THE NEXT", (rx + 20, oy + 190))
    return sc, [(c, (0, 0), 0)]


# --- 3 Thunderhead -------------------------------------------------------------------------------
MASTS = ((56, 60), (168, 37), (279.5, 29), (391, 37), (503, 60))  # its five coils


def storm(x, front):
    """The outline of its hull at x: rear edge, or front."""
    k = math.sqrt(max(0.0, 1 - ((x - 279.5) / 282) ** 2))
    return 150 + 44 * k + 6 * abs(math.sin(math.pi * x / 56)) if front else 122 - 24 * k - 9 * abs(math.sin(math.pi * x / 70))


def storm_band(x0, x1, d0, d1):
    xs = [x0 + (x1 - x0) * k / 16 for k in range(17)]
    return [(x, storm(x, True) - d0) for x in xs] + [(x, storm(x, True) - d1) for x in reversed(xs)]


def thunderhead_hull():
    c = Body(560, 220)
    c.part("hull", lift=.3)
    wg = [c.part("wing_l", parent="hull", lift=.35), c.part("wing_r", parent="hull", lift=.35)]
    eng = [c.part("engine_%d" % i, parent=("wing_l", "hull", "hull", "wing_r")[i], thrust=.25) for i in range(4)]
    ma = [c.part("mast_%d" % i, parent=("wing_l", "wing_l", "hull", "wing_r", "wing_r")[i]) for i in range(5)]
    tk = [c.part("capacitor_%d" % i, parent=("wing_l", "hull", "hull", "wing_r")[i], explosive=18) for i in range(4)]
    eye = c.part("bridge", parent="hull", critical=.5)
    tu = [c.part("turret_%d" % i, parent=("wing_l", "hull", "hull", "wing_r")[i]) for i in range(4)]
    fr = [c.part("front_%d" % i, parent=("wing_l", "wing_l", "hull", "wing_r", "wing_r")[i], armor=7) for i in range(5)]
    for i, (x, y) in enumerate(MASTS):  # necks first: the hull covers their roots
        root = x + (279.5 - x) * .06, storm(x, False) + 12
        c.add("line", [root, (x, y)], "gunmetal", 4, 2, width=10)
        for k in range(1, 6):
            u = k / 6
            px, py = root[0] + (x - root[0]) * u, root[1] + (y - root[1]) * u
            c.add("line", [(px - 9, py), (px + 9, py)], "steel", 2, 1, "flat", width=3)
    for i, x in enumerate((112, 224, c.mx(224), c.mx(112))):
        y = storm(x, False)
        c.add("rect", (x - 15, y - 10, x + 15, y + 12), "gunmetal", 4, 4)
        c.glow("rect", (x - 10, y - 9, x + 10, y - 6), "ember")
        c.post.append(("rect", (x - 16, y - 12, x + 16, y + 6), eng[i]))
    xs = range(2, 558, 4)
    c.add("poly", [(x, storm(x, False)) for x in xs] + [(x, storm(x, True)) for x in reversed(xs)], "obsidian", 6, 12, "dome")
    c.add("poly", [(x, storm(x, False) + 5) for x in range(22, 540, 4)] + [(x, storm(x, False) + 30) for x in range(538, 20, -4)], "violet", 3, 5, solid=False)
    for x in range(35, 280, 35):  # ribs between the billows
        c.groove([(x, storm(x, False)), (x, storm(x, True) - 14)], 1.4, 2, mirror=True)
        c.add("rect", (x + 9, storm(x, False) + 13, x + 26, storm(x, False) + 22), "obsidian", -1.5, 1, "flat", solid=False, mirror=True)
        c.glow("line", [(x + 12, storm(x, False) + 17), (x + 23, storm(x, False) + 17)], "plasma", 2, True)
    for (x, y), t in zip(MASTS, (112, 112, 214, c.mx(112), c.mx(112))):  # conduits from the masts to the capacitors
        x = x + (279.5 - x) * .06
        c.glow("line", [(x, storm(x, False) + 6), (x, storm(x, False) + 38), (t, storm(t, True) - 42)], "plasma", 2)
    c.glow("line", [(279.5, storm(279, False) + 38), (c.mx(214), storm(214, True) - 42)], "plasma", 2)
    c.post += [("poly", [(0, 80), (196, 80), (196, 219), (0, 219)], wg[0]), ("poly", [(364, 80), (559, 80), (559, 219), (364, 219)], wg[1])]
    for i, (x0, x1) in enumerate(((40, 128), (136, 226), (234, 325), (333, 423), (431, 519))):
        slab(c, "poly", storm_band(x0, x1, 14, -1), fr[i])
    for i, x in enumerate((112, 214, c.mx(214), c.mx(112))):
        tank(c, x, storm(x, True) - 33, 25, 9, "ember", tk[i])
    for i, x in enumerate((64, 163, c.mx(163), c.mx(64))):
        turret(c, x, storm(x, True) - 26, 8, "steel", tu[i], length=20)
    c.add("ellipse", box(279.5, 146, 25, 17), "obsidian", 1, 2, solid=False)
    c.add("ellipse", box(279.5, 146, 20, 12), "glass", 5, 7, "dome", solid=False)
    c.post.append(("ellipse", box(279.5, 146, 25, 17), eye))
    for i, (x, y) in enumerate(MASTS):  # coils
        for q in range(8):  # horns round a stack of rings
            c.add("poly", [pol(x, y, 17, q * 45 + 6), pol(x, y, 26, q * 45 + 22.5), pol(x, y, 17, q * 45 + 39)], "gold", 3, 2)
        c.add("ellipse", box(x, y, 21), "steel", 5, 4, "dome")
        c.add("ellipse", box(x, y, 16), "obsidian", -3, 2, solid=False)
        c.add("ellipse", box(x, y, 13), "violet", 4, 3, "dome", solid=False)
        c.glow("ellipse", box(x, y, 8), "plasma")
        c.post += [("ellipse", box(x, y, 27), ma[i]), ("rect", (x - 10, y, x + 10, storm(x, False) + 1), ma[i])]
    return c.finish()


def thunderhead():
    sc, c = Scene("clouds"), thunderhead_hull()
    X, Y = 480, 146
    ox, oy = X - 280, Y - 110
    hull = sc.put(c, (X, Y))
    # the circle was led to the hull: the bolt goes through the plate into a capacitor
    mark = (ox + 214, oy + 184)
    hit = (ox + 210, oy + 172)
    for p, r in ((hit, 15), (off(hit, 9, 12), 11), (off(hit, -10, 14), 9)):
        hull.hole(p, r, sc.rng)
    orb = ox + MASTS[1][0], oy + MASTS[1][1]
    sc.boom(hit, 19)
    sc.bits(hit, 32, 10, (120, 130, 150, 255))
    for i in range(2):
        sc.bolt(orb, hit, PLASMA, 3, 10)
    sc.dot(orb, 26, PLASMA, 120)
    sc.dash([pol(*mark, 60, k * 4) for k in range(91)], a(YELLOW, 255), 12, 7, 3)
    for q in range(4):
        p, n = pol(*mark, 60, q * 90 + 45), pol(*mark, 73, q * 90 + 45)
        sc.fd.line([p, n], fill=a(YELLOW, 255), width=4)
    # a mast cut off draws the next one while it falls
    cut = ox + MASTS[4][0], oy + MASTS[4][1]
    hull.cut(lambda x, y: not (abs(x - cut[0]) < 30 and y < oy + 101))
    hull.hole((cut[0] - 3, oy + 104), 5, sc.rng)
    at = (846, 300)
    rod = sc.put(c.img.crop((474, 32, 532, 112)), at, -52, 0.9, 0.7)
    rod.tint((150, 170, 200), 0.12)
    orb2 = ox + MASTS[3][0], oy + MASTS[3][1]
    sc.bolt(orb2, off(at, 16, -12), PLASMA, 2, 9)
    sc.dot(orb2, 24, PLASMA, 90)
    sc.dot(off(at, 16, -12), 22, PLASMA, 100)
    # the player slips out
    for i in range(3):
        g = sc.put(Ship("player", (0, 0), 1.0, player=True).img, (452 + i * 38, 330 + i * 16), 0, 1.0, 0)
        g.img.putalpha(g.img.getchannel("A").point(lambda v, k=i: v * (70 + 45 * k) // 255))
        g.px = g.img.load()
    sc.me((592, 388))
    for i in range(3):
        sc.ball((ox + 163 + i * 14, oy + 226 + i * 42))
        sc.ball((ox + 497 - i * 22, oy + 222 + i * 40))
    sc.note(24, 368, "LEAD THE CIRCLE TO ITS HULL,", (mark[0] - 46, mark[1] + 40), YELLOW)
    sc.note(24, 390, "AND SLIP OUT BEFORE IT STRIKES", None, YELLOW)
    sc.note(676, 410, "A CUT MAST IS A", (at[0] - 8, at[1] + 26), CYAN)
    sc.note(676, 432, "LIGHTNING ROD", None, CYAN)
    return sc, [(c, (0, 0), 0)]


# --- 4 Ascender ----------------------------------------------------------------------------------
STACK = tuple((40 + 79.83 * i, (94, 74, 54, 4, 54, 74, 94)[i]) for i in range(7))  # x and nose of its seven boosters


def booster(c, x, top, core, parts):
    """One rocket, nose up: its tank behind a plate, the bare engine under that."""
    r, end = (25, 236) if core else (20, 226)
    c.add("poly", [(x - 12, 192), (x + 12, 192), (x + r, end), (x - r, end)], "gunmetal", 5, 6)
    for y in (204, 212, 220):
        c.groove([(x - r, y), (x + r, y)], .9)
    c.add("rect", (x - r + 3, end - 5, x + r - 3, end), "obsidian", -2, 1, "flat", solid=False)
    c.glow("rect", (x - r + 5, end - 3, x + r - 5, end), "ember")
    nose = [(x, top), (x - r * .45, top + 9), (x - r * .85, top + 26), (x - r, top + 44)]
    c.add("poly", nose + [(x - r, 194), (x + r, 194)] + [(2 * x - q, y) for q, y in reversed(nose)], "steel", 8, r, "dome")
    c.paint("poly", nose[:3] + [(2 * x - q, y) for q, y in reversed(nose[:3])], "crimson")
    c.paint("rect", (x - r, 108, x + r, 113), "crimson")
    for y in (top + 44, 104, 118):
        c.groove([(x - r, y), (x + r, y)], .9)
    c.assign("rect", (x - r - 1, top - 1, x + r + 1, 194), parts["body"])
    c.assign("rect", (x - r - 1, 195, x + r + 1, end + 1), parts["engine"])
    tank(c, x, 150, r - 7, 26, "acid", parts["tank"], "rect")
    slab(c, "rect", (x - r, 181, x + r, 194), parts["plate"])


def ascender_hull():
    c = Body(560, 240)
    c.part("core", lift=1 / 7)
    par = ("booster_1", "booster_2", "core", None, "core", "booster_4", "booster_5")
    kit = []
    for i in range(7):
        me_ = "core" if i == 3 else "booster_%d" % i
        body = 1 if i == 3 else c.part(me_, parent=par[i])
        kit.append(dict(body=body, engine=c.part("engine_%d" % i, parent=me_, thrust=1 / 7, lift=1 / 7),
                        tank=c.part("tank_%d" % i, parent=me_, explosive=18), plate=c.part("skirt_%d" % i, parent=me_, armor=6)))
    cab = c.part("cabin", parent="core", critical=.5)
    tu = [c.part("turret_%d" % i, parent="booster_%d" % (i if i < 3 else i + 1)) for i in range(6)]
    for i in range(6):  # struts
        x0, x1 = STACK[i][0] + 16, STACK[i + 1][0] - 16
        for y in (124, 172):
            c.add("line", [(x0, y), (x1, y)], "gunmetal", 3, 1.5, width=6)
        c.add("line", [(x0, 124), (x1, 172)], "gunmetal", 2.5, 1, "flat", width=3)
        c.add("line", [(x1, 124), (x0, 172)], "gunmetal", 2.5, 1, "flat", width=3)
        c.add("ellipse", box((x0 + x1) / 2, 148, 12), "gunmetal", 3, 3)
    for i, (x, top) in enumerate(STACK):
        booster(c, x, top, i == 3, kit[i])
    for x in (12, c.mx(12)):  # fins
        s = 1 if x < 280 else -1
        c.add("poly", [(x + s * 9, 150), (x - s * 8, 192), (x - s * 8, 206), (x + s * 9, 194)], "crimson", 4, 3)
    for i in range(6):
        turret(c, (STACK[i][0] + STACK[i + 1][0]) / 2, 148, 8, "gold", tu[i], length=20)
    c.add("ellipse", box(279.5, 74, 14, 19), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(279.5, 74, 11, 16), "glass", 5, 6, "dome", solid=False)
    c.post.append(("ellipse", box(279.5, 74, 14, 19), cab))
    return c.finish()


def lone_booster():
    c = Body(48, 240)
    booster(c, 23.5, 54, False, dict(body=c.part("booster"), engine=c.part("engine", parent="booster"),
            tank=c.part("tank", parent="booster", explosive=18), plate=c.part("skirt", parent="booster", armor=6)))
    return c.finish().img.crop((0, 52, 48, 228))


def plume(sc, p, L, ang=0.0, w=17):
    """Engine fire from p, L px long; ang 0 = down the screen."""
    ux, uy = math.sin(ang), math.cos(ang)
    for k, col, al in ((1.0, "b8380c", 150), (.72, "f07a1c", 170), (.45, "ffc860", 210), (.2, "ffffff", 255)):
        n, side = 12, []
        for i in range(n + 1):
            u = i / n
            r = w * k * (1 - u ** 1.6) * (1.12 if i % 2 else .92) + .5
            side.append((off(p, ux * L * u * (.55 + .45 * k), uy * L * u * (.55 + .45 * k)), r))
        sc.fd.polygon([off(q, -uy * r, ux * r) for q, r in side] + [off(q, uy * r, -ux * r) for q, r in reversed(side)], fill=a(hexc(col), al))


def ascender():
    sc, c, one = Scene("edge"), ascender_hull(), lone_booster()
    X, Y = 470, 172
    ox, oy = X - 280, Y - 120
    hull = sc.put(c, (X, Y))
    hull.cut(lambda x, y: not (x > ox + 493 + 3 * math.sin(y * 1.7)))  # the last booster is cut loose ...
    gx = ox + STACK[2][0]
    hull.cut(lambda x, y: not (y > oy + 193 and abs(x - gx) < 32))  # ... and one engine shot out
    for p, r in (((-9, 0), 9), ((8, 2), 8), ((0, -6), 7)):
        hull.hole(off((gx, oy + 193), *p), r, sc.rng)
    for i in range(16):
        sc.smoke(off((gx, oy + 200), sc.rng.uniform(-10, 10), i * 5), 4 + i * .6, 90 - i * 5)
    for i, L in ((0, 150), (1, 160), (3, 178), (4, 46), (5, 156)):
        plume(sc, (ox + STACK[i][0], oy + (235 if i == 3 else 225)), L, 0, 24 if i == 3 else 19)
    # the loose one flies off on its own thrust
    ang = math.radians(-38)
    at = (838, 150)
    sc.put(one, at, math.degrees(ang))
    ux, uy = math.sin(ang), math.cos(ang)
    plume(sc, off(at, ux * 86, uy * 86), 120, ang, 19)
    trail = [(ox + STACK[6][0] + 2 + math.sin(k / 9) * (6 + k * .22), oy + 172 + k * 1.1) for k in range(86)]
    sc.dash(trail, a(ORANGE, 190), 8, 7, 3)
    # a burnt-out stage comes down
    drop = sc.put(one, (800, 424), 112, 0.92)
    drop.tint((255, 120, 40), .5)
    for i in range(22):
        k = sc.rng.random()
        p = off((800, 424), sc.rng.uniform(-66, 66), -14 - k * 60)
        sc.fd.line([p, off(p, sc.rng.uniform(-3, 3), -sc.rng.uniform(10, 26))], fill=a(ORANGE if i % 2 else YELLOW, 220 - k * 130), width=2)
    sc.me((gx, 398))
    sc.gun((gx, 356), 0, 3, 32)
    # how high it is
    sc.td.rectangle((60, 60, 72, 330), fill=INK, outline=MIST, width=2)
    sc.td.rectangle((63, 208, 69, 327), fill=ORANGE)
    for k in range(6):
        sc.td.line((74, 62 + k * 53, 82, 62 + k * 53), fill=MIST, width=2)
    sc.arrow((100, 210), (100, 140), ORANGE, 4)
    for k, t in enumerate(("IT CLIMBS.", "AT THE TOP", "IT IS GONE")):
        sc.note(24, 350 + k * 22, t, None, ORANGE)
    sc.note(116, 470, "NO ENGINE, NO FIRE: STAND HERE", (gx - 14, 434), CYAN)
    sc.note(560, 24, "CUT LOOSE, IT FLIES OFF", (846, 112), YELLOW)
    sc.note(672, 494, "BURNT-OUT STAGE", (806, 452), ORANGE)
    return sc, [(c, (0, 0), 0)]


# --- 5 Orrery ------------------------------------------------------------------------------------
SUN = (480, 190)
ORBITS = ((126, 86), (204, 122), (280, 152))


def sun_body():
    c = Body(156, 156)
    m = 77.5
    c.part("sun", critical=.45)
    gun = [c.part("gun_%d" % i, parent="rim") for i in range(8)]
    rim = c.part("rim", parent="sun")
    pl = [c.part("arc_%d" % i, parent="rim", armor=6) for i in range(4)]
    for k in range(16):
        c.add("poly", [pol(m, m, 58, k * 22.5 - 7), pol(m, m, 74 if k % 2 else 67, k * 22.5), pol(m, m, 58, k * 22.5 + 7)], "gold", 4, 3)
    c.add("ellipse", box(m, m, 63), "gold", 6, 8, "dome")
    c.add("ellipse", box(m, m, 50), "obsidian", -3, 2, solid=False)
    c.add("ellipse", box(m, m, 45), "crimson", 7, 18, "dome", solid=False)
    c.glow("ellipse", box(m, m, 36), "ember")
    for k in range(6):  # storms on it
        t = k * 60 + 14
        c.add("poly", arc_poly(20 + k % 2 * 6, 24 + k % 2 * 6, t, t + 38, m, m, 8), "crimson", .5, 2, solid=False)
    c.add("ellipse", box(m, m, 7), "crimson", .5, 2, solid=False)
    c.assign("poly", arc_poly(50, 77, 0, 360, m, m, 60), rim)
    for k in range(4):
        slab(c, "poly", arc_poly(53, 61, k * 90 + 28, k * 90 + 62, m, m, 10), pl[k])
    for k in range(8):
        x, y = pol(m, m, 56, k * 45)
        c.add("ellipse", box(x, y, 6), "gunmetal", 4, 3, "dome", solid=False)
        c.add("line", [(x, y), pol(m, m, 71, k * 45)], "gunmetal", 5, 1, "flat", width=3)
        c.post += [("ellipse", box(x, y, 7), gun[k]), ("line", [(x, y), pol(m, m, 72, k * 45)], gun[k])]
        c.guns.append(pol(m, m, 70, k * 45))
    return c.finish()


def moon(kind):
    """A moon, its clasp at the bottom (the side it turns to the sun)."""
    n, r = {"gun": (44, 15), "plate": (76, 30), "fuel": (62, 23)}[kind]
    c, m = Body(n, n), (n - 1) / 2
    c.part("moon")
    c.add("rect", (m - 6, m + r - 5, m + 6, m + r + 6), "gold", 5, 3)
    c.add("ellipse", box(m, m, r), {"gun": "steel", "plate": "obsidian", "fuel": "crimson"}[kind], 9, r, "dome")
    for x, y, q in ((-.4, .3, .22), (.35, -.45, .16), (.45, .35, .12), (-.2, -.6, .1)):
        c.add("ellipse", box(m + x * r, m + y * r, q * r), None, -1.6, 2, solid=False)
    cl = c.part("clasp", parent="moon")
    c.post.append(("rect", (m - 7, m + r - 3, m + 7, m + r + 7), cl))
    c.glow("rect", (m - 3, m + r + 2, m + 3, m + r + 4), "plasma")
    if kind == "gun":
        g = c.part("turret", parent="moon")
        c.add("ellipse", box(m, m, 8), "gunmetal", 4, 4, "dome", solid=False)
        c.glow("ellipse", box(m, m, 3), "red")
        for dx in (-4, 4):
            c.add("line", [(m + dx, m), (m + dx, m - r - 4)], "gunmetal", 5, 1, "flat", width=3)
            c.guns.append((m + dx, m - r - 3))
        c.post += [("ellipse", box(m, m, 9), g), ("rect", (m - 6, 0, m + 6, m), g)]
    elif kind == "plate":
        for a0, a1 in ((-168, -118), (-108, -72), (-62, -12), (0, 34), (146, 180)):
            slab(c, "poly", arc_poly(r * .72, r + 2, a0, a1, m, m, 10), c.part("scale%d" % a0, parent="moon", armor=7))
    else:
        tank(c, m, m - 1, 13, 12, "ember", c.part("fuel", parent="moon", explosive=20))
    return c.finish()


def orbit(k, deg):
    t = math.radians(deg)
    return SUN[0] + ORBITS[k][0] * math.cos(t), SUN[1] + ORBITS[k][1] * math.sin(t)


def to_sun(p):
    """Turn that points a moon's clasp at the sun."""
    return math.degrees(math.atan2(SUN[0] - p[0], SUN[1] - p[1]))


def orrery():
    sc, sun = Scene("space"), sun_body()
    kinds = {k: moon(k) for k in ("gun", "plate", "fuel")}
    all_ = [("gun", 0, 118), ("gun", 0, 232), ("gun", 0, 352), ("plate", 1, 62), ("plate", 1, 242), ("fuel", 2, 22), ("fuel", 2, 142), ("fuel", 2, 268)]
    parts = [(sun, SUN, 0)]
    for kind, k, deg in all_:
        p = orbit(k, deg)
        parts.append((kinds[kind], p, to_sun(p)))
    for k in range(3):
        sc.dash([orbit(k, q) for q in range(0, 361, 2)], a(PLASMA, 105), 5, 6, 2)
    loose = 4
    for i, (kind, k, deg) in enumerate(all_):
        p = orbit(k, deg)
        if i == loose:
            continue
        d = math.dist(p, SUN)
        q = lambda u, p=p: (SUN[0] + (p[0] - SUN[0]) * u, SUN[1] + (p[1] - SUN[1]) * u)
        far = 1 - {"gun": 20, "plate": 36, "fuel": 28}[kind] / d
        sc.fd.line([q(66 / d), q(far)], fill=a(PLASMA, 60), width=7)
        sc.fd.line([q(66 / d), q(far)], fill=a(PLASMA, 200), width=2)
    sc.put(sun, SUN)
    sc.halo(SUN, 118, hexc("d8601c"), 13)
    for i, (kind, k, deg) in enumerate(all_):
        if i != loose:
            p = orbit(k, deg)
            sc.put(kinds[kind], p, to_sun(p))
            if kind == "fuel":
                sc.spots([p], 13)
    # cut loose at the left end of its orbit, straight on into a fuel moon
    out = orbit(1, 180)
    sc.dash([orbit(1, q) for q in range(242, 187, -2)], a(YELLOW, 235), 8, 6, 3)
    at = (out[0] + 2, out[1] + 46)
    sc.put(kinds["plate"], at, to_sun(out) - 40)
    f = orbit(2, 142)
    sc.boom(((at[0] + f[0]) / 2 - 4, (at[1] + f[1]) / 2 + 10), 17, False)
    sc.bits(f, 40, 14, (120, 50, 54, 255))
    for i in range(5):
        sc.dot(off(orbit(1, 206), sc.rng.uniform(-9, 9), sc.rng.uniform(-9, 9)), 2, PLASMA)
    # the flare, with a gap behind the plated moon
    shade = math.degrees(math.atan2(orbit(1, 62)[1] - SUN[1], orbit(1, 62)[0] - SUN[0]))
    for q in range(0, 360, 9):
        p = SUN[0] + math.cos(math.radians(q)) * 238, SUN[1] + math.sin(math.radians(q)) * 238
        if abs(q - shade) > 21 and p[1] > -10 and math.dist(p, f) > 66 and math.dist(p, orbit(2, 22)) > 40:
            sc.ball(p)
    for s in (-21, 21):
        t = math.radians(shade + s)
        sc.dash([(SUN[0] + math.cos(t) * r, SUN[1] + math.sin(t) * r) for r in range(164, 340, 4)], a(CYAN, 120), 6, 7, 2)
    t = math.radians(shade)
    me_ = SUN[0] + math.cos(t) * 276, SUN[1] + math.sin(t) * 276
    sc.me(me_)
    sc.note(24, 380, "CUT LOOSE: IT FLIES STRAIGHT ON,", (at[0] - 22, at[1] + 18), YELLOW)
    sc.note(24, 402, "HERE INTO A FUEL MOON", None, YELLOW)
    sc.note(668, 446, "THE FLARE CAN'T REACH", (me_[0] + 36, me_[1] + 4), CYAN)
    sc.note(668, 468, "YOU BEHIND ITS MOON", None, CYAN)
    return sc, parts


# --- 6 Medusa ------------------------------------------------------------------------------------
ROOTS = tuple(46 + 71.75 * k for k in range(5))  # x of its five glands


def bell_body():
    c = Body(380, 160)
    m = 189.5
    c.part("bell", lift=1, thrust=1)
    gl = [c.part("gland_%d" % i, parent="bell", explosive=16) for i in range(5)]
    kn = c.part("nerves", parent="bell", critical=.5)
    ey = [c.part("eye_%d" % i, parent="bell") for i in range(4)]
    pl = [c.part("crest_%d" % i, parent="bell", armor=5) for i in range(4)]
    top = [(m + 180 * math.cos(math.radians(q)), 118 - 108 * math.sin(math.radians(q))) for q in range(0, 181, 4)]
    low = [(10 + k * 3, 118 + 20 * abs(math.sin(math.pi * (k * 3) / 71.8))) for k in range(120)]
    c.add("poly", top + low, "teal", 11, 58, "dome")
    c.add("poly", [(m + 128 * math.cos(math.radians(q)), 104 - 76 * math.sin(math.radians(q))) for q in range(0, 181, 6)], "glass", 2, 10, "dome", solid=False)
    for k in range(6):  # ribs down to the rim
        x = 10 + k * 71.8
        c.groove([(m + (x - m) * u, 14 + 106 * u ** 1.7) for u in (.05, .3, .5, .7, .85, 1)], 1.3, 2)
    for k in range(5):
        for u, r in ((.55, 2.2), (.75, 1.8), (.9, 1.4)):
            c.glow("ellipse", box(m + (ROOTS[k] - m) * u, 20 + 92 * u ** 1.7, r), "plasma")
    for k in range(5):  # nerves from the knot to every gland
        c.glow("line", [(m, 72), (m + (ROOTS[k] - m) * .5, 78 + 4 * abs(k - 2)), (ROOTS[k], 112)], "magenta", 2)
    c.glow("ellipse", box(m, 68, 17, 13), "magenta")
    for q in range(6):
        c.add("ellipse", box(*pol(m, 68, 9, q * 60), 3), "violet", 1, 2, "dome", solid=False)
    c.post.append(("ellipse", box(m, 68, 19, 15), kn))
    for i, x in enumerate(ROOTS):
        tank(c, x, 121, 13, 9, "ember", gl[i])
    for i in range(4):
        x = ROOTS[i] + 35.9
        c.add("ellipse", box(x, 113, 7), "obsidian", 2, 3, "dome", solid=False)
        c.glow("ellipse", box(x, 114, 3.5), "red")
        c.post.append(("ellipse", box(x, 113, 8), ey[i]))
        c.guns.append((x, 114))
    for i, (q0, q1) in enumerate(((112, 134), (140, 162))):
        g = [(m + 178 * math.cos(math.radians(q)), 118 - 106 * math.sin(math.radians(q))) for q in range(q0, q1 + 1, 2)] + \
            [(m + 160 * math.cos(math.radians(q)), 116 - 90 * math.sin(math.radians(q))) for q in range(q1, q0 - 1, -2)]
        slab(c, "poly", g, pl[i])
        slab(c, "poly", c._mirror("poly", g), pl[3 - i])
    return c.finish()


def link_body(tip=False):
    c = Body(36, 50)
    m = 17.5
    c.part("link")
    if not tip:
        c.add("poly", c.sym([(12, 2), (8, 14), (9, 32), (13, 47)]), "teal", 7, 8, "ridge")
        for y in (12, 25):
            c.add("poly", [(10, y), (1, y + 11), (10, y + 9)], "gold", 4, 2, "ridge", mirror=True)
        c.glow("line", [(m, 9), (m, 38)], "plasma", 2)
        return c.finish()
    c.add("poly", c.sym([(12, 2), (9, 12), (11, 24)]), "teal", 7, 8, "ridge")
    for x0, x1, x2 in ((11, 2, 9), (24, 33, 26)):
        c.add("line", [(x0, 20), (x1, 32)], "gold", 5, 2, width=6)
        c.add("line", [(x1, 32), (x2, 47)], "gold", 5, 2, width=5)
    c.glow("ellipse", box(m, 21, 4), "red")
    c.guns.append((m, 21))
    return c.finish()


def tendril(root, bends):
    """Centre and turn of every link from the root down; bends: degrees off straight down."""
    out, p = [], root
    for b in bends:
        t = math.radians(b)
        q = off(p, math.sin(t) * 40, math.cos(t) * 40)
        out.append((((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), b))
        p = q
    return out


def medusa():
    sc, bell, link, tip = Scene("descent"), bell_body(), link_body(), link_body(True)
    X, Y = 480, 104
    ox, oy = X - 190, Y - 80
    roots = [(ox + x, oy + 130) for x in ROOTS]
    still = [tendril(r, (b, b * .6, 0, -b * .4, -b * .6)) for r, b in zip(roots, (-16, -8, 3, 8, 16))]
    parts = [(tip if n == 4 else link, p, b) for t in still for n, (p, b) in enumerate(t)] + [(bell, (X, Y), 0)]
    hang = {0: (-22, -36, -40, -26, -6), 2: (-16, -26, -22, -6, 10), 3: (14, 27, 26, 14, -4), 4: (28, 44, 42, 28, 6)}
    ends = {}
    for i, bends in hang.items():
        t = tendril(roots[i], bends)
        for n, (p, b) in reversed(list(enumerate(t))):
            sc.put(tip if n == 4 else link, p, b)
        ends[i] = off(t[-1][0], math.sin(math.radians(t[-1][1])) * 20, math.cos(math.radians(t[-1][1])) * 20)
    # the second tendril is cut at its root: it drops, its gland is bare
    for n, (p, b) in enumerate(tendril((392, 238), (-48, -22, 6, 26))):
        s = sc.put(tip if n == 3 else link, p, b, 0.92)
        s.tint((90, 20, 34), .38)
    sc.put(bell, (X, Y))
    g = (roots[1][0], oy + 121)
    sc.spots([g], 15)
    sc.bits(off(g, 0, 22), 12, 7, (44, 123, 112, 255))
    for r in (22, 27):
        sc.ring(g, r, YELLOW, 255, 2)
    for q in range(4):
        sc.fd.line([pol(*g, 22, q * 90), pol(*g, 36, q * 90)], fill=a(YELLOW, 255), width=3)
    # gripped by the wing and pulled up
    e = ends[3]
    at = (e[0] + 25, e[1] - 2)
    me_ = sc.put(Ship("player", at, 1.0, player=True).img, at, -10)
    sc.things.remove(me_)
    sc.things.insert(16, me_)
    sc.sparks(e, 14, YELLOW)
    sc.halo(e, 24, RED, 22)
    sc.arrow((at[0] + 48, at[1] + 4), (at[0] + 48, at[1] - 62), PINK, 4)
    sc.gun((at[0] + 4, at[1] - 40), -.17, 3, 30)
    for i in range(3):
        sc.ball((ox + ROOTS[2] + 36 + i * 3, oy + 152 + i * 52))
    sc.note(20, 400, "CUT AT THE ROOT:", (346, 340), YELLOW)
    sc.note(20, 422, "ITS GLAND IS BARE", None, YELLOW)
    sc.note(700, 374, "GRIPPED: PULLED UP.", (at[0] + 34, at[1] + 14), PINK)
    sc.note(700, 396, "DASH FREE, AND THE", None, PINK)
    sc.note(700, 418, "WING TIP STAYS", None, PINK)
    sc.note(704, 44, "NERVES", (X + 16, oy + 66), hexc("ff9af0"))
    return sc, parts


# --- 7 Stilt -------------------------------------------------------------------------------------
def stilt_hull():
    c = Body(300, 170)
    m = 149.5
    c.part("body")
    tk = [c.part("tank_%d" % i, parent="body", explosive=17) for i in range(3)]
    ck = c.part("cockpit", parent="body", critical=.5)
    tu = [c.part("turret_%d" % i, parent="body") for i in range(4)]
    pl = [c.part("prow_%d" % i, parent="body", armor=7) for i in range(3)] + [c.part("back_%d" % i, parent="body", armor=6) for i in range(2)]
    c.add("poly", c.sym([(112, 6), (62, 14), (24, 44), (10, 84), (28, 122), (82, 148), (128, 166)]), "gunmetal", 6, 12)
    c.add("poly", c.sym([(118, 20), (72, 28), (42, 54), (32, 84), (46, 112), (90, 132), (130, 146)]), "steel", 3, 5, solid=False)
    for x in (62, 92, 122):
        c.groove([(x, 24), (x + 6, 140)], 1.0, mirror=True)
    for y in (52, 88):
        c.groove([(36, y), (263, y)], 1.0)
    for x, y in ((52, 70), (52, 80), (52, 90)):
        c.add("rect", (x, y, x + 26, y + 4), "obsidian", -1.5, 1, "flat", solid=False, mirror=True)
    c.paint("poly", [(70, 32), (116, 24), (116, 30), (76, 38)], "gold", mirror=True)
    for x, y in ((22, 52), (12, 86), (34, 124)):  # hips
        c.add("ellipse", box(x, y, 13), "gold", 5, 5, "dome", mirror=True)
        c.add("ellipse", box(x, y, 6), "obsidian", -1, 2, solid=False, mirror=True)
    slab(c, "poly", c.sym([(104, 143), (112, 157), (128, 166), (138, 168)]), pl[0])
    g = [(36, 114), (28, 122), (82, 148), (100, 156), (100, 144), (84, 136)]
    slab(c, "poly", g, pl[1])
    slab(c, "poly", c._mirror("poly", g), pl[2])
    g = [(112, 6), (62, 14), (36, 34), (46, 38), (70, 24), (112, 16)]
    slab(c, "poly", g, pl[3])
    slab(c, "poly", c._mirror("poly", g), pl[4])
    for i, x in enumerate((94, m, c.mx(94))):
        tank(c, x, 114 if i == 1 else 108, 17, 11, "ember", tk[i])
    c.add("ellipse", box(m, 62, 26, 24), "obsidian", 2, 2, solid=False)
    c.add("ellipse", box(m, 62, 20, 18), "redglass", 8, 12, "dome", solid=False)
    c.paint("line", [(m, 44), (m, 80)], "gunmetal", width=2)
    c.paint("line", [(m - 20, 62), (m + 20, 62)], "gunmetal", width=2)
    c.post.append(("ellipse", box(m, 62, 26, 24), ck))
    for i, (x, y) in enumerate(((68, 118), (122, 138), (c.mx(122), 138), (c.mx(68), 118))):
        turret(c, x, y, 8, "gold", tu[i], length=20)
    return c.finish()


def limb(p, q, w0, w1, mat, name, light="plasma"):
    """A leg segment from p to q, w0 thick at p and w1 at q: (body, centre, turn)."""
    L = math.dist(p, q)
    c = Body(int(L) + 8, int(max(w0, w1)) + 8)
    m, x1 = (c.h - 1) / 2, c.w - 4
    c.part(name)
    c.add("poly", [(4, m - w0 / 2), (x1, m - w1 / 2), (x1, m + w1 / 2), (4, m + w0 / 2)], mat, 6, min(w0, w1) / 2, "dome")
    for k in range(2, int(L / 14)):
        x = 4 + k * 14
        c.groove([(x, 0), (x, c.h)], .9)
    pl = c.part("shin_plate", parent=name, armor=6)
    slab(c, "poly", [(L * .28, m - w0 * .5), (L * .7, m - w0 * .42), (L * .7, m - 1), (L * .28, m - 1)], pl)
    c.glow("line", [(L * .3, m + w0 * .22), (L * .68, m + w1 * .22)], light, 2)
    c.finish()
    return c, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), -math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def round_body(r, mat, core, claws=0):
    c = Body(int(r * 2) + 14, int(r * 2) + 14)
    m = (c.w - 1) / 2
    c.part("joint")
    for k in range(claws):
        t = k * 360 / claws + 30
        c.add("poly", [pol(m, m, r * .6, t - 26), pol(m, m, r + 6, t), pol(m, m, r * .6, t + 26)], mat, 4, 3)
    c.add("ellipse", box(m, m, r), mat, 6, r * .7, "dome")
    c.add("ellipse", box(m, m, r * .5), "obsidian", -2, 2, solid=False)
    c.glow("ellipse", box(m, m, r * .28), core)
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
        sc.ud.line(pts, fill=(20, 6, 16, 255), width=5)
        sc.ud.line(pts, fill=(212, 120, 255, 255) if lit else (134, 60, 170, 255), width=2)
        if lit:
            sc.fd.line(pts, fill=a(VIOLET, 150), width=2)


def stilt():
    sc, c = Scene("wastes"), stilt_hull()
    knee, foot = round_body(13, "gold", "plasma"), round_body(18, "gunmetal", "magenta", 5)
    X, Y = 480, 158
    hip = lambda x, y: (X - 150 + x, Y - 85 + y)
    legs = [(hip(22, 52), (250, 66), (142, 104)), (hip(12, 86), (222, 188), (92, 240)), (hip(34, 124), (272, 292), (206, 408)),
            (hip(277, 52), (712, 58), (826, 92)), (hip(287, 86), (742, 190), (872, 246)), (hip(265, 124), (690, 296), (744, 412))]
    model = []
    for h, k, f in legs:
        model += [(*limb(k, f, 19, 11, "gunmetal", "shin"),), (*limb(h, k, 20, 17, "steel", "thigh"),), (knee, k, 0), (foot, f, 0)]
    lost = 4
    for i, (h, k, f) in enumerate(legs):  # feet and shins first: they are lower down
        if i == lost:
            continue
        crack(sc, f, 46, i in (1, 2))
        t = sc.put(foot, f, 0, 0.8, 0)
        t.tint((60, 20, 24), .25)
    for i, (h, k, f) in enumerate(legs):
        b, p, r = model[i * 4]
        if i != lost:
            sc.put(b, p, r, 1.0, 0.45).tint((60, 20, 24), .12)
    for i, (h, k, f) in enumerate(legs):
        b, p, r = model[i * 4 + 1]
        t = sc.put(b, p, r)
        if i == lost:
            t.hole(off(k, -4, 0), 15, sc.rng)
        else:
            sc.put(knee, k)
    # one leg shot off at the knee
    b, p, r = model[lost * 4]
    fall = sc.put(b, (846, 264), r - 48, 0.86, 0.5)
    fall.hole(off((846, 264), -36, -40), 9, sc.rng)
    sc.boom(legs[lost][1], 15)
    sc.bits(legs[lost][1], 30, 12, (184, 131, 43, 255))
    sc.put(c, (X, Y))
    # jets out of the older cracks
    jet = (606, 446)
    crack(sc, jet, 54, True, 11)
    for r, col, al in ((40, VIOLET, 80), (28, VIOLET, 150), (18, hexc("f0c8ff"), 220), (10, WHITE, 255)):
        sc.lump(jet, r, a(col, al), sc.fd, .16)
    for i in range(34):
        q, u = sc.rng.uniform(0, math.tau), sc.rng.uniform(24, 50)
        sc.fd.line([off(jet, math.cos(q) * u, math.sin(q) * u), off(jet, math.cos(q) * (u + 13), math.sin(q) * (u + 13))], fill=a(VIOLET, 235), width=2)
    sc.me((430, 462))
    sc.gun((428, 424), .02, 3, 34)
    for i in range(3):
        sc.ball((X - 28 - i * 6, Y + 92 + i * 44))
        sc.ball((X + 82 + i * 26, Y + 66 + i * 42))
    for k in range(3):  # the ground runs down the screen
        y = 330 + k * 40
        sc.td.line([(26, y), (40, y + 13), (54, y)], fill=a(WHITE, 230 - k * 50), width=4)
    sc.arrow((X, Y + 96), (X, Y + 150), PINK, 5)
    sc.note(20, 470, "ITS FEET STAND ON THE", (194, 420), WHITE)
    sc.note(20, 492, "SCROLLING GROUND", None, WHITE)
    sc.note(498, 276, "TOO SLOW:", None, PINK)
    sc.note(498, 298, "CARRIED DOWN", None, PINK)
    sc.note(764, 142, "KNEE SHOT OFF", (754, 180), YELLOW)
    sc.note(686, 492, "ITS STEPS OPEN JETS", (640, 464), VIOLET)
    return sc, model + [(c, (X, Y), 0)]


# --- 8 Echo --------------------------------------------------------------------------------------
def echo_hull():
    """The Classic (player/), nose down, made of the city's black blocks."""
    c = Body(480, 250)
    m = 239.5
    c.part("hull", lift=.3)
    wg = [c.part("wing_l", parent="hull", lift=.35), c.part("wing_r", parent="hull", lift=.35)]
    en = [c.part("engine_l", parent="hull", thrust=.5), c.part("engine_r", parent="hull", thrust=.5)]
    ck = c.part("cockpit", parent="hull", critical=.5)
    re = c.part("reactor", parent="hull", explosive=26)
    tk = [c.part("tank_l", parent="wing_l", explosive=18), c.part("tank_r", parent="wing_r", explosive=18)]
    ra = [c.part("gun_l", parent="wing_l"), c.part("gun_r", parent="wing_r")]
    pl = [c.part("edge_%d" % i, parent="wing_l" if i < 2 else "wing_r", armor=6) for i in range(4)]
    wing = [(214, 40), (110, 34), (40, 42), (12, 58), (10, 78), (24, 90), (116, 124), (214, 164)]
    c.add("poly", wing, "obsidian", 5, 9, mirror=True)
    # blocks of the city: rotated grids with roofs of different heights
    rng = random.Random(8)
    for i in range(7):
        for j in range(5):
            x, y = 34 + i * 25 + j * 7, 48 + j * 21 - i * 1.5
            c.add("poly", [(x, y), (x + 20, y - 2), (x + 23, y + 15), (x + 3, y + 17)], rng.choice(["obsidian", "gunmetal", "obsidian"]),
                  rng.uniform(.8, 3.4), 2, solid=False, mirror=True)
            if rng.random() < .55:
                c.glow("rect", (x + 8, y + 5, x + 9, y + 6), "plasma", mirror=True)
    c.glow("line", [(30, 88), (116, 118), (208, 156)], "plasma", 3, True)  # the lit leading edge
    c.glow("line", [(16, 62), (46, 48), (110, 40)], "plasma", 2, True)
    for x in (174,):  # engines
        c.add("poly", [(x - 24, 24), (x + 24, 24), (x + 26, 60), (x + 24, 122), (x - 24, 122), (x - 26, 60)], "gunmetal", 7, 12, "dome", mirror=True)
        for y in (44, 66, 88):
            c.groove([(x - 26, y), (x + 26, y)], 1.1, mirror=True)
        c.add("rect", (x - 18, 104, x + 18, 122), "obsidian", -4, 2, solid=False, mirror=True)
        c.add("rect", (x - 18, 12, x + 18, 28), "steel", 3, 3, mirror=True)
        c.glow("rect", (x - 13, 12, x + 13, 20), "plasma", mirror=True)
    c.add("poly", c.sym([(222, 8), (208, 40), (206, 130), (214, 168), (222, 204), (231, 232), (238, 248)]), "gunmetal", 9, 16, "dome")
    for y in range(24, 130, 16):
        c.groove([(208, y), (271, y)], .9)
    c.glow("line", [(213, 46), (213, 126), (221, 166)], "plasma", 2, True)
    c.add("line", [(26, 58), (26, 122)], "gunmetal", 5, 2, width=9, mirror=True)  # the rails with the wing guns
    c.glow("ellipse", box(26, 119, 2.5), "red", mirror=True)
    c.guns += [(26, 122), (c.mx(26), 122), (m, 246)]
    c.assign("poly", [(0, 0), (205, 0), (205, 170), (0, 170)], wg[0])
    c.assign("poly", [(274, 0), (479, 0), (479, 170), (274, 170)], wg[1])
    c.assign("rect", (147, 0, 201, 123), en[0])
    c.assign("rect", (c.mx(201), 0, c.mx(147), 123), en[1])
    tank(c, m, 88, 17, 29, "plasma", re)
    tank(c, 104, 76, 20, 10, "ember", tk[0])
    tank(c, c.mx(104), 76, 20, 10, "ember", tk[1])
    c.add("ellipse", box(m, 178, 15, 36), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(m, 178, 12, 33), "glass", 6, 9, "dome", solid=False)
    for y in (164, 184):
        c.paint("line", [(m - 12, y), (m + 12, y)], "obsidian", width=2)
    c.post.append(("ellipse", box(m, 178, 15, 36), ck))
    for i, g in enumerate(([(44, 90), (52, 101), (116, 126), (116, 113)], [(122, 116), (122, 130), (200, 161), (200, 148)])):
        slab(c, "poly", g, pl[i])
        slab(c, "poly", c._mirror("poly", g), pl[3 - i])
    for i, x in enumerate((26, c.mx(26))):
        c.post.append(("rect", (x - 6, 92, x + 6, 124), ra[i]))
    return c.finish()


def twin(img):
    """The player's ship as the city would build it: black, its lights cyan."""
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, al = px[x, y]
            if al:
                v = (r * 3 + g * 6 + b) / 2550
                hot = b > 200 and r < 130
                px[x, y] = (int(60 + 90 * v), int(170 + 85 * v), int(200 + 55 * v), al) if hot else (int(30 + 140 * v), int(26 + 128 * v), int(48 + 170 * v), al)
    return out.rotate(180)


def echo():
    sc, c = Scene("city"), echo_hull()
    X, Y = 296, 146
    sc.put(c, (X, Y))
    me1 = (296, 462)
    # both fire the same gun, a fan of five
    for k in range(-2, 3):
        ang = k * .14
        sc.gun(off(me1, ang * 60, -40), ang, 2, 30)
        for i in range(4 if k else 3):
            dx, dy = ws.heading(math.pi - k * .27)
            sc.ball(off((X, Y + 118), dx * (30 + i * 52), dy * (30 + i * 52)), 5)
    sc.me(me1)
    # the duel: out of the wreck, at the player's size
    W0 = 778
    wreck = sc.put(c, (W0, 104), 9, 0.7, 0.6)
    wreck.tint((14, 12, 18), .55)
    for i in range(16):
        wreck.hole((W0 + sc.rng.uniform(-150, 150), 104 + sc.rng.uniform(-60, 60)), sc.rng.uniform(6, 19), sc.rng)
    for p, r in (((-92, -8), 17), ((70, 14), 20), ((8, -26), 13)):
        sc.boom(off((W0, 104), *p), r)
    for i in range(24):
        sc.smoke((W0 + sc.rng.uniform(-150, 150), 104 + sc.rng.uniform(-50, 70)), sc.rng.uniform(6, 16), 60)
    mine = Thing(Ship("player", (100, 100), 1.0, player=True).img, (100, 100))
    for p, r in (((-25, 18), 11), ((-14, 6), 5), ((18, 14), 5), ((4, 24), 4)):
        mine.hole(off((100, 100), *p), r, random.Random(3))
    other = twin(mine.img)
    you, it = (742, 456), (802, 262)
    sc.put(other, it)
    old = sc.mine
    sc.put(mine.img, you)
    sc.ring(you, 41, CYAN, 110)
    sc.ring(it, 41, hexc("ff7391"), 150)
    sc.gun(off(you, 6, -40), .2, 3, 34)
    for i in range(4):
        sc.ball(off(it, -4 - i * 9, 44 + i * 32))
    sc.mine = old
    sc.td.line((586, 0, 586, VH), fill=INK, width=8)
    sc.td.line((586, 0, 586, VH), fill=YELLOW, width=2)
    big(sc.td, 14, 12, "1", YELLOW, 3)
    big(sc.td, 602, 12, "2", YELLOW, 3)
    sc.note(20, 338, "YOUR SHIP, YOUR", None, CYAN)
    sc.note(20, 360, "GUN, YOUR TIER", None, CYAN)
    sc.note(606, 356, "SAME HOLES", (it[0] + 14, it[1] + 10), CYAN)
    sc.note(812, 446, "AS YOURS", (you[0] - 22, you[1] + 14), CYAN)
    return sc, [(c, (0, 0), 0)]


# --- the sheet -----------------------------------------------------------------------------------
DESIGNS = [
    ("dredger", dredger, "OCEAN", ("WEARS THE WRECKS OF SHIPS YOU SHOT DOWN,", "ONE IN FRONT OF EACH TANK. SET OFF A TANK",
                                   "THAT A WRECK STILL HAS, OR CUT ITS CRANE.")),
    ("bombard", bombard, "EARTH", ("THREE SIEGE GUNS. HOLE A BARREL AND THE", "NEXT SHELL BURSTS INSIDE IT, WITH THE",
                                   "BREECH AND ALL THAT STANDS BESIDE IT.")),
    ("thunderhead", thunderhead, "CLOUDS", ("ITS LIGHTNING STRIKES WHAT IS NEAREST TO", "THE CIRCLE. PLATES SHIELD ITS CAPACITORS",
                                            "FROM YOUR GUN, BUT NOT FROM ITS OWN BOLT.")),
    ("ascender", ascender, "EDGE OF SPACE", ("FLIES AWAY FROM YOU BEHIND A WALL OF FIRE.", "THREE OF SEVEN ENGINES GONE AND IT FALLS.",
                                             "TOO SLOW, AND YOUR CRATES ARE GONE.")),
    ("orrery", orrery, "SPACE", ("A SUN WITH EIGHT MOONS ON BEAMS. SHOOT A", "MOON'S CLASP AND IT FLIES OFF THE WAY IT",
                                 "WAS GOING. THE SUN IS THE WEAK POINT.")),
    ("medusa", medusa, "ALIEN DESCENT", ("FIVE TENDRILS HANG BETWEEN YOU AND IT.", "CUT ONE AT THE ROOT TO BARE ITS GLAND.",
                                         "WITH ALL FIVE GLANDS GONE IT FALLS.")),
    ("stilt", stilt, "ALIEN WASTES", ("THE ONLY ENEMY THAT WALKS. SHOOT ITS KNEES:", "WITH EACH LEG LOST IT IS SLOWER, AND THE",
                                      "GROUND CARRIES IT DOWN TOWARD YOU.")),
    ("echo", echo, "ALIEN CITY - FINAL", ("A GIANT OF YOUR OWN SHIP WITH YOUR WEAPONS.", "OUT OF ITS WRECK COMES A TWIN AT YOUR SIZE,",
                                          "WITH EVERY HOLE YOU HAVE.")),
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
