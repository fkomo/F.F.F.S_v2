"""Concept sheets for five new enemies: the ship with its parts named, then its mechanic in two scenes. Drawn with the
ships' own renderer (hs.py) over the real ground, with the helpers of weapon_sketches.py.
run: python tools/enemy_sketches.py [names] -> docs/todo/sketches/enemy_<name>.png (all of them without names)
Plan: docs/todo/enemies.md. Sketches only: nothing here is used by the game."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

import hs
from gen_ships import C, arc_poly, box, glow, hexagon, pol, socket, sym
from weapon_sketches import (CYAN, GREEN, INK, MIST, ORANGE, PH, PW, RED, REPO, SLATE, WHITE, YELLOW, Scene, Ship, a, big,
                             hexc, player, text, toward)

OUT = os.path.join(REPO, "docs", "todo", "sketches")
SHOT, BLACK = hexc("ff4d6d"), hexc("1a1c2c")
_made = {}


def art(fn, *args):
    """A ship's picture, rendered once."""
    key = (fn.__name__,) + args
    if key not in _made:
        _made[key] = fn(*args).render()
    return _made[key]


def put(sc, img, pos, rot=0.0, shield=False, scale=1.0):
    """A sketched ship in a scene. rot: degrees, counterclockwise."""
    s = Ship.__new__(Ship)
    if scale != 1.0:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.NEAREST)
    s.img = img.rotate(rot, Image.NEAREST, expand=True) if rot else img.copy()
    s.pos, s.shield = pos, shield
    s.ox, s.oy = round(pos[0] - s.img.width / 2), round(pos[1] - s.img.height / 2)
    s.px = s.img.load()
    sc.ships.append(s)
    return s


def shot(sc, p, ang, col=SHOT):
    """An enemy shot as the game draws it. ang: 0 = up the screen, clockwise."""
    dx, dy = math.sin(ang), -math.cos(ang)
    sc.fd.line([(p[0] - dx * 12, p[1] - dy * 12), p], fill=a(col, 110), width=3)
    sc.md.ellipse(box(*p, 4), fill=BLACK)
    sc.md.ellipse(box(*p, 3), fill=col)
    sc.dot(p, 6, col, 45)
    sc.dot(p, 1.5, WHITE)


def dashes(sc, pts, col, alpha=150):
    for p, q in zip(pts[::2], pts[1::2]):
        sc.glow_line(p, q, col, 1, alpha)


def along(p, q, n):
    return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]


def arrow(sc, p, q, col=WHITE):
    sc.md.line([p, q], fill=col, width=1)
    t = math.atan2(q[1] - p[1], q[0] - p[0])
    for s in (2.6, -2.6):
        sc.md.line([q, (q[0] + math.cos(t + s) * 6, q[1] + math.sin(t + s) * 6)], fill=col, width=1)


# --- Urchin ----------------------------------------------------------------------------------------
SPINES = 12


def urchin(lost=()):
    c = hs.Canvas()
    for i in range(SPINES):
        if i in lost:
            continue
        t = 90 + i * 360 / SPINES
        L = 54 if i % 2 == 0 else 46
        c.add("poly", [pol(C, C, 17, t - 17), pol(C, C, 30, t - 7), pol(C, C, L, t), pol(C, C, 30, t + 7),
                       pol(C, C, 17, t + 17)], "chitin", 5, 4, "ridge")
        c.paint("poly", [pol(C, C, L - 9, t - 5), pol(C, C, L, t), pol(C, C, L - 9, t + 5)], "ivory")
    c.add("ellipse", box(C, C, 21), "chitin", 6, 9, "dome")
    for i in range(SPINES):  # sockets the spines grow from
        glow(c, "ellipse", box(*pol(C, C, 16.5, 90 + i * 360 / SPINES), 1.4), "acid")
    c.add("ellipse", box(C, C, 10.5), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, C, 7), "acid")
    return c


def spine():
    c = hs.Canvas(40, 40)
    c.add("poly", [(14, 4), (26, 4), (23, 16), (19.5, 37), (16, 16)], "chitin", 5, 4, "ridge")
    c.paint("poly", [(16, 27), (19.5, 37), (23, 27)], "ivory")
    return c


def urchin_1(sc):
    lost = (0, 1, 2, 10, 11)
    p = player(sc, (150, 196))
    at = (150, 72)
    put(sc, art(urchin, lost), at)
    for i in lost:
        t = 90 + i * 30
        q = pol(*at, 84 if i else 74, t)
        put(sc, art(spine), q, 90 - t)
        dashes(sc, along(pol(*at, 30, t), pol(*q, -20, t), 8), GREEN)


def urchin_2(sc):
    player(sc, (84, 192))
    at = (104, 62)
    u = put(sc, art(urchin, tuple(range(SPINES))), at)
    sc.shoot((84, 160), toward((84, 160), (103, 70)), 14, 1.6, YELLOW)
    sc.ring(at, 34, GREEN, 90)
    k = put(sc, art(in_game, "prism"), (226, 118))
    q = (194, 100)
    put(sc, art(spine), (188, 97), 62)
    dashes(sc, along((130, 72), (172, 91), 8), GREEN)
    for h in ((205, 104), (209, 107), (212, 108)):
        k.hole(h, 4, sc.rng)
    sc.sparks(q, 9, YELLOW)


def in_game(name):
    """A ship of the game, for art()."""
    class Done:
        def render(self):
            return Image.open(os.path.join(REPO, "enemies", name, "sprite.png")).convert("RGBA")
    return Done()


# --- Serpent ---------------------------------------------------------------------------------------
def segment(kind):
    """One link of the Serpent, front = bottom. kind: head, gun, tank, plate, tail."""
    c = hs.Canvas(56, 56)
    m = 27.5

    def s(left):
        return left + [(55 - x, y) for x, y in reversed(left)]
    if kind == "head":
        c.add("poly", s([(20, 6), (12, 18), (10, 32), (17, 44), (24, 52)]), "teal", 7, 9, "ridge")
        c.add("poly", [(12, 16), (3, 8), (6, 28), (12, 34)], "gold", 4, 3, "ridge", mirror=True)
        c.add("poly", [(17, 42), (15, 54), (22, 49)], "gold", 4, 3, "ridge", mirror=True)
        glow(c, "poly", [(15, 28), (21, 33), (21, 37), (16, 34)], "ember", mirror=True)
        c.groove([(m, 8), (m, 26)])
        return c
    if kind == "tail":
        c.add("poly", s([(24, 4), (20, 18), (17, 34), (22, 44)]), "teal", 6, 7, "ridge")
        c.add("poly", [(19, 20), (8, 6), (13, 32)], "gold", 4, 3, "ridge", mirror=True)
        return c
    c.add("poly", s([(20, 9), (13, 20), (14, 36), (21, 45)]), "teal", 7, 8, "ridge")
    c.add("rect", (22, 5, 33, 11), "gunmetal", 2, 2)
    c.add("poly", [(14, 20), (5, 15), (7, 27), (14, 33)], "gold", 4, 3, "ridge", mirror=True)
    if kind == "gun":
        c.add("ellipse", box(m, 26, 8), "obsidian", 1, 1, "flat", solid=False)
        c.add("ellipse", box(m, 26, 6.5), "gunmetal", 4, 4, "dome", solid=False)
        c.add("line", [(25, 26), (25, 38)], "steel", 5, 1, "flat", width=2)
        c.add("line", [(30, 26), (30, 38)], "steel", 5, 1, "flat", width=2)
    elif kind == "tank":
        c.add("ellipse", box(m, 27, 9, 11), "obsidian", -2, 1, "flat", solid=False)
        glow(c, "ellipse", box(m, 27, 7, 9), "ember")
        c.paint("line", [(18, 24), (37, 24)], "obsidian", width=2)
        c.paint("line", [(18, 31), (37, 31)], "obsidian", width=2)
    else:
        c.add("poly", s([(20, 13), (15, 22), (16, 34), (22, 41)]), "steel", 3, 3, solid=False)
        for x, y in ((21, 19), (19, 30), (24, 37)):
            c.bolt(x, y)
            c.bolt(55 - x, y)
    return c


CHAIN = ("head", "gun", "plate", "tank", "gun", "plate", "tail")


def chain(sc, pts, kinds, scale=0.8):
    """Links with their centres at pts, each pointing at the one before it (the first: away from the second)."""
    for i in reversed(range(len(kinds))):
        p, q = pts[i], pts[i - 1] if i else (2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])
        rot = math.degrees(math.atan2(q[0] - p[0], q[1] - p[1]))
        put(sc, art(segment, kinds[i]), p, rot, scale=scale)


def serpent_ship():
    class Done:
        def render(self):
            im = Image.new("RGBA", (120, 156), (0, 0, 0, 0))
            for i, k in reversed(list(enumerate(("head", "gun", "plate", "tank", "tail")))):
                im.alpha_composite(art(segment, k), (32, 100 - i * 25))
            return im
    return Done()


def wave(t):
    """The path the Serpent flies in the scenes; t in links (31 px of path) from the head, negative ahead of it."""
    x, step = 232.0, -1 if t > 0 else 1
    left = abs(t) * 31

    def y(v):
        return 86 + 38 * math.sin((v - 232) * 0.029 - 0.4)
    while left > 0:
        left -= math.hypot(1, y(x + step) - y(x))
        x += step
    return x, y(x)


def serpent_1(sc):
    player(sc, (212, 200))
    dashes(sc, [wave(-k / 6) for k in range(3, 11)], CYAN)
    chain(sc, [wave(t) for t in range(7)], CHAIN)
    for t in (0, 4):
        p = wave(t)
        for k in (28, 50):
            ang = toward(p, (212, 200))
            shot(sc, (p[0] + math.sin(ang) * (k + 10), p[1] - math.cos(ang) * (k + 10)), ang)


def serpent_2(sc):
    player(sc, (92, 200))
    front = [(262, 58), (238, 46), (212, 52)]
    chain(sc, front, CHAIN[:3])
    arrow(sc, (276, 74), (286, 92))
    sc.fireball((168, 70), 20)
    for q in ((150, 52), (186, 88), (160, 94), (188, 50)):
        sc.sparks(q, 4, ORANGE)
    rear = [(104, 118), (98, 90), (84, 66)]
    chain(sc, rear, CHAIN[4:])
    for dx in (-22, 22):  # the brackets a diving ship has
        for dy in (-22, 22):
            x, y = rear[0][0] + dx, rear[0][1] + dy
            sc.fd.line([(x, y), (x - dx / 3, y)], fill=SHOT)
            sc.fd.line([(x, y), (x, y - dy / 3)], fill=SHOT)
    dashes(sc, along((106, 144), (96, 172), 6), RED, 220)


# --- Maw -------------------------------------------------------------------------------------------
def turn(pts, about, deg):
    t = math.radians(deg)
    return [(about[0] + (x - about[0]) * math.cos(t) - (y - about[1]) * math.sin(t),
             about[1] + (x - about[0]) * math.sin(t) + (y - about[1]) * math.cos(t)) for x, y in pts]


def maw(gape=0):
    """gape: degrees each jaw is swung out."""
    c = hs.Canvas(140, 120)
    m = 69.5
    hinge = (47, 34)
    c.add("poly", [(50, 40), (89, 40), (84, 74), (m, 84), (55, 74)], "obsidian", 2, 3)  # the throat
    for k in range(3):
        c.add("ellipse", box(m, 60, 15 - k * 3), "gunmetal" if k % 2 == 0 else "obsidian", -1, 1, "flat", solid=False)
    glow(c, "ellipse", box(m, 60, 7), "ember")

    def jaw(pts):
        return turn(pts, hinge, gape)
    c.add("poly", jaw([(47, 26), (33, 38), (27, 62), (36, 88), (55, 108), (68, 112), (66, 96), (69, 84), (65, 72), (69, 60),
                       (65, 48), (68, 34)]), "crimson", 9, 9, "ridge", mirror=True)
    c.add("poly", jaw([(42, 38), (33, 60), (41, 84), (56, 101), (58, 92), (48, 78), (44, 60), (50, 42)]), "steel", 3, 3,
          solid=False, mirror=True)
    for p in jaw([(41, 50), (38, 62), (43, 77), (52, 91)]):
        c.bolt(*p, mirror=True)
    c.add("poly", [(56, 8), (40, 18), (38, 34), (52, 44), (87, 44), (101, 34), (99, 18), (83, 8)], "gunmetal", 11, 6)
    c.add("ellipse", box(47, 32, 6), "steel", 3, 3, "dome", solid=False, mirror=True)
    glow(c, "rect", (59, 9, 80, 11), "ember")
    glow(c, "rect", (56, 30, 61, 32), "red", mirror=True)
    c.groove([(m, 14), (m, 40)])
    return c


def maw_1(sc):
    player(sc, (196, 200))
    put(sc, art(maw, 0), (104, 74))
    sc.shoot((196, 168), toward((196, 168), (126, 98)), 1, 0.1, YELLOW)
    sc.sparks((130, 101), 12, WHITE)
    p = (104, 128)
    dashes(sc, along(p, (104, 230), 26), ORANGE, 90)


def maw_2(sc):
    p = player(sc, (236, 176))
    s = put(sc, art(maw, 26), (104, 70))
    x, y = 104, 70
    for w, col, al in ((26, RED, 60), (16, ORANGE, 130), (8, YELLOW, 220), (3, WHITE, 255)):
        sc.fd.rectangle((x - w / 2, y + 4, x + w / 2, PH), fill=a(col, al))
    sc.dot((x, y), 14, ORANGE, 160)
    sc.dot((x, y), 7, WHITE)
    end = (112, 62)
    ang = toward(p, end)
    q = (p[0] + math.sin(ang) * 30, p[1] - math.cos(ang) * 30)
    dashes(sc, along(q, end, 18), YELLOW, 255)
    arrow(sc, (122, 214), (150, 214))


# --- Hive ------------------------------------------------------------------------------------------
CELLS = [pol(C, C, 34, 30 + k * 60) for k in range(6)]


def wasp():
    c = hs.Canvas(30, 30)
    c.add("poly", [(13, 8), (2, 3), (1, 14), (12, 17)], "obsidian", 3, 3, "ridge")
    c.add("poly", [(16, 8), (27, 3), (28, 14), (17, 17)], "obsidian", 3, 3, "ridge")
    c.add("poly", [(14.5, 3), (10, 11), (11, 19), (14.5, 27), (18, 19), (19, 11)], "gold", 5, 4, "ridge")
    c.paint("line", [(9, 10), (20, 10)], "obsidian")
    c.paint("line", [(9, 14), (20, 14)], "obsidian")
    glow(c, "ellipse", box(14.5, 20, 1.5), "magenta")
    return c


def hive(empty=(), gone=()):
    c = hs.Canvas()
    for i, (x, y) in enumerate(CELLS):
        if i in gone:
            continue
        c.add("poly", hexagon(x, y, 19.5, 30), "gold", 5, 3)
        c.add("poly", hexagon(x, y, 14.5, 30), "obsidian", -4, 2, solid=False)
        if i not in empty:
            glow(c, "ellipse", box(x, y, 2), "magenta")
    c.add("poly", hexagon(C, C, 20, 30), "gunmetal", 8, 5)
    c.add("ellipse", box(C, C, 11), "obsidian", -2, 1, "flat", solid=False)
    c.add("ellipse", box(C, C, 9.5), "redglass", 6, 6, "dome", solid=False)

    class Done:
        def render(self):
            im = c.render()
            w = art(wasp)
            for i, (x, y) in enumerate(CELLS):  # the wasps sitting in their cells
                if i not in empty and i not in gone:
                    im.alpha_composite(w.crop((3, 1, 27, 28)), (round(x - 12), round(y - 13)))
            return im
    return Done()


def hive_1(sc):
    p = player(sc, (150, 200))
    at = (150, 66)
    put(sc, art(hive, (0, 1, 2)), at)
    for i, q in ((0, (244, 108)), (2, (58, 108)), (1, (176, 146))):
        ang = toward(q, p)
        put(sc, art(wasp), q, 180 - math.degrees(ang))
        s = (at[0] + CELLS[i][0] - C, at[1] + CELLS[i][1] - C)
        dashes(sc, along(s, q, 10)[2:9], YELLOW, 130)
    shot(sc, (218, 134), toward((244, 108), p))
    shot(sc, (84, 134), toward((58, 108), p))


def hive_2(sc):
    player(sc, (150, 200))
    at = (150, 72)
    h = put(sc, art(hive, (3,), (1,)), at)
    hit = (at[0] + CELLS[0][0] - C, at[1] + CELLS[0][1] - C)
    b = (at[0], at[1] + 36)
    for k in range(9):
        h.hole((b[0] + sc.rng.uniform(-13, 13), b[1] - 17 + sc.rng.uniform(-3, 3)), 3, sc.rng)
    sc.fireball(b, 17)
    for k in range(7):
        sc.sparks((b[0] + sc.rng.uniform(-24, 24), b[1] + sc.rng.uniform(0, 26)), 3, ORANGE)
    sc.shoot((150, 168), 0.0, 1, 0.1, YELLOW, rng_len=44)
    sc.ring(hit, 17, SHOT, 140)


# --- Mender ----------------------------------------------------------------------------------------
def mender():
    c = hs.Canvas()
    c.add("line", [(48, 46), (22, 40)], "gunmetal", 4, 2, width=7, mirror=True)  # upper arm
    c.add("line", [(22, 40), (14, 72)], "gunmetal", 4, 2, width=6, mirror=True)  # forearm
    c.add("ellipse", box(22, 40, 6), "steel", 5, 4, "dome", mirror=True)
    c.add("poly", [(14, 68), (5, 78), (8, 94), (12, 82)], "ivory", 5, 3, "ridge", mirror=True)  # pincers
    c.add("poly", [(14, 68), (24, 78), (22, 94), (17, 82)], "ivory", 5, 3, "ridge", mirror=True)
    glow(c, "ellipse", box(14.5, 74, 2.5), "plasma", mirror=True)
    c.add("poly", sym([(50, 12), (40, 24), (38, 56), (46, 78), (54, 88)]), "ivory", 8, 9)
    c.add("poly", sym([(54, 20), (48, 30), (48, 50), (54, 58)]), "gunmetal", 2, 2, solid=False)
    for y in (28, 36, 44):
        c.groove([(50, y), (69, y)])
    glow(c, "rect", (51, 13, 68, 15), "plasma")
    c.add("ellipse", box(C, 70, 9.5, 8.5), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(C, 70, 8, 7), "glass", 6, 5, "dome", solid=False)
    glow(c, "line", [(43, 30), (42, 54)], "plasma", mirror=True, width=2)
    return c


def beam(sc, p, q):
    """The repair beam: a cyan line with plus signs running along it."""
    sc.glow_line(p, q, CYAN, 3, 80)
    sc.glow_line(p, q, WHITE, 1, 170)
    for k in (0.3, 0.6, 0.85):
        x, y = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k
        sc.fd.line([(x - 3, y), (x + 3, y)], fill=GREEN)
        sc.fd.line([(x, y - 3), (x, y + 3)], fill=GREEN)


def mender_1(sc):
    player(sc, (212, 200))
    k = put(sc, art(in_game, "kite"), (212, 96))
    for h in ((174, 78), (180, 84), (186, 92), (178, 74), (190, 100)):
        k.hole(h, 6, sc.rng)
    sc.rng.seed(4)
    for _ in range(26):  # pixels growing back
        q = (sc.rng.uniform(172, 192), sc.rng.uniform(72, 104))
        sc.fd.point(q, fill=WHITE)
        sc.dot(q, 1, GREEN, 200)
    put(sc, art(mender), (74, 66))
    beam(sc, (119, 82), (178, 86))
    sc.ring((182, 88), 17, GREEN, 120)


def mender_2(sc):
    player(sc, (110, 200))
    m = put(sc, art(mender), (190, 66))
    im = art(in_game, "kite")
    wing = im.crop((76, 0, 120, 60))
    put(sc, wing, (146, 108), 20)
    beam(sc, (145, 84), (146, 98))
    k = put(sc, im, (58, 66))
    for y in range(-40, 20, 5):  # its right wing is gone
        for x in range(82, 122, 5):
            k.hole((x + (y + 40) // 8, 46 + y), 4, sc.rng)
    dashes(sc, along((124, 104), (84, 86), 10), GREEN)
    sc.shoot((110, 168), toward((110, 168), (212, 46)), 0, 1, YELLOW, rng_len=0)
    sc.shoot((118, 172), toward((118, 172), (189, 80)), 6, 1.6, YELLOW)


# --- sheets ----------------------------------------------------------------------------------------
# name, colour, role, how to beat it, the ship's picture, labels [(text, point on the sprite)], two scenes [(fn, title, l1, l2)]
IDEAS = [
    ("URCHIN", GREEN, "ITS SPINES ARE ITS AMMO", "MAKE IT SHOOT, THEN HIT THE BARE HUB",
     (urchin,), [("SPINE: 12 PARTS", (94, 39)), ("REGROWS IN 6 S", (76, 58)), ("EYE: CRITICAL", (60, 60))],
     [(urchin_1, "VOLLEY", "FLINGS THE SPINES FACING YOU. EACH IS A", "REAL PIECE OF IT AND CUTS A DEEP HOLE."),
      (urchin_2, "BARE", "WITH ALL SPINES GONE THE EYE IS OPEN.", "SPINES HOLE OTHER ENEMIES TOO.")]),
    ("SERPENT", CYAN, "A CHAIN OF LINKS, EACH ITS OWN BODY", "CUT IT AT A TANK, THEN FINISH THE HEAD",
     (serpent_ship,), [("TAIL", (60, 22)), ("TANK LINK", (62, 52)), ("PLATED LINK", (66, 78)), ("GUN LINK", (60, 102)),
                       ("HEAD: CRITICAL", (66, 134))],
     [(serpent_1, "WEAVE", "EVERY LINK FOLLOWS THE HEAD'S PATH,", "SO THE WHOLE BODY WINDS PAST YOU."),
      (serpent_2, "CUT", "BLOW A LINK AND IT BREAKS IN TWO: THE", "FRONT FLIES ON, THE REAR DIVES AT YOU.")]),
    ("MAW", ORANGE, "ARMORED UNTIL IT OPENS TO FIRE A BEAM", "GET OUT OF ITS LINE, SHOOT DOWN THE THROAT",
     (maw, 26), [("HINGE: CUT A JAW", (92, 32)), ("THROAT: TANK", (69, 60)), ("JAW: PLATED", (110, 58))],
     [(maw_1, "SHUT", "JAWS CLOSED, ROUNDS GLANCE OFF. A THIN", "LINE SHOWS WHERE THE BEAM WILL GO."),
      (maw_2, "OPEN", "THE BEAM BURNS FOR 1.5 S AND SWEEPS", "SLOWLY. THE THROAT IS OPEN MEANWHILE.")]),
    ("HIVE", YELLOW, "SLOW CARRIER, SIX WASPS IN SIX CELLS", "HIT THE FULL CELLS BEFORE THEY LAUNCH",
     (hive,), [("CELL: LIFT, WASP", (89, 42)), ("CORE: CRITICAL", (60, 60)), ("WASP: 1 GUN", (89, 78))],
     [(hive_1, "SWARM", "SENDS OUT ONE WASP AT A TIME: SMALL,", "QUICK, ONE GUN, GONE IN A FEW HITS."),
      (hive_2, "BURST", "A WASP HIT IN ITS CELL BLOWS THE CELL OFF.", "AN EMPTY CELL IS ONLY HULL.")]),
    ("MENDER", hexc("7ae4ff"), "UNARMED, GROWS LOST PIXELS BACK ON ITS FRIENDS", "SHOOT IT FIRST, OR CUT ITS ARMS OFF",
     (mender,), [("DRIVE", (66, 14)), ("ELBOW: THIN JOINT", (97, 40)), ("COCKPIT: CRITICAL", (62, 70)),
                 ("CLAW: MENDS", (105, 76))],
     [(mender_1, "MEND", "ITS BEAM REGROWS THE NEAREST DAMAGED SHIP,", "PIXEL BY PIXEL, GUNS AND WINGS INCLUDED."),
      (mender_2, "SALVAGE", "CATCHES TORN-OFF PARTS BEFORE THEY FALL", "AND BRINGS THEM BACK TO THEIR SHIP.")]),
]


def plan(img, labels, col):
    """The ship 3 px to a pixel with its parts named (final size, 2x a scene panel)."""
    im = Image.new("RGBA", (PW * 2, PH * 2), hexc("141826"))
    d = ImageDraw.Draw(im)
    for x in range(0, PW * 2, 40):
        d.line([(x, 0), (x, PH * 2)], fill=hexc("1b2032"))
    for y in range(0, PH * 2, 40):
        d.line([(0, y), (PW * 2, y)], fill=hexc("1b2032"))
    k = 3 if img.height <= 140 else 2.75
    s = img.resize((round(img.width * k), round(img.height * k)), Image.NEAREST)
    ox, oy = (0 if img.width <= 120 else -30) + 4, (PH * 2 - s.height) // 2
    im.alpha_composite(s, (max(ox, 0), oy), (max(-ox, 0), 0))
    n = len(labels)
    for i, (t, (x, y)) in enumerate(sorted(labels, key=lambda q: q[1][1])):
        p = (ox + x * k, oy + y * k)
        ly = PH * 2 * (i + 1) // (n + 1)
        lx = PW * 2 - 12 * len(t) - 8
        end = 388
        d.line([p, (end - 14, ly), (min(end, lx) - 4, ly)], fill=BLACK, width=6)
        d.line([p, (end - 14, ly), (min(end, lx) - 4, ly)], fill=col, width=2)
        d.rectangle((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), fill=BLACK)
        d.rectangle((p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2), fill=WHITE)
        text(d, min(end, lx), ly - 7, t, WHITE, 2)
    return im


def sheet(i, idea):
    name, col, role, beat, ship, labels, scenes = idea
    M, HEAD, CAP = 12, 84, 84
    W, H = M + 3 * (PW * 2 + M), HEAD + PH * 2 + CAP
    im = Image.new("RGBA", (W, H), INK)
    d = ImageDraw.Draw(im)
    x = big(d, M, 16, name, col, 5) + M + 24
    text(d, x, 20, role, WHITE, 2)
    text(d, x, 44, "BEAT IT: " + beat, MIST, 2)
    panels = [(plan(art(*ship), labels, col), "THE SHIP", "", "")]
    for k, (fn, *cap) in enumerate(scenes):
        sc = Scene(i * 2 + k)
        fn(sc)
        r = sc.render()
        panels.append((r.resize((PW * 2, PH * 2), Image.NEAREST), *cap))
    for k, (p, title, l1, l2) in enumerate(panels):
        px = M + k * (PW * 2 + M)
        im.alpha_composite(p, (px, HEAD))
        d.rectangle((px - 2, HEAD - 2, px + PW * 2 + 1, HEAD + PH * 2 + 1), outline=SLATE, width=2)
        y = HEAD + PH * 2 + 8
        big(d, px + 4, y, title, col, 2)
        text(d, px + 4, y + 28, l1, MIST, 2)
        text(d, px + 4, y + 48, l2, MIST, 2)
    return im


if __name__ == "__main__":
    for n, idea in enumerate(IDEAS):
        if not sys.argv[1:] or idea[0].lower() in sys.argv[1:]:
            random.seed(n)
            sheet(n, idea).save(os.path.join(OUT, "enemy_%s.png" % idea[0].lower()))
