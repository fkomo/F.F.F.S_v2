"""Concept sheets for new enemies: three cargo ships, six alien fighters, three shield bearers (sketches only).
run: python tools/enemy_sketches.py -> docs/todo/sketches/enemies_{cargo,fighters,bearers}.png
Real sprites in the hard-surface style with working part masks: a picked one moves to gen_ships.py.
Front = bottom. Every design is checked: in one piece along its joints, plates within the 35 % cap."""
import colorsys
import os
from multiprocessing import Pool

from PIL import Image, ImageDraw

import hs
from gen_ships import C, ROOT, W, arc_poly, box, plate, pol, sym, turret
from weapon_sketches import CYAN, GREEN, MIST, WHITE, YELLOW, a, big, ground, hexc, text

OUT = os.path.join(ROOT, "docs", "todo", "sketches")


# --- helpers -------------------------------------------------------------------------------------
def glow(c, kind, g, mat, mirror=False, width=1):
    c.add(kind, g, mat, 0, 1, "flat", solid=False, mirror=mirror, width=width)


def pair(c, name, **props):
    return c.part(name + "_l", **props), c.part(name + "_r", **props)


def both(c, kind, g, parts, width=1):
    c.assign(kind, g, parts[0], width=width)
    c.assign(kind, c._mirror(kind, g), parts[1], width=width)


def socket(c, x, y, r, mat):
    """Glowing ball in a dark socket with a steel collar."""
    c.add("ellipse", box(x, y, r + 4), "steel", 3, 2)
    c.add("ellipse", box(x, y, r + 1.5), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(x, y, r), mat)


# --- cargo: no guns ------------------------------------------------------------------------------
def mule():
    c = hs.Canvas(W, 150)
    c.part("spine")
    eng = pair(c, "engine", parent="spine", lift=.5, thrust=.5)
    cab = c.part("cab", parent="spine", critical=.5)
    pods = [c.part("pod_%d" % i, parent="spine") for i in range(4)]
    c.add("poly", [(54, 10), (28, 14), (22, 22), (54, 30)], "gunmetal", 3, 3, mirror=True)
    c.add("ellipse", box(30, 20, 8, 15), "steel", 4, 4, "dome", mirror=True)
    glow(c, "rect", box(30, 6.5, 4, 1.5), "ember", mirror=True)
    for y in (52, 92):  # thin clamps: the place to cut
        c.add("rect", (42, y - 4, 54, y + 4), "gunmetal", 2, 2, mirror=True)
    c.add("rect", (51, 8, 68, 126), "gunmetal", 5, 4)
    for y in range(18, 116, 9):
        c.groove([(53, y), (66, y)])
    c.add("poly", sym([(50, 112), (44, 120), (46, 134), (53, 143)]), "ivory", 5, 5)
    c.add("poly", sym([(52, 128), (50, 133), (55, 139)]), "glass", 2, 2, solid=False)
    for i, (x, y, mat) in enumerate([(28, 52, "crimson"), (91, 52, "teal"), (28, 92, "gold"), (91, 92, "crimson")]):
        c.add("rect", box(x, y, 15, 17), mat, 5, 2)
        for k in range(-10, 11, 5):
            c.groove([(x + k, y - 13), (x + k, y + 13)])
        c.assign("rect", box(x, y, 15.5, 17.5), pods[i])
    both(c, "rect", (0, 0, 49, 36), eng)
    c.assign("rect", (40, 118, 79, 149), cab)
    plate(c, "pod_lip", "rect", (12, 103, 44, 110), mirror=True)
    plate(c, "spine_plate", "rect", (55, 58, 64, 86))
    plate(c, "cowl", "rect", (20, 24, 40, 36), mirror=True)
    return c, []


def barge():
    c = hs.Canvas(W, 130)
    c.part("deck")
    side = pair(c, "sponson", parent="deck", lift=.5, thrust=.5)
    bridge = c.part("bridge", parent="deck", critical=.5)
    crates = [c.part("crate_%d" % i, parent="deck") for i in range(5)]
    c.add("rect", (6, 18, 24, 96), "steel", 4, 5, mirror=True)
    glow(c, "rect", (10, 19, 20, 21), "ember", mirror=True)
    c.add("poly", sym([(22, 10), (22, 108), (34, 122)]), "ivory", 5, 4)
    c.add("rect", (29, 18, 90, 104), "gunmetal", -3, 1, "flat", solid=False)
    slots = [(44, 32), (75, 32), (44, 60), (75, 60), (44, 88)]
    for (x, y), mat, p in zip(slots, ("gold", "teal", "crimson", "gold", "teal"), crates):
        c.add("rect", box(x, y, 12, 11), mat, 5, 2, solid=False)
        c.groove([(x - 11, y), (x + 11, y)])
        c.groove([(x, y - 10), (x, y + 10)])
        c.assign("rect", box(x, y, 12.5, 11.5), p)
    c.add("rect", box(75, 89, 11, 12), "ivory", 6, 4, solid=False)  # the bridge takes the sixth slot
    c.add("rect", box(75, 95, 8, 3), "glass", 2, 1, solid=False)
    for y in range(30, 96, 11):
        c.groove([(7, y), (22, y)], mirror=True)
    both(c, "rect", (0, 14, 23, 100), side)
    c.assign("rect", box(75, 89, 11.5, 12.5), bridge)
    plate(c, "bow", "poly", sym([(24, 109), (24, 112), (34, 124)]), margin=2)
    plate(c, "flank", "rect", (5, 44, 13, 98), mirror=True)
    return c, []


def tanker():
    c = hs.Canvas(W, 156)
    c.part("frame")
    eng = pair(c, "engine", parent="frame", lift=.5, thrust=.5)
    cab = c.part("cab", parent="frame", critical=.5)
    cells = [c.part("tank_%d" % i, parent="frame", explosive=16) for i in range(3)]
    c.add("poly", [(40, 14), (14, 20), (10, 34), (40, 42)], "gunmetal", 3, 3, mirror=True)
    c.add("ellipse", box(18, 27, 8, 17), "steel", 4, 4, "dome", mirror=True)
    glow(c, "rect", box(18, 11.5, 4, 1.5), "ember", mirror=True)
    c.add("poly", sym([(38, 10), (34, 16), (34, 122), (44, 134)]), "gunmetal", 4, 4)
    for i, y in enumerate((33, 70, 107)):
        c.add("ellipse", box(C, y, 18), "obsidian", -2, 1, "flat", solid=False)
        c.add("ellipse", box(C, y, 16), "gold", 8, 12, "dome", solid=False)
        c.add("rect", box(C, y, 16, 1.5), "crimson", 1, 1, "flat", solid=False)
        glow(c, "ellipse", box(C, y, 2.5), "ember")
        c.assign("ellipse", box(C, y, 16.5), cells[i])
    for y in (51.5, 88.5):
        c.add("rect", box(C, y, 25, 2.5), "steel", 3, 2, solid=False)
    c.add("poly", sym([(46, 128), (44, 136), (50, 148)]), "ivory", 5, 5)
    c.add("rect", box(C, 141, 7, 3), "glass", 2, 2, solid=False)
    both(c, "rect", (0, 0, 33, 48), eng)
    c.assign("rect", (40, 133, 79, 155), cab)
    plate(c, "rail", "rect", (33, 50, 40, 124), mirror=True)
    plate(c, "cowl", "rect", (8, 33, 28, 46), mirror=True)
    return c, []


# --- fighters: alien machines ---------------------------------------------------------------------
def rift():
    c = hs.Canvas()
    c.part("heart")
    bl = pair(c, "blade", parent="heart", lift=.5, thrust=.5)
    eye = c.part("eye", parent="heart", critical=.4)
    blade = [(55, 10), (42, 18), (27, 44), (22, 72), (34, 66), (42, 92), (54, 112), (54, 70), (48, 52), (54, 34)]
    c.add("poly", blade, "teal", 5, 7, "ridge", mirror=True)
    c.groove([(50, 18), (34, 46), (30, 64)], mirror=True)
    glow(c, "line", [(48, 60), (49, 80), (53, 100)], "acid", mirror=True, width=2)
    glow(c, "rect", (48, 15, 50, 20), "acid", mirror=True)
    c.add("poly", [(C, 34), (44, 52), (C, 70), (75, 52)], "obsidian", 4, 6, "ridge")
    c.add("ellipse", box(C, 52, 7), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, 52, 5), "acid")
    both(c, "rect", (0, 0, 47, 119), bl)
    both(c, "rect", (46, 0, 56, 37), bl)
    both(c, "rect", (46, 67, 56, 119), bl)
    c.assign("ellipse", box(C, 52, 6), eye)
    plate(c, "edge", "poly", [(24, 36), (40, 48), (32, 68), (18, 76)], mirror=True)
    return c, [(53, 109), (66, 109), (24, 69), (95, 69)]


def eclipse():
    c = hs.Canvas()
    c.part("spindle")
    ring = pair(c, "ring", parent="spindle", lift=.5, thrust=.5)
    gem = c.part("gem", parent="spindle", critical=.5)
    drive = c.part("drive", parent="spindle", explosive=8)
    for s in (0, 1):
        g = arc_poly(27, 40, 100, 260, cy=54, n=24)
        c.add("poly", g if not s else c._mirror("poly", g), "ivory", 5, 4)
    for k in range(5):
        ang = 120 + k * 30
        c.groove([pol(C, 54, 28, ang), pol(C, 54, 39, ang)], mirror=True)
        glow(c, "ellipse", box(*pol(C, 54, 33.5, ang + 15), 1.5), "ember", mirror=True)
    c.add("poly", [(24, 48), (12, 54), (15, 74), (24, 62)], "gold", 3, 3, "ridge", mirror=True)
    c.add("poly", sym([(58, 4), (52, 16), (54, 34), (49, 54), (54, 76), (52, 92), (58, 116)]), "gold", 5, 7, "ridge")
    c.add("ellipse", box(C, 54, 6, 9), "redglass", 4, 4, "dome", solid=False)
    glow(c, "poly", [(C, 12), (56, 20), (C, 29), (63, 20)], "ember")
    both(c, "rect", (0, 0, 49, 119), ring)
    c.assign("ellipse", box(C, 54, 6.5, 9.5), gem)
    c.assign("rect", box(C, 20, 4.5, 9), drive)
    plate(c, "brow", "poly", arc_poly(25, 42, 122, 160, cy=54), mirror=True)
    return c, [(15, 72), (104, 72), (58, 112), (61, 112)]


def prism():
    c = hs.Canvas()
    c.part("crystal")
    top = pair(c, "shard_rear", parent="crystal", thrust=.5, lift=.2)
    low = pair(c, "shard_front", parent="crystal", lift=.3)
    heart = c.part("heart", parent="crystal", explosive=9)
    for y0, y1 in (((46, 38), (30, 30)), ((46, 62), (28, 72))):
        c.add("line", [y0, y1], "gunmetal", 2, 1, "flat", width=5, mirror=True)
    c.add("poly", [(34, 6), (22, 26), (30, 44), (40, 28)], "violet", 7, 7, "ridge", mirror=True)
    c.add("poly", [(26, 54), (16, 74), (27, 102), (36, 74)], "violet", 7, 7, "ridge", mirror=True)
    c.add("poly", sym([(C, 12), (42, 48), (C, 114)]), "violet", 12, 14, "ridge")
    c.groove([(43, 48), (76, 48)])
    c.add("poly", [(C, 38), (52, 50), (C, 66), (67, 50)], "obsidian", -2, 1, "flat", solid=False)
    glow(c, "poly", [(C, 41), (54, 50), (C, 62), (65, 50)], "magenta")
    glow(c, "ellipse", box(34, 14, 1.5, 3), "magenta", mirror=True)
    glow(c, "line", [(C, 72), (C, 98)], "magenta")
    both(c, "poly", [(34, 5), (20, 26), (30, 46), (41, 28)], top)
    both(c, "poly", [(26, 52), (14, 74), (27, 104), (37, 74)], low)
    c.assign("poly", [(C, 38), (52, 50), (C, 66), (67, 50)], heart)
    plate(c, "facet", "poly", [(14, 72), (27, 104), (28, 72)], mirror=True)
    return c, [(27, 99), (92, 99), (C, 110), (C, 106)]


def triskel():
    c = hs.Canvas()
    c.part("hub")
    arms = [c.part("arm_%d" % i, parent="hub", lift=1 / 3, thrust=1 / 3) for i in range(3)]
    eye = c.part("eye", parent="hub", critical=.5)
    guns = []
    for i, p in enumerate(arms):
        a0 = 90 + i * 120
        out = [pol(C, C, 10 + k * 4.4, a0 - 38 + k * 9) for k in range(11)]  # leading edge, hub to tip
        inn = [pol(C, C, 10 + k * 3.6, a0 + 34 + k * 2.8) for k in range(11)]
        c.add("poly", out + inn[::-1], "obsidian", 6, 7, "ridge")
        glow(c, "line", [pol(C, C, 20 + k * 4, a0 + 8 + k * 7) for k in range(7)], "ember", width=2)
        c.assign("poly", out + inn[::-1], p)
        c.assign("line", out + inn[::-1], p, width=3)
        guns += [pol(C, C, 50, a0 + 54), pol(C, C, 42, a0 + 36)]
    c.add("ellipse", box(C, C, 17), "gunmetal", 5, 4)
    for k in range(12):
        c.bolt(*pol(C, C, 14, k * 30))
    c.add("ellipse", box(C, C, 10), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, C, 7), "ember")
    c.assign("ellipse", box(C, C, 17), 1)
    c.assign("ellipse", box(C, C, 8), eye)
    for i in range(3):
        a0 = 90 + i * 120
        plate(c, "edge_%d" % i, "poly", [pol(C, C, 26 + k * 4.4, a0 - 8 + k * 9) for k in range(7)]
              + [pol(C, C, 20 + k * 4.4, a0 + 2 + k * 9) for k in range(6, -1, -1)])
    return c, guns


def monolith():
    c = hs.Canvas()
    c.part("slab")
    inner = pair(c, "wing_slab", parent="slab", lift=.5)
    outer = pair(c, "rod", parent=None, thrust=.5)
    for p, n in zip(outer, "lr"):
        c.parts[p - 1]["parent"] = "wing_slab_" + n
    core = c.part("glyph", parent="slab", critical=.5)
    for y in (44, 72):
        c.add("rect", (41, y - 3, 50, y + 3), "steel", 2, 2, mirror=True)
    c.add("rect", (20, 57, 28, 62), "steel", 2, 2, mirror=True)
    c.add("rect", (49, 12, 70, 108), "obsidian", 6, 3)
    c.add("rect", (27, 30, 41, 92), "obsidian", 5, 3, mirror=True)
    c.add("rect", (13, 42, 20, 80), "obsidian", 4, 2, mirror=True)
    glow(c, "rect", (33, 31, 35, 33), "red", mirror=True)
    glow(c, "line", [(34, 38), (34, 54), (38, 58), (38, 68), (34, 72), (34, 86)], "red", mirror=True)
    glow(c, "line", [(16, 46), (16, 76)], "red", mirror=True)
    glow(c, "rect", (55, 13, 64, 15), "red")
    glow(c, "line", [(C, 22), (C, 42)], "red", width=2)
    glow(c, "line", [(C, 78), (C, 98)], "red", width=2)
    c.add("rect", box(C, 60, 7, 12), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "rect", box(C, 60, 4, 9), "red")
    c.paint("line", [(54, 60), (65, 60)], "obsidian", width=2)
    both(c, "rect", (22, 24, 42, 96), inner)
    both(c, "rect", (10, 38, 21, 84), outer)
    c.assign("rect", box(C, 60, 6, 11), core)
    plate(c, "foot", "rect", (26, 80, 42, 94), mirror=True)
    plate(c, "prow", "rect", (48, 98, 71, 110))
    return c, [(16, 79), (103, 79), (34, 78), (85, 78)]


def skew():
    c = hs.Canvas()
    c.part("hull")
    blade = c.part("blade", parent="hull", lift=.6, thrust=.4)
    pod = c.part("pod", parent="hull", lift=.4, thrust=.6)
    eye = c.part("eye", parent="hull", critical=.5)
    cell = c.part("cell", parent="pod", explosive=9)
    c.add("line", [(64, 46), (94, 36)], "gunmetal", 3, 2, width=7)
    c.add("poly", [(56, 6), (36, 22), (25, 52), (28, 84), (44, 114), (42, 84), (50, 62), (50, 34)], "crimson", 6, 8, "ridge")
    c.add("poly", [(48, 28), (66, 30), (74, 46), (68, 62), (46, 68)], "obsidian", 5, 5)
    c.add("poly", [(92, 14), (82, 30), (86, 56), (96, 70), (102, 44)], "crimson", 5, 6, "ridge")
    c.add("ellipse", box(60, 46, 8), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(60, 46, 5.5), "magenta")
    glow(c, "line", [(44, 24), (34, 50), (36, 84)], "magenta", width=2)
    glow(c, "ellipse", box(92, 36, 3, 6), "magenta")
    glow(c, "line", [(91, 19), (90, 24)], "magenta", width=2)
    c.assign("poly", [(60, 0), (20, 20), (20, 110), (46, 119), (47, 60), (47, 30)], blade)
    c.assign("rect", (80, 8, 110, 76), pod)
    c.assign("ellipse", box(60, 46, 6.5), eye)
    c.assign("ellipse", box(92, 36, 4, 7), cell)
    plate(c, "edge", "poly", [(22, 54), (31, 52), (33, 84), (44, 116), (26, 88)])
    return c, [(43, 110), (41, 100), (96, 66), (94, 62)]


# --- shield bearers: cyan orb = the emitter ---------------------------------------------------------
def aegis():
    c = hs.Canvas()
    c.part("body")
    eng = pair(c, "engine", parent="body", thrust=.5, lift=.2)
    wall = pair(c, "wall", parent="body", lift=.3)
    orb = c.part("emitter", parent="body")
    guns = []
    c.add("poly", [(46, 40), (46, 56), (20, 80), (12, 68)], "gunmetal", 3, 3, mirror=True)
    g = arc_poly(47, 64, 96, 154, cy=46, n=20)
    c.add("poly", g, "steel", 6, 4, mirror=True)
    for k in (110, 125, 140):
        c.groove([pol(C, 46, 48, k), pol(C, 46, 63, k)], mirror=True)
    c.add("ellipse", box(34, 34, 9, 16), "steel", 4, 4, "dome", mirror=True)
    glow(c, "rect", box(34, 19.5, 4, 1.5), "ember", mirror=True)
    c.add("poly", [pol(C, 48, 27, 22.5 + k * 45) for k in range(8)], "gunmetal", 5, 5)
    c.add("rect", (53, 66, 66, 84), "gunmetal", 3, 3)
    socket(c, C, 46, 11, "plasma")
    turret(c, C, 74, 4, "steel", guns, length=10)
    tur = c.part("turret", parent="body")
    both(c, "poly", arc_poly(46, 66, 90, 158, cy=46, n=20), wall)
    both(c, "rect", (22, 14, 36, 52), eng)
    c.assign("ellipse", box(C, 46, 12), orb)
    c.assign("rect", (54, 69, 65, 86), tur)
    plate(c, "wall_plate", "poly", arc_poly(53, 66, 93, 156, cy=46, n=20), armor=6, mirror=True)
    return c, guns


def lantern():
    c = hs.Canvas()
    c.part("yoke")
    arms = pair(c, "arm", parent="yoke", lift=.5, thrust=.2)
    drive = c.part("drive", parent="yoke", thrust=.6)
    orb = c.part("emitter", parent="yoke")
    for s in (0, 1):
        g = arc_poly(33, 49, 107, 250, cy=60, n=24)
        c.add("poly", g if not s else c._mirror("poly", g), "gunmetal", 6, 5)
    for k in range(120, 240, 20):
        c.groove([pol(C, 60, 34, k), pol(C, 60, 48, k)], mirror=True)
    c.add("rect", (55, 28, 64, 46), "gunmetal", 3, 2)
    c.add("poly", sym([(46, 8), (36, 16), (38, 30), (50, 38)]), "steel", 6, 6)
    glow(c, "rect", (50, 9, 69, 11), "ember")
    for x in (46, 52):
        c.groove([(x, 16), (x, 32)], mirror=True)
    socket(c, C, 60, 14, "plasma")
    c.add("poly", [pol(C, 60, 47, 108), pol(C, 60, 35, 108), pol(C, 60, 32, 100)], "crimson", 2, 2, mirror=True)
    both(c, "poly", arc_poly(30, 52, 92, 238, cy=60, n=24), arms)
    c.assign("rect", (46, 6, 73, 15), drive)
    c.assign("ellipse", box(C, 60, 18.5), orb)
    plate(c, "cage", "poly", arc_poly(41, 52, 112, 214, cy=60, n=24), armor=6, mirror=True)
    return c, [pol(C, 60, 44, 108), pol(C, 60, 44, 72)]


def gemini():
    c = hs.Canvas()
    c.part("bridge")
    tow = pair(c, "tower", parent="bridge", lift=.5, thrust=.5)
    orbs = c.part("emitter_l", parent="tower_l"), c.part("emitter_r", parent="tower_r")
    cab = c.part("cab", parent="bridge", critical=.5)
    c.add("rect", (40, 44, 79, 58), "gunmetal", 3, 3)
    c.add("poly", sym([(52, 28), (44, 40), (44, 66), (54, 84)]), "steel", 5, 5)
    c.add("ellipse", box(C, 70, 6, 7), "glass", 4, 4, "dome", solid=False)
    hexa = [pol(27, 56, 26, k * 60) for k in range(6)]
    c.add("poly", hexa, "steel", 6, 5, mirror=True)
    for k in range(6):
        c.groove([pol(27, 56, 15, k * 60), pol(27, 56, 25, k * 60)], mirror=True)
    for k in (0, 1):
        x = 27 if not k else W - 1 - 27
        socket(c, x, 54, 8, "plasma")
        glow(c, "rect", box(x, 35.5, 6, 1), "ember")
    c.add("rect", (25, 78, 29, 90), "gunmetal", 4, 1, "flat", mirror=True)
    both(c, "rect", (0, 24, 43, 94), tow)
    both(c, "ellipse", box(27, 54, 9), orbs)
    c.assign("ellipse", box(C, 70, 6.5, 7.5), cab)
    plate(c, "skirt", "poly", [(0, 58), (10, 58), (18, 69), (36, 69), (43, 60), (43, 78), (0, 78)], armor=6, mirror=True, margin=2)
    return c, [(27, 89), (92, 89)]


# --- sheets --------------------------------------------------------------------------------------
# file -> (title, colour, [(name, design, shield bearer's field: "bow" / "bubble" / "halves", notes)])
SHEETS = {
    "enemies_cargo": ("CARGO SHIP - PICK 1", YELLOW, [
        ("A MULE", mule, None, ["FOUR PODS ON THIN CLAMPS.", "CUT A CLAMP: THE POD DROPS WHOLE.", "WEAK: GLASS CAB"]),
        ("B BARGE", barge, None, ["FLATBED. CRATES SIT IN THE HULL,", "SO YOU DIG THEM OUT ROW BY ROW.", "WEAK: OFFSET BRIDGE"]),
        ("C TANKER", tanker, None, ["THREE FUEL SPHERES IN A ROW.", "A FLYING BOMB FOR ITS ESCORT.", "WEAK: ANY SPHERE"])]),
    "enemies_fighters": ("ALIEN FIGHTER - PICK 2", GREEN, [
        ("A RIFT", rift, None, ["SPLIT HULL: TWO BLADES HELD BY", "ONE SMALL HEART. CUT A SIDE OFF.", "WEAK: GREEN EYE"]),
        ("B ECLIPSE", eclipse, None, ["DAGGER THROUGH A HOLLOW RING.", "SHOTS PASS THROUGH THE GAPS.", "WEAK: RED GEM, REAR DRIVE"]),
        ("C PRISM", prism, None, ["CRYSTAL WITH FOUR SHARDS ON", "THIN LINKS. SHARDS SNAP OFF.", "WEAK: HEART, EXPLODES"]),
        ("D TRISKEL", triskel, None, ["NO NOSE: SPINS AS IT FLIES.", "LOSE AN ARM AND IT WOBBLES.", "WEAK: CENTRE EYE"]),
        ("E MONOLITH", monolith, None, ["FIVE SLABS, ALMOST NOT JOINED.", "RODS GO WITH THEIR SLAB.", "WEAK: CENTRE GLYPH"]),
        ("F SKEW", skew, None, ["LOPSIDED: BIG BLADE, SMALL POD.", "EACH SIDE LOST FLIES DIFFERENTLY.", "WEAK: EYE, POD CELL"])]),
    "enemies_bearers": ("SHIELD BEARER - PICK 1", CYAN, [
        ("A AEGIS", aegis, "bow", ["PUSHES A WALL AHEAD OF ITS GROUP.", "FIELD COVERS THE FRONT ONLY.", "WEAK: SLOT, FLANKS, REAR"]),
        ("B LANTERN", lantern, "bubble", ["BIG ORB IN AN ARMORED CAGE.", "FIELD COVERS EVERYONE AROUND IT.", "WEAK: OPEN MOUTH, ORB'S NECK"]),
        ("C GEMINI", gemini, "halves", ["TWO TOWERS, HALF A FIELD EACH.", "KILL ONE AND THAT SIDE IS OPEN.", "WEAK: BRIDGE BETWEEN THEM"])]),
}


def check(name, c, guns):
    """Same rules the game enforces at load. Returns the share of plated pixels."""
    names = [p["name"] for p in c.parts]
    parent = [names.index(p["parent"]) if p.get("parent") else -1 for p in c.parts]
    part = {(x, y): max(c.P[y][x], 1) - 1 for y in range(c.h) for x in range(c.w) if c.S[y][x]}
    assert set(part.values()) == set(range(len(names))), (name, "empty part", set(names) - {names[i] for i in part.values()})
    start = next(q for q, p in part.items() if p == 0)
    seen, stack = {start}, [start]
    while stack:
        x, y = stack.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in part and q not in seen:
                p, o = part[x, y], part[q]
                if p == o or parent[p] == o or parent[o] == p:
                    seen.add(q)
                    stack.append(q)
    lost = [q for q in part if q not in seen]
    by = {names[part[q]]: sum(part[r] == part[q] for r in lost) for q in lost}
    for x, y in lost:  # crumbs: the game cleans them away too
        c.S[y][x] = False
    plated = sum("armor" in c.parts[p] for p in part.values()) / len(part)
    assert len(lost) <= 12, (name, "loose", by, lost[:3])
    assert 0.03 < plated <= 0.35, (name, "plated", plated)
    assert all(p == 0 or "armor" not in c.parts[p] or "critical" not in c.parts[p] for p in part.values())
    for gx, gy in guns:
        assert any((round(gx) + dx, round(gy) + dy) in part for dx in (-2, 0, 2) for dy in (-2, 0, 2)), (name, "gun", gx, gy)
    return plated


def steel(c):
    """Plates about as the game restyles them at load: raised bright steel with rivets."""
    for y in range(c.h):
        for x in range(c.w):
            if c.S[y][x] and "armor" in c.parts[max(c.P[y][x], 1) - 1]:
                c.M[y][x] = "steel"
                c.H[y][x] += 2.5 + (0.9 if x % 7 == 3 and y % 7 == 3 else 0)


def mask(c, guns):
    cols = [(235, 235, 235)] + [tuple(int(v * 255) for v in colorsys.hsv_to_rgb(i * 0.381966 % 1, .7, 1))
                                for i in range(1, len(c.parts))]
    im = Image.new("RGBA", (c.w, c.h), (0, 0, 0, 0))
    for y in range(c.h):
        for x in range(c.w):
            if c.S[y][x]:
                p = max(c.P[y][x], 1) - 1
                col = cols[p]
                if "armor" in c.parts[p]:
                    col = (150, 160, 175) if (x + y) % 3 else (80, 85, 100)
                elif "explosive" in c.parts[p]:
                    col = (255, 60, 30) if (x // 2 + y // 2) % 2 else (255, 200, 40)
                im.putpixel((x, y), col + (255,))
    d = ImageDraw.Draw(im)
    for x, y in guns:
        d.rectangle(box(round(x), round(y), 1), fill=(255, 0, 0, 255))
    return im


def build(job):
    f, i = job
    name, fn = SHEETS[f][2][i][:2]
    c, guns = fn()
    plated = check(name, c, guns)
    steel(c)
    stats = "%d PARTS  %d GUNS  PLATES %d" % (len(c.parts), len(guns), round(plated * 100)) + "%"
    return c.render(), mask(c, guns), stats


def shadowed(im, spr, x, y):
    sh = Image.new("RGBA", spr.size, (0, 0, 0, 0))
    sh.paste((8, 12, 20, 120), mask=spr.getchannel("A"))
    sh = sh.resize((int(spr.width * .6), int(spr.height * .6)), Image.NEAREST)
    im.alpha_composite(sh, (x + int(spr.width * .2) + 26, y + int(spr.height * .2) + 44))
    im.alpha_composite(spr, (x, y))


def field(im, kind, cx, cy):
    """The shield it projects over two escorts."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    line, fill = a(CYAN, 230), a(CYAN, 45)
    if kind == "bow":
        g = [pol(cx, cy - 60, 150, k) for k in range(25, 156, 5)]
        d.line(g, fill=fill, width=14)
        d.line(g, fill=line, width=2)
    elif kind == "bubble":
        d.ellipse(box(cx, cy, 146, 92), fill=fill, outline=line, width=2)
    else:
        for s, e in ((92, 268), (272, 448)):
            d.chord(box(cx, cy, 146, 92), s, e, fill=fill, outline=line, width=2)
    im.alpha_composite(lay)


def sheet(f, res):
    """One card per design: the ship at 2x, its parts, its notes, then in the game at true size."""
    title, col, designs = SHEETS[f]
    CW, TOP, GAME = 310, 30, 210
    body = max(r[0].height for r in res)
    CH = 22 + body * 2 + 46 + GAME + 12
    rows = (len(designs) + 2) // 3
    im = Image.new("RGBA", (CW * 3 + 10, TOP + CH * rows), hexc("1a1c2c"))
    d = ImageDraw.Draw(im)
    big(d, 10, 8, title, col, 2)
    kite = Image.open(os.path.join(ROOT, "enemies", "kite", "sprite.png")).convert("RGBA")
    me = Image.open(os.path.join(ROOT, "player", "sprite.png")).convert("RGBA")
    for i, ((name, _, fld, notes), (spr, msk, stats)) in enumerate(zip(designs, res)):
        x, y = 10 + i % 3 * CW, TOP + i // 3 * CH
        big(d, x, y + 6, name, col)
        text(d, x + 110, y + 9, stats, MIST)
        y += 22
        d.rectangle((x, y, x + CW - 12, y + body * 2), fill=hexc("22344a"))
        im.alpha_composite(spr.resize((spr.width * 2, spr.height * 2), Image.NEAREST), (x + 2, y + body - spr.height))
        small = msk.resize((msk.width // 2, msk.height // 2), Image.NEAREST)
        text(d, x + 240, y + 6, "PARTS", MIST)
        im.alpha_composite(small, (x + 238, y + 18))
        y += body * 2 + 6
        for k, t in enumerate(notes):
            text(d, x, y + k * 11, t, WHITE if k < 2 else col)
        y += 38
        game = Image.new("RGBA", (CW - 12, GAME))
        g = ground(i + 3).convert("RGBA")
        game.paste(g.resize((max(game.width, g.width), max(GAME, g.height))), (0, 0))
        cx = game.width // 2
        if fld:
            half = kite.resize((84, 84), Image.NEAREST)  # escorts drawn smaller, to fit the card
            for ex in (cx - 138, cx + 54):
                shadowed(game, half, ex, 52)
            shadowed(game, spr, cx - 60, 36)
            field(game, fld, cx, 96)
        else:
            shadowed(game, spr, cx - 134, 6)
            shadowed(game, kite, cx + 14, 2)
            shadowed(game, me, cx + 42, 134)
        im.alpha_composite(game, (x, y))
    im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    im.convert("RGB").save(os.path.join(OUT, f + ".png"))
    print("wrote", f)


if __name__ == "__main__":
    jobs = [(f, i) for f in SHEETS for i in range(len(SHEETS[f][2]))]
    with Pool(8) as pool:
        done = dict(zip(jobs, pool.map(build, jobs, chunksize=1)))
    for f in SHEETS:
        sheet(f, [done[f, i] for i in range(len(SHEETS[f][2]))])
