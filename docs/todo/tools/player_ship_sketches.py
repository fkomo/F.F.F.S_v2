"""Four more ships to pick the player's three from (docs/todo/player-ships.md), none of them in the game: Forktail, Racer, Swift, Warthog.

Run:  python docs/todo/tools/player_ship_sketches.py [name ...]   (names: build only those anew; the pictures always show all)
 -> docs/todo/sketches/ships/<name>/     the ship in the game's own format (enemies/README.md)
    docs/todo/sketches/ships_new.png     the four, with their parts and shot apart
    docs/todo/sketches/ships_by_role.png all eleven candidates by role, at the size they have in the game
One that is picked moves: its function to tools/planes.py (into PLANES), its paint to RAMPS in tools/hs.py, its folder to player/.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(REPO, "tools"))
import hs
from gen_ships import box
from planes import halves, plane
from talon import C, sym
from weapon_sketches import _GROUND, CYAN, GREEN, INK, MIST, ORANGE, SLATE, STEEL, WHITE, YELLOW, big, hexc, text

SKETCHES = os.path.join(REPO, "docs", "todo", "sketches")
hs.RAMPS.update({  # paint that no ship in the game has
    "tangerine": ["#1e0a04", "#4c1c08", "#84340c", "#bc5210", "#ec7618", "#ff9c3c", "#ffc67c", "#fff0d4"],
    "racing": ["#04120c", "#08281a", "#0c432a", "#12633c", "#1c8650", "#3cac6c", "#84d49c", "#dcf8e0"],
    "sage": ["#0d1210", "#1d2622", "#313e37", "#48584e", "#637567", "#849684", "#b0bea8", "#e2ead8"],
})


# --- the ships: each gives canvas, guns, tail muzzle, propellers, like those in tools/planes.py ------
def forktail():
    """All-rounder. Twin-boom fighter in bare metal: the pilot in a pod between two engines whose booms carry the tail."""
    c, wings, engines, ck, re = plane("wing")
    booms = [c.part("boom_" + s, parent="wing_" + s) for s in "lr"]
    c.add("rect", (13, 52, 50, 56), "steel", 2, 2)  # the tail, from boom to boom
    c.paint("rect", (13, 55, 50, 56), "canary")
    c.add("poly", [(32, 22), (20, 22), (6, 25), (1, 27.5), (0, 30), (4, 32.5), (20, 36), (32, 37)], "steel", 2.5, 3, mirror=True)
    c.paint("poly", [(6, 24), (0, 27), (0, 33), (6, 34)], "canary", mirror=True)
    for x in (8, 10):  # stripes round the wings
        c.paint("rect", (x, 22, x, 36), "obsidian", mirror=True)
    c.groove([(5, 31), (17, 33.5)], 0.9, mirror=True)
    c.add("poly", [(18, 5), (15.5, 7), (14, 12), (14, 30), (15.5, 42), (16.5, 59), (18, 61), (19.5, 59), (20.5, 42), (22, 30), (22, 12), (20.5, 7)],
          "steel", 4, 4, "dome", mirror=True)
    c.paint("rect", (13, 5, 23, 12), "canary", mirror=True)
    c.add("ellipse", box(18, 6, 2.2, 3), "gunmetal", 3, 2, "dome", mirror=True)
    c.add("rect", (17, 18, 19, 22), "obsidian", -1.5, 1, "flat", solid=False, mirror=True)  # what the engines breathe through
    c.paint("rect", (17, 18, 19, 18), "ember", mirror=True)
    c.add("rect", (18, 49, 18, 61), "canary", 2.5, 1, "flat", mirror=True)  # fins
    c.add("poly", sym([(31.5, 7), (29, 9), (27, 14), (26.5, 24), (27.5, 34), (30, 43), (31.5, 45)]), "steel", 4, 4.5, "dome")
    c.paint("poly", sym([(31.5, 7), (29, 9), (28, 12), (31.5, 12)]), "gunmetal")
    for x in (29, 31):  # the guns in the nose
        c.add("rect", (x, 4, x, 9), "gunmetal", 2, 1, "flat", mirror=True)
    c.add("poly", sym([(31.5, 17), (29.5, 18), (28.5, 22), (29, 28), (31.5, 30)]), "glass", 2.5, 2.5, "dome", solid=False)
    c.groove([(29, 22), (34, 22)], 0.8)
    c.groove([(29, 26), (34, 26)], 0.8)
    c.add("ellipse", box(C, 36, 1.5, 2), "ember", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 21, 25, 37), wings)
    halves(c, "rect", (13, 38, 23, 62), booms)
    halves(c, "rect", (13, 50, 31, 62), booms)
    halves(c, "rect", (13, 2, 23, 20), engines)
    c.assign("ellipse", box(C, 23.5, 3.5, 6.5), ck)
    c.assign("ellipse", box(C, 36, 2, 2.5), re)
    return c, [(C, 4), (3, 27), (60, 27)], [31, 55], [[18.5, 5, 11], [44.5, 5, 11]]


def racer():
    """Quick. A big engine with stubby wings and hardly a tail, the pilot sitting right in front of the fin: the smallest of all."""
    c, wings, engines, ck, re = plane()
    c.add("poly", [(30, 23), (20, 23), (12, 25), (8, 28), (7, 31), (9, 34), (15, 36), (30, 36)], "racing", 2.5, 3, mirror=True)
    c.paint("poly", [(12, 23), (6, 27), (6, 35), (12, 37)], "white", mirror=True)
    c.groove([(11, 33), (25, 33)], 0.9, mirror=True)
    c.add("ellipse", box(17.5, 28.5, 3.4, 3.4), "white", 0, 1, "flat", solid=False, mirror=True)  # its number, 7
    for g in ((16, 27, 19, 27), (18, 28, 18, 28), (17, 29, 17, 30)):
        c.paint("rect", g, "obsidian")
        c.paint("rect", (g[0] + 28, g[1], g[2] + 28, g[3]), "obsidian")
    c.add("poly", [(24, 19), (22.5, 21), (22, 27), (23, 31), (24.5, 31), (25, 25), (25, 19)], "white", 2, 2, "dome", mirror=True)  # wheels
    c.add("poly", [(30, 47), (23, 48), (21, 50), (23, 53), (30, 53)], "racing", 2, 2, mirror=True)
    c.add("poly", sym([(31.5, 11), (25.5, 12), (23.5, 15), (23.5, 27), (25, 36), (27.5, 45), (30, 54), (31.5, 55)]), "racing", 4.5, 5.5, "dome")
    c.paint("poly", [(25, 29), (27, 29), (30, 47), (29, 51), (26, 42)], "white", mirror=True)  # a flash along the sides
    c.add("ellipse", box(C, 14.5, 8.5, 6), "white", 3, 2.5, "dome")
    c.paint("rect", (22, 17, 41, 18), "scarlet")
    c.add("ellipse", box(C, 13, 6.2, 4.2), "gunmetal", -1.5, 1.5, solid=False)
    for q in ((25.5, 11), (26, 15.5), (29, 8.5)):  # between the cylinders
        c.groove([(31, 13), q], 1.2, mirror=True)
    c.add("ellipse", box(C, 11, 2, 3.6), "scarlet", 4.5, 2, "dome")
    c.add("poly", sym([(31.5, 36), (29.5, 37), (28.8, 40), (29.5, 44), (31.5, 45)]), "glass", 2.5, 2.2, "dome", solid=False)
    c.groove([(29, 40), (34, 40)], 0.8)
    c.add("rect", (31, 45, 32, 56), "scarlet", 2.5, 1, "flat")  # fin
    c.add("ellipse", box(C, 27, 1.6, 2.2), "ember", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 18, 22, 37), wings)
    halves(c, "rect", (22, 5, 28, 19), engines)
    c.assign("rect", (28, 36, 35, 45), ck)
    c.assign("ellipse", box(C, 27, 2.2, 2.8), re)
    return c, [(C, 7), (10, 26), (53, 26)], [31, 55], [[31.5, 7, 11]]


def swift():
    """Quick. Jet with its wings swept forward and little ones in front of them."""
    c, wings, engines, ck, re = plane()
    c.add("poly", [(29, 14), (20, 20), (19, 23), (21, 24), (29, 22)], "white", 2, 2, mirror=True)  # the little ones
    c.paint("poly", [(21, 18), (18, 21), (18, 25), (22, 25)], "obsidian", mirror=True)
    c.add("poly", [(28, 32), (15, 27), (4, 17), (1, 16), (1, 20), (4, 26), (14, 41), (22, 49), (28, 50)], "tangerine", 2.5, 3, mirror=True)
    c.paint("poly", [(8, 20), (4, 16), (0, 15), (0, 20), (4, 27), (6, 29)], "white", mirror=True)
    c.paint("poly", [(8, 20), (10, 22), (8, 32), (6, 29)], "obsidian", mirror=True)
    c.groove([(11, 33), (23, 44)], 1.0, mirror=True)
    c.add("poly", [(28, 44), (24, 50), (21, 58), (24, 58), (28, 55)], "tangerine", 3, 2, mirror=True)  # twin fins
    c.paint("poly", [(23, 53), (20, 59), (24, 59), (24, 54)], "white", mirror=True)
    c.add("poly", [(27, 27), (25, 30), (25, 54), (26, 57), (31, 57), (31, 27)], "tangerine", 1.5, 2, mirror=True)  # the engines beside each other
    c.add("rect", (25, 27, 27, 29), "obsidian", 1, 1, "flat", mirror=True)
    c.add("poly", [(27, 46), (25.5, 48), (25.5, 57), (30, 57), (30, 48)], "gunmetal", 2.5, 2.2, "dome", mirror=True)
    c.add("rect", (26, 56, 30, 60), "steel", 2, 1.5, mirror=True)
    c.paint("rect", (27, 60, 29, 60), "ember", mirror=True)
    c.add("poly", sym([(31.5, 0), (30.5, 4), (29, 9), (28, 16), (28, 34), (29.5, 48), (31.5, 53)]), "white", 4, 4, "dome")
    c.paint("poly", sym([(31.5, 41), (29.5, 44), (29.6, 50), (31.5, 53)]), "tangerine")
    c.paint("poly", sym([(31.5, 0), (30.5, 4), (30, 6), (31.5, 6)]), "obsidian")
    c.add("poly", sym([(31.5, 9), (30, 11), (29.2, 16), (29.8, 22), (31.5, 24)]), "glass", 2.5, 2.2, "dome", solid=False)
    c.groove([(29, 15), (34, 15)], 0.8)
    c.add("ellipse", box(C, 36, 1.5, 3), "plasma", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 14, 25, 28), wings)
    halves(c, "rect", (0, 28, 24, 60), wings)
    halves(c, "poly", [(29, 13), (28, 13), (18, 19), (18, 26), (28, 24), (28, 13)], [1, 1])  # the little ones stay with the hull
    halves(c, "rect", (25, 45, 30, 61), engines)
    c.assign("ellipse", box(C, 16, 3, 8), ck)
    c.assign("ellipse", box(C, 36, 2, 3.5), re)
    return c, [(C, 1), (2, 17), (61, 17)], [31, 56], []


def shark(im):
    """The Warthog's mouth and eyes, painted on the finished sprite: light and shade would swallow teeth this small."""
    red, dark, white = (200, 44, 40, 255), (26, 14, 20, 255), (244, 244, 244, 255)
    for x in range(24, 32):
        y = 8 + (31 - x) * 7 // 8
        bite = (dark, white) if x % 2 else (white, dark)
        for k, col in enumerate((red,) + bite + (red,)):
            for q in (x, 63 - x):
                if im.getpixel((q, y + k))[3] and im.getpixel((q - 1, y + k))[3] and im.getpixel((q + 1, y + k))[3]:  # not on its outline
                    im.putpixel((q, y + k), col)
    for x, y, col in ((26, 19, white), (27, 19, white), (26, 20, white), (27, 20, dark)):
        for q in (x, 63 - x):
            im.putpixel((q, y), col)


def warthog():
    """Heavy. Flying tank: a gun with a ship round it, wide wings full of pylons, two big engines on its back and a shark's mouth."""
    c, wings, engines, ck, re = plane()
    c.add("rect", (17, 55, 46, 60), "sage", 2, 2)  # the tail with a fin at each end
    c.add("poly", [(16, 52), (15, 54), (15, 62), (18, 62), (18, 52)], "gunmetal", 3.5, 1.5, mirror=True)
    for x, y in ((6, 23), (11, 22), (16, 21)):  # what hangs under the wings
        c.add("poly", [(x, y - 2), (x - 1.5, y), (x - 1.5, y + 12), (x + 1.5, y + 12), (x + 1.5, y)], "gunmetal", 3, 2, "dome", mirror=True)
        c.paint("rect", (x - 1, y - 2, x + 1, y), "scarlet", mirror=True)
    c.add("poly", [(32, 24), (20, 25), (4, 26), (0, 28), (0, 35), (3, 37), (20, 39), (32, 40)], "sage", 3, 3, mirror=True)
    c.paint("poly", [(4, 25), (10, 25), (6, 31), (9, 38), (2, 38), (0, 34)], "gunmetal", mirror=True)  # camouflage
    c.paint("poly", [(16, 25), (22, 24), (20, 31), (24, 40), (15, 39), (18, 32)], "gunmetal", mirror=True)
    c.groove([(2, 34.5), (21, 36.5)], 1.0, mirror=True)
    c.add("poly", sym([(31.5, 5), (27.5, 6), (24.5, 10), (24, 18), (25, 40), (27, 50), (29, 61), (31.5, 62)]), "sage", 4, 4.5, "dome")
    c.paint("poly", [(25, 26), (30, 25), (29, 34), (32, 40), (28, 46), (25, 40)], "gunmetal")
    c.paint("poly", [(38, 38), (34, 41), (35, 50), (38, 48)], "gunmetal")
    c.add("rect", (30, 0, 33, 8), "gunmetal", 3, 2)  # the gun
    c.groove([(31.5, 0), (31.5, 7)], 1.2)
    c.add("rect", (30, 3, 33, 3), "steel", 1, 1, "flat")
    c.add("poly", sym([(31.5, 15), (29.5, 16), (28.5, 20), (29, 25), (31.5, 27)]), "glass", 2.5, 2.5, "dome", solid=False)
    c.groove([(29, 20), (34, 20)], 0.8)
    c.add("rect", (24, 44, 27, 48), "sage", 2, 1.5, mirror=True)  # what the engines hang on
    c.add("poly", [(19, 39), (18, 41), (18, 51), (19.5, 54), (24.5, 54), (26, 51), (26, 41), (25, 39)], "sage", 5, 4, "dome", mirror=True)
    c.add("rect", (19, 38, 25, 40), "steel", 2, 1.5, mirror=True)
    c.add("ellipse", box(22, 39.5, 2.2, 1.2), "obsidian", -1.5, 1, "flat", solid=False, mirror=True)
    c.paint("rect", (18, 46, 26, 47), "canary", mirror=True)
    c.add("rect", (20, 53, 24, 55), "gunmetal", 1, 1, mirror=True)
    c.paint("rect", (21, 55, 23, 55), "ember", mirror=True)
    c.add("ellipse", box(C, 33, 2, 2.6), "acid", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 18, 24, 40), wings)
    halves(c, "rect", (17, 38, 26, 56), engines)
    c.assign("rect", (28, 15, 35, 27), ck)
    c.assign("ellipse", box(C, 33, 2.6, 3.2), re)
    c.over = shark
    return c, [(C, 0), (5, 23), (58, 23)], [31, 61], []


SHIPS = {f.__name__: f for f in (forktail, racer, swift, warthog)}
ROLES = {  # which ships fit it, the new ones among them; what it is better and worse at (docs/todo/player-ships.md)
    "ALL-ROUNDER": (CYAN, ("classic", "talon", "warbird", "forktail"), (), ()),
    "QUICK": (YELLOW, ("biplane", "talon", "racer", "swift"), ("FASTER", "SHIELD BACK SOONER"), ("WEAKER SHIELD",)),
    "HEAVY": (ORANGE, ("jumbo", "shuttle", "seaplane", "warthog"), ("STRONGER SHIELD", "REGROWS FASTER"), ("SLOWER", "A BIGGER TARGET")),
}
ABOUT = {  # three rows of 24 letters at most
    "forktail": ("TWO BOOMS CARRY THE TAIL.", "A LOST WING TAKES ITS", "ENGINE AND BOOM ALONG."),
    "racer": ("ALL ENGINE, AND THE", "SMALLEST SHIP OF ALL:", "LITTLE TO HIT."),
    "swift": ("WINGS SWEPT FORWARD.", "THIN, WITH BOTH ENGINES", "SIDE BY SIDE."),
    "warthog": ("A GUN WITH A SHIP ROUND", "IT. ITS ENGINES SIT ON", "THE HULL, NOT THE WINGS."),
}


# --- a ship as the game shows it -------------------------------------------------------------------
class Body:
    """A ship's files, and what the game draws at them: engine fire or propellers, and a shadow."""

    def __init__(self, name):
        folder = os.path.join(SKETCHES, "ships", name) if name in SHIPS else os.path.join(REPO, "player", "" if name == "classic" else name)
        self.d = json.load(open(os.path.join(folder, ("player" if name == "classic" else name) + ".json"), encoding="utf-8"))
        self.im, self.mask = (Image.open(os.path.join(folder, f)).convert("RGBA") for f in ("sprite.png", "parts.png"))

    def part(self, *names):
        """The pixels of these parts and of what hangs on them."""
        parts, names = self.d["parts"], set(names)
        for p in parts:  # a parent comes before its children
            if p.get("parent") in names:
                names.add(p["name"])
        want = {hexc(p["color"]) for p in parts if p["name"] in names}
        px = self.mask.load()
        return [(x, y) for y in range(self.im.height) for x in range(self.im.width) if px[x, y] in want]

    def exhausts(self):
        """As player.exhausts(): the rear end under the middle of each engine."""
        out = []
        for p in self.d["parts"]:
            if "thrust" in p and not self.d.get("props"):
                at = self.part(p["name"])
                x = int(sum(q[0] for q in at) / len(at))
                y = max(q[1] for q in at if q[0] == x)
                while y + 1 < self.im.height and self.im.getpixel((x, y + 1))[3]:
                    y += 1
                out.append((x, y + 1))
        return out

    def draw(self, im, cx, cy, k=1, burst=0):
        """Onto im, its middle at cx, cy, k times as big. burst: how long the engines burn."""
        ox, oy = cx - self.im.width * k // 2, cy - self.im.height * k // 2
        big_ = self.im.resize((self.im.width * k, self.im.height * k), Image.NEAREST)
        dark = Image.new("RGBA", big_.size, (0, 0, 0, 0))
        dark.putalpha(big_.getchannel("A").point(lambda v: 90 if v else 0))
        im.alpha_composite(dark, (ox + 9 * k, oy + 13 * k))
        im.alpha_composite(big_, (ox, oy))
        fx = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(fx)
        for x, y in self.exhausts():
            x, y = ox + x * k, oy + y * k
            for w, n, col in ((2, 11 + burst, (51, 128, 255, 115)), (1, 7 + burst, (128, 230, 255, 205))):
                d.rectangle((x - (w - 1) * k, y, x + (w + 1) * k - 1, y + n * k), fill=col)
        for x, y, r in self.d.get("props", ()):
            x, y = ox + round((x + .5) * k), oy + round((y + .5) * k)
            d.rectangle((x - r * k, y - k, x + r * k - 1, y + k - 1), fill=(204, 230, 255, 72))
            d.rectangle((x - r * k * 3 // 4, y - k, x + r * k * 3 // 4 - 1, y - 1), fill=(242, 247, 255, 217))
            d.rectangle((x - r * k * 3 // 4, y, x + r * k * 3 // 4 - 1, y + k - 1), fill=(26, 28, 43, 178))
        im.alpha_composite(fx)

    def shot_up(self, lost, seed):
        """Without these parts, and with holes in what is left."""
        out, rng = Body.__new__(Body), random.Random(seed)
        out.d, out.mask, out.im = {"parts": []}, self.mask, self.im.copy()
        px = out.im.load()
        gone = set(self.part(*lost))
        rest = [(x, y) for y in range(self.im.height) for x in range(self.im.width) if px[x, y][3] and (x, y) not in gone]
        for _ in range(4):
            cx, cy = rng.choice(rest)
            r = rng.uniform(1.5, 3)
            gone |= {q for q in rest if math.dist(q, (cx, cy)) < r * rng.uniform(.8, 1.2)}
        for x, y in rest:
            near = min(math.dist((x, y), q) for q in gone)
            if near < 3:  # charred round every hole
                px[x, y] = tuple(int(v * (.35 + .15 * near)) for v in px[x, y][:3]) + (255,)
        for q in gone:
            px[q] = (0, 0, 0, 0)
        return out


def ground(w, h, x, y):
    im = _GROUND.crop((x, y, x + w * 2, y + h * 2)).resize((w, h), Image.BOX)
    return Image.eval(im, lambda v: int(v * .72)).convert("RGBA")


def middle(d, cx, y, t, col):
    text(d, cx - (len(t) * 6 - 1) // 2, y, t, col)


# --- the pictures ----------------------------------------------------------------------------------
def new_ones():
    """The four of them: over the ground, their parts, shot apart."""
    w, gap = 156, 6
    im = Image.new("RGBA", (gap + (w + gap) * len(SHIPS), 326), INK)
    d = ImageDraw.Draw(im)
    for i, name in enumerate(SHIPS):
        b, x = Body(name), gap + i * (w + gap)
        role = next(r for r in ROLES if name in ROLES[r][1])
        col = ROLES[role][0]
        im.paste(ground(w, 170, 10 + 60 * i, 20 + 50 * (i % 2)), (x, 6))
        b.draw(im, x + w // 2, 84, 2)
        d.rectangle((x - 1, 5, x + w, 176), outline=SLATE)
        d.rectangle((x - 1, 177, x + w, 178), fill=col)
        big(d, x + 4, 184, name, WHITE)
        text(d, x + w - 5 - 6 * len(role), 186, role, col)
        for k, t in enumerate(ABOUT[name]):
            text(d, x + 4, 200 + k * 10, t, MIST)
        for k, (what, part) in enumerate((("PARTS", None), ("A WING LOST", "wing_l"))):
            cx = x + w // 4 + k * w // 2
            d.rectangle((cx - 37, 234, cx + 36, 307), fill=hexc("22344a"))
            if part:
                b.shot_up([part], 7 + i).draw(im, cx, 271)
            else:
                im.alpha_composite(b.mask, (cx - 32, 239))
            middle(d, cx, 312, what, STEEL)
    return im


def by_role():
    """Every candidate at the size it has in the game."""
    left, cell, row = 134, 92, 104
    im = Image.new("RGBA", (left + cell * 4 + 6, row * len(ROLES) + 6), INK)
    d = ImageDraw.Draw(im)
    for i, (role, (col, ships, better, worse)) in enumerate(ROLES.items()):
        y = 6 + i * row
        big(d, 8, y + 26, role, col)
        lines = [("+ " + t, GREEN) for t in better] + [("- " + t, ORANGE) for t in worse]
        for k, (t, c) in enumerate(lines or [("NOTHING BETTER,", MIST), ("NOTHING WORSE", MIST)]):
            text(d, 8, y + 42 + k * 10, t, c)
        im.paste(ground(cell * 4, row - 6, 2, 130 * i), (left, y))
        for k, name in enumerate(ships):
            cx = left + cell * k + cell // 2
            Body(name).draw(im, cx, y + 40)
            middle(d, cx, y + row - 18, name.upper(), WHITE)
            if name in SHIPS:
                d.rectangle((cx - cell // 2 + 5, y + 5, cx - cell // 2 + 25, y + 15), fill=GREEN)
                for r, line in enumerate(("#...#.####.#...#", "##..#.#....#...#", "#.#.#.###..#.#.#", "#..##.#....#.#.#", "#...#.####..#.#.")):
                    for q, ch in enumerate(line):
                        if ch == "#":
                            d.point((cx - cell // 2 + 7 + q, y + 8 + r), fill=INK)
    return im


def out(im, name):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).convert("RGB").save(os.path.join(SKETCHES, name + ".png"), optimize=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or SHIPS:
        c, guns, tail, props = SHIPS[name]()
        c.save(os.path.join(SKETCHES, "ships", name), name, guns, tail=tail, over=getattr(c, "over", None), **({"props": props} if props else {}))
    out(new_ones(), "ships_new")
    out(by_role(), "ships_by_role")
