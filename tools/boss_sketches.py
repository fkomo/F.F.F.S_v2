"""Boss concept sheet (run: python tools/boss_sketches.py -> docs/sketches/boss_concepts.png) in the hard-surface style (tools/hs.py). 380x340 (~9x the area of a 120x120
enemy), front = bottom. Every boss carries several fuel tanks (glowing), armor plates and many guns."""
import colorsys
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import hs
from gen_ships import box, pol, arc_poly

W, H = 380, 340
C = (W - 1) / 2
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def mx(x):
    return W - 1 - x


def sym(left):
    return left + [(W - 1 - x, y) for x, y in reversed(left)]


def shrink(g, k):
    x0, y0, x1, y1 = g
    return (x0 + k, y0 + k, x1 - k, y1 - k)


class Cv(hs.Canvas):
    def __init__(self):
        super().__init__(W, H)
        self.post = []  # part assignments run after the main regions, in call order
        self.guns = []

    def finish(self):
        for kind, g, p in self.post:
            self.assign(kind, g, p)
        return self


def turret(c, x, y, r, mat, part=None, twin=True, length=16):
    c.add("ellipse", box(x, y, r + 2), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(x, y, r), mat, 4, r * 0.6, "dome", solid=False)
    for dx in ((-3, 3) if twin else (0,)):
        c.add("line", [(x + dx, y), (x + dx, y + length)], "gunmetal", 5, 1, "flat", width=3)
        c.guns.append((x + dx, y + length - 1))
    if part:
        c.post += [("ellipse", box(x, y, r + 2.5), part), ("rect", (x - 5, y, x + 5, y + length), part)]


def tank(c, x, y, rx, ry, glow, part):
    g = box(x, y, rx, ry)
    c.add("ellipse", box(x, y, rx + 2, ry + 2), "obsidian", -1.5, 1, "flat", solid=False)
    c.add("ellipse", g, glow, 1, 2, "dome", solid=False)
    for k in (-1, 1):
        c.groove([(x - rx, y + k * ry * 0.4), (x + rx, y + k * ry * 0.4)], 0.6)
    c.post.append(("ellipse", box(x, y, rx + 2, ry + 2), part))


def slab(c, kind, g, part):
    c.add(kind, g, "steel", 1.5, 2, "bevel", solid=False)
    c.post.append((kind, g, part))


# --- 1 ------------------------------------------------------------------------------------------
def dreadnought():
    """Flying battleship: armored hull, two sponsons with two tanks each, rear nacelles,
    two dorsal turrets, bridge = crew."""
    c = Cv()
    c.part("hull")
    sp = [c.part("sponson_l", parent="hull", lift=.5), c.part("sponson_r", parent="hull", lift=.5)]
    eng = [c.part("engine_%d" % i, parent="hull", thrust=.25) for i in range(4)]
    tk = [c.part("tank_%d" % i, parent=("sponson_l" if i < 2 else "sponson_r"), explosive=26) for i in range(4)]
    br = c.part("bridge", parent="hull", critical=.5)
    tu = [c.part("turret_%d" % i, parent="hull") for i in range(4)]
    pl = [c.part("bow_plate", parent="hull", armor=5), c.part("side_plate_l", parent="sponson_l", armor=5),
          c.part("side_plate_r", parent="sponson_r", armor=5)]
    spon = [(152, 92), (100, 104), (76, 136), (74, 206), (92, 232), (152, 240)]
    for i, x in enumerate((108, 140)):
        c.add("ellipse", box(x, 92, 13, 30), "gunmetal", 3.5, 5, "dome", mirror=True)
        c.add("rect", box(x, 66, 8, 3), "ember", 0, 1, "flat", solid=False, mirror=True)
    c.add("poly", spon, "steel", 3, 6, mirror=True)
    c.add("poly", sym([(C, 8), (166, 26), (156, 70), (152, 250), (164, 300), (C, 334)]), "gunmetal", 4, 9)
    for y in range(40, 300, 18):
        c.groove([(156, y), (223, y)])
    c.groove([(C, 20), (C, 250)], 0.8)
    for y in (130, 168, 206):
        c.groove([(80, y), (150, y)], mirror=True)
    c.add("ellipse", box(C, 268, 14, 20), "glass", 4, 6, "dome", solid=False)
    c.assign("poly", spon, sp[0])
    c.assign("poly", c._mirror("poly", spon), sp[1])
    for i, (x, s) in enumerate(((108, 0), (140, 0), (mx(108), 1), (mx(140), 1))):
        c.assign("ellipse", box(x, 80, 14, 20), eng[i])
    for i, (x, y) in enumerate(((112, 150), (112, 200), (mx(112), 150), (mx(112), 200))):
        tank(c, x, y, 15, 19, "acid", tk[i])
    slab(c, "poly", [(160, 284), (C, 312), (219, 284), (222, 298), (C, 330), (157, 298)], pl[0])
    slab(c, "rect", (74, 132, 84, 210), pl[1])
    slab(c, "rect", (mx(84), 132, mx(74), 210), pl[2])
    turret(c, C, 128, 13, "steel", tu[0], length=22)
    turret(c, C, 206, 13, "steel", tu[1], length=22)
    turret(c, 92, 228, 7, "gold", tu[2], twin=False)
    turret(c, mx(92), 228, 7, "gold", tu[3], twin=False)
    c.add("rect", box(C, 66, 4, 26), "red", 0, 1, "flat", solid=False)
    c.add("ellipse", box(C, 268, 15, 21), None, 0, 1, "flat", solid=False)
    c.post.append(("ellipse", box(C, 268, 15, 21), br))
    return c.finish()


# --- 2 ------------------------------------------------------------------------------------------
def citadel():
    """Ring fortress: six rim segments (lift + thrust), each carrying a tank and a turret;
    a crimson hub, command dome at the front."""
    c = Cv()
    CY = 170
    c.part("hub")
    seg = [c.part("ring_%d" % i, parent="hub", lift=1 / 6, thrust=1 / 6) for i in range(6)]
    tk = [c.part("tank_%d" % i, parent="ring_%d" % i, explosive=22) for i in range(6)]
    tu = [c.part("turret_%d" % i, parent="ring_%d" % i) for i in range(6)]
    cmd = c.part("command", parent="hub", critical=.5)
    pl = c.part("front_plate", parent="ring_1", armor=6)
    c.add("ellipse", box(C, CY, 165), "obsidian", 4, 10)
    c.add("ring", box(C, CY, 121), None, -2.5, 1, "flat", solid=False, width=4)
    c.add("ellipse", box(C, CY, 72), "crimson", 4, 14, "dome", solid=False)
    c.add("ellipse", box(C, CY, 20), "red", 1, 3, "dome", solid=False)
    for i in range(6):
        a = 60 * i
        c.add("line", [pol(C, CY, 120, a), pol(C, CY, 166, a)], None, -2, 1, "flat", solid=False, width=3)
        c.add("line", [pol(C, CY, 74, a + 30), pol(C, CY, 116, a + 30)], None, -1, 1, "flat", solid=False, width=2)
        for k in range(5):
            c.bolt(*pol(C, CY, 158, a + 6 + k * 12))
        c.assign("poly", arc_poly(122, 167, a, a + 60, C, CY), seg[i])
    for i in range(6):
        a = 60 * i + 30
        tank(c, *pol(C, CY, 143, a + 12), 13, 13, "magenta", tk[i])
    slab(c, "poly", arc_poly(150, 166, 72, 108, C, CY), pl)
    for i in range(6):
        x, y = pol(C, CY, 140, 60 * i + 14)
        turret(c, x, y, 8, "steel", tu[i], length=14)
    c.add("ellipse", box(C, CY + 95, 17, 12), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, CY + 95, 18, 13), cmd))
    return c.finish()


# --- 3 ------------------------------------------------------------------------------------------
def leviathan():
    """Ivory flying wing: six engine humps, four tanks in the wings, armored leading edges,
    red-glass cockpit at the nose."""
    c = Cv()
    c.part("spine")
    wg = [c.part("wing_l", parent="spine", lift=.5), c.part("wing_r", parent="spine", lift=.5)]
    eng = [c.part("engine_%d" % i, parent=("wing_l" if i < 3 else "wing_r"), thrust=1 / 6) for i in range(6)]
    tk = [c.part("tank_%d" % i, parent=("wing_l" if i < 2 else "wing_r"), explosive=22) for i in range(4)]
    ck = c.part("cockpit", parent="spine", critical=.5)
    tu = [c.part("turret_%d" % i, parent="spine") for i in range(1)]
    pl = [c.part("edge_l", parent="wing_l", armor=5), c.part("edge_r", parent="wing_r", armor=5)]
    c.add("poly", sym([(C, 36), (124, 70), (8, 196), (14, 210), (96, 218), (140, 252), (170, 296), (C, 312)]), "ivory", 3.5, 10)
    c.paint("poly", [(8, 196), (14, 210), (40, 213), (34, 166)], "crimson", mirror=True)
    c.add("poly", sym([(C, 44), (168, 70), (160, 250), (C, 300)]), "ivory", 2.5, 8, solid=False)
    for x, y in ((150, 96), (112, 128), (76, 158)):
        c.add("ellipse", box(x, y, 11, 22), "ivory", 3.5, 6, "dome", mirror=True)
        c.add("rect", box(x, y - 22, 7, 3), "ember", 0, 1, "flat", solid=False, mirror=True)
    for k in range(4):
        c.groove([(160 - k * 34, 80 + k * 36), (150 - k * 30, 220 + k * 2)], mirror=True)
    c.groove([(C, 50), (C, 240)])
    c.assign("rect", (0, 0, 156, H), wg[0])
    c.assign("rect", (mx(156), 0, W, H), wg[1])
    for i, (x, y) in enumerate(((150, 96), (112, 128), (76, 158), (mx(150), 96), (mx(112), 128), (mx(76), 158))):
        c.assign("ellipse", box(x, y, 12, 23), eng[i])
    for i, (x, y) in enumerate(((128, 186), (84, 194), (mx(128), 186), (mx(84), 194))):
        tank(c, x, y, 15, 10, "plasma", tk[i])
    edge = [(16, 206), (96, 214), (140, 248), (148, 242), (100, 206), (22, 198)]
    slab(c, "poly", edge, pl[0])
    slab(c, "poly", c._mirror("poly", edge), pl[1])
    c.add("ellipse", box(C, 272, 12, 18), "redglass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 272, 13, 19), ck))
    turret(c, C, 226, 12, "gold", tu[0], length=20)
    c.guns += [(16, 207), (mx(16), 207), (100, 218), (mx(100), 218)]
    return c.finish()


# --- 4 ------------------------------------------------------------------------------------------
def hive_mother():
    """Bio-mother: four membrane wings, segmented abdomen with acid sacs (tanks), head with
    a glowing brain (critical), mandible cannons; a chitin shield over the brow."""
    c = Cv()
    c.part("thorax")
    ab = c.part("abdomen", parent="thorax")
    hd = c.part("head", parent="thorax")
    wg = [c.part("wing_%d" % i, parent="thorax", lift=.25, thrust=.25) for i in range(4)]
    sac = [c.part("sac_%d" % i, parent=("abdomen" if i < 3 else "thorax"), explosive=18) for i in range(5)]
    br = c.part("brain", parent="head", critical=.5)
    md = [c.part("mandible_l", parent="head"), c.part("mandible_r", parent="head")]
    pl = c.part("brow", parent="head", armor=6)
    fw = [(162, 176), (44, 128), (12, 160), (38, 204), (150, 206)]
    hw = [(162, 140), (66, 30), (34, 46), (72, 118), (152, 166)]
    for w in (fw, hw):
        c.add("poly", w, "teal", 1.5, 3, mirror=True)
    for p in ((44, 128), (12, 160), (38, 204)):
        c.groove([(160, 188), p], 1.0, mirror=True)
    for p in ((66, 30), (34, 46), (72, 118)):
        c.groove([(160, 150), p], 1.0, mirror=True)
    c.add("ellipse", box(C, 92, 58, 80), "chitin", 4, 22, "dome")
    for y in (40, 68, 96, 124, 152):
        c.groove([(C - 58, y), (C + 58, y)], 1.4)
    c.add("ellipse", box(C, 196, 52, 44), "chitin", 4, 18, "dome")
    c.add("ellipse", box(C, 262, 40, 32), "chitin", 4, 14, "dome")
    for pts in ([(172, 284), (148, 314), (168, 334)],):
        c.add("line", pts, "chitin", 4, 2, width=10, mirror=True)
    c.assign("ellipse", box(C, 92, 59, 81), ab)
    c.assign("ellipse", box(C, 262, 41, 33), hd)
    for i, w in enumerate((fw, hw)):
        c.assign("poly", [(150, 0)] + w[1:-1] + [(150, H)] if False else w, wg[i])
        c.assign("poly", c._mirror("poly", w), wg[2 + i])
    c.assign("line", [(172, 284), (148, 314), (168, 334)], md[0], width=11)
    c.assign("line", c._mirror("line", [(172, 284), (148, 314), (168, 334)]), md[1], width=11)
    for i, (x, y, r) in enumerate(((C, 62, 17), (150, 104, 13), (mx(150), 104, 13), (152, 198, 11), (mx(152), 198, 11))):
        tank(c, x, y, r, r + 3, "acid", sac[i])
    slab(c, "poly", sym([(152, 250), (C, 236)]) + [], pl) if False else slab(
        c, "poly", [(150, 258), (C, 236), (229, 258), (224, 266), (C, 246), (155, 266)], pl)
    c.add("ellipse", box(164, 272, 8, 6), "redglass", 3, 3, "dome", solid=False, mirror=True)
    c.add("ellipse", box(C, 266, 11, 9), "magenta", 1, 3, "dome", solid=False)
    c.post.append(("ellipse", box(C, 266, 12, 10), br))
    c.guns += [(168, 333), (mx(168), 333), (14, 162), (mx(14), 162), (176, 292), (mx(176), 292)]
    return c.finish()


# --- 5 ------------------------------------------------------------------------------------------
def hexa():
    """Six-rotor heavy gunship (the Strider's big brother): each rotor is a sixth of lift and
    thrust, four tanks on the body and arms, armored front faces, chin cannon."""
    c = Cv()
    CY = 170
    c.part("body")
    rot = [c.part("rotor_%d" % i, parent="body", lift=1 / 6, thrust=1 / 6) for i in range(6)]
    tk = [c.part("tank_%d" % i, parent="body", explosive=20) for i in range(4)]
    ck = c.part("cockpit", parent="body", critical=.5)
    tu = [c.part("turret_%d" % i, parent="body") for i in range(1)]
    pl = c.part("front_plate", parent="body", armor=5)
    P = [pol(C, CY, 135, 60 * i) for i in range(6)]
    for x, y in P:
        c.add("line", [(C, CY), (x, y)], "steel", 3, 3, width=16)
    c.add("poly", [pol(C, CY, 80, 30 + 60 * k) for k in range(6)], "gunmetal", 5, 10)
    for x, y in P:
        c.add("ellipse", box(x, y, 38), "gunmetal", 3, 4)
        c.add("ellipse", box(x, y, 31), "obsidian", -2.5, 2, solid=False)
        for k in range(3):
            c.add("line", [(x, y), pol(x, y, 30, k * 120 + x)], "steel", 3.5, 1, "flat", solid=False, width=4)
        c.add("ellipse", box(x, y, 6), "gold", 4, 3, "dome", solid=False)
        for k in range(12):
            c.bolt(*pol(x, y, 35, k * 30))
    for k in range(6):
        c.groove([pol(C, CY, 30, 30 + 60 * k), pol(C, CY, 74, 30 + 60 * k)])
    for i, (x, y) in enumerate(P):
        c.assign("ellipse", box(x, y, 39), rot[i])
    for i, (r, a) in enumerate(((44, 210), (44, 330), (100, 0), (100, 180))):
        x, y = pol(C, CY, r, a)
        tank(c, x, y, 13, 10, "acid", tk[i])
    band = [pol(C, CY, 80, 30), pol(C, CY, 80, 90), pol(C, CY, 80, 150), pol(C, CY, 68, 150), pol(C, CY, 68, 90), pol(C, CY, 68, 30)]
    slab(c, "poly", band, pl)
    c.add("ellipse", box(C, CY + 40, 16, 12), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, CY + 40, 17, 13), ck))
    turret(c, C, CY + 72, 10, "gold", tu[0], length=20)
    c.guns += [(P[1][0], P[1][1] + 37), (P[2][0], P[2][1] + 37), (P[0][0] + 37, P[0][1]), (P[3][0] - 37, P[3][1])]
    return c.finish()


# --- 6 ------------------------------------------------------------------------------------------
def catamaran():
    """Twin-hull carrier: two long teal hulls (lift + thrust) with three tanks each, joined by
    a deck with the bridge and a heavy main gun; armored bows."""
    c = Cv()
    c.part("deck")
    hl = [c.part("hull_l", parent="deck", lift=.5, thrust=.5), c.part("hull_r", parent="deck", lift=.5, thrust=.5)]
    tk = [c.part("tank_%d" % i, parent=("hull_l" if i < 3 else "hull_r"), explosive=20) for i in range(6)]
    br = c.part("bridge", parent="deck", critical=.5)
    tu = [c.part("turret_%d" % i, parent=("deck" if i == 0 else "hull_l" if i == 1 else "hull_r")) for i in range(3)]
    pl = [c.part("bow_l", parent="hull_l", armor=5), c.part("bow_r", parent="hull_r", armor=5)]
    hull = [(118, 12), (96, 40), (88, 120), (90, 260), (104, 314), (118, 334), (132, 314), (146, 260), (148, 120), (140, 40)]
    c.add("rect", (140, 110, 239, 248), "steel", 3, 5)
    c.add("poly", hull, "teal", 4, 9, mirror=True)
    for y in range(50, 300, 22):
        c.groove([(92, y), (144, y)], mirror=True)
    for x in range(150, 232, 16):
        c.groove([(x, 114), (x, 244)], 0.8)
    c.add("rect", box(118, 16, 10, 4), "ember", 0, 1, "flat", solid=False, mirror=True)
    c.add("ellipse", box(C, 176, 28, 34), "gunmetal", 4, 10, "dome", solid=False)
    c.assign("poly", hull, hl[0])
    c.assign("poly", c._mirror("poly", hull), hl[1])
    for i, (x, y) in enumerate([(118, y) for y in (80, 150, 220)] + [(mx(118), y) for y in (80, 150, 220)]):
        tank(c, x, y, 13, 20, "plasma", tk[i])
    bow = [(94, 280), (104, 314), (118, 334), (132, 314), (142, 280), (136, 278), (118, 316), (100, 278)]
    slab(c, "poly", bow, pl[0])
    slab(c, "poly", c._mirror("poly", bow), pl[1])
    c.add("ellipse", box(C, 186, 12, 14), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, 186, 13, 15), br))
    turret(c, C, 232, 15, "gold", tu[0], length=26)
    turret(c, 118, 262, 9, "steel", tu[1])
    turret(c, mx(118), 262, 9, "steel", tu[2])
    return c.finish()


# --- 7 ------------------------------------------------------------------------------------------
def mantis():
    """Violet insect-mech: four blade wings, two scythe arms with cannons at the tips (armored
    blades), tanks in the abdomen and shoulders, glowing eyes (critical)."""
    c = Cv()
    c.part("thorax")
    ab = c.part("abdomen", parent="thorax")
    wg = [c.part("wing_%d" % i, parent="thorax", lift=.25, thrust=.25) for i in range(4)]
    arm = [c.part("arm_l", parent="thorax"), c.part("arm_r", parent="thorax")]
    tk = [c.part("tank_%d" % i, parent=("abdomen" if i < 2 else "thorax"), explosive=18) for i in range(4)]
    hd = c.part("head", parent="thorax", critical=.5)
    pl = [c.part("blade_l", parent="arm_l", armor=5), c.part("blade_r", parent="arm_r", armor=5)]
    w1 = [(166, 116), (40, 36), (28, 52), (150, 140)]
    w2 = [(164, 150), (24, 128), (22, 146), (156, 168)]
    for w in (w1, w2):
        c.add("poly", w, "violet", 2, 3, mirror=True)
        c.paint("poly", [w[1], w[2], (w[2][0] + 20, w[2][1] + 4), (w[1][0] + 20, w[1][1] + 4)], "crimson", mirror=True)
    up, fore = [(166, 170), (96, 196)], [(96, 196), (104, 262), (130, 322)]
    c.add("line", up, "violet", 4, 4, width=16, mirror=True)
    c.add("line", fore, "violet", 4, 3, width=12, mirror=True)
    c.add("ellipse", box(C, 62, 30, 58), "violet", 4, 12, "dome")
    for y in (30, 50, 70, 90):
        c.groove([(C - 30, y), (C + 30, y)], 1.2)
    c.add("poly", sym([(C, 96), (170, 104), (158, 150), (162, 210), (C, 238)]), "violet", 4, 8)
    c.add("poly", sym([(C, 226), (166, 236), (160, 262), (176, 282), (C, 302)]), "violet", 4, 8)
    c.assign("ellipse", box(C, 62, 31, 59), ab)
    for i, w in enumerate((w1, w2)):
        c.assign("poly", w, wg[i])
        c.assign("poly", c._mirror("poly", w), wg[2 + i])
    for s in (0, 1):
        f = (lambda p: p) if s == 0 else (lambda p: (mx(p[0]), p[1]))
        c.assign("line", [f(p) for p in up], arm[s], width=17)
        c.assign("line", [f(p) for p in fore], arm[s], width=13)
    c.assign("poly", sym([(C, 226), (166, 236), (160, 262), (176, 282), (C, 302)]), hd)
    for i, (x, y, rx, ry) in enumerate(((C, 42, 13, 13), (C, 84, 13, 11), (174, 172, 8, 13), (mx(174), 172, 8, 13))):
        tank(c, x, y, rx, ry, "ember", tk[i])
    blade = [(98, 206), (104, 258)]
    slab(c, "line", blade, pl[0]) if False else None
    c.add("line", blade, "steel", 1.5, 2, "bevel", solid=False, width=10)
    c.add("line", c._mirror("line", blade), "steel", 1.5, 2, "bevel", solid=False, width=10)
    c.post += [("rect", (92, 204, 110, 258), pl[0]), ("rect", (mx(110), 204, mx(92), 258), pl[1])]
    c.add("ellipse", box(168, 254, 7, 10), "magenta", 1, 3, "dome", solid=False, mirror=True)
    c.guns += [(129, 320), (mx(129), 320), (176, 296), (mx(176), 296)]
    return c.finish()


# --- 8 ------------------------------------------------------------------------------------------
def starfort():
    """Five-pointed star fortress: every arm is a fifth of lift and thrust with a tank and a gun
    at its tip; gold hub, command dome; armored forward arm roots."""
    c = Cv()
    CY = 178
    A = [-90, -18, 54, 126, 198]
    c.part("hub")
    arms = [c.part("arm_%d" % i, parent="hub", lift=.2, thrust=.2) for i in range(5)]
    tk = [c.part("tank_%d" % i, parent="arm_%d" % i, explosive=20) for i in range(5)]
    tu = [c.part("gun_%d" % i, parent="arm_%d" % i) for i in range(5)]
    cmd = c.part("command", parent="hub", critical=.5)
    pl = [c.part("plate_%d" % i, parent="arm_%d" % (2 + i), armor=5) for i in range(2)]
    star = []
    for a in A:
        star += [pol(C, CY, 162, a), pol(C, CY, 66, a + 36)]
    c.add("poly", star, "gunmetal", 4, 12)
    for a in A:
        c.groove([pol(C, CY, 56, a), pol(C, CY, 150, a)], 1.0)
        c.groove([pol(C, CY, 60, a + 36), pol(C, CY, 120, a + 36)], 0.6) if False else None
    c.add("ellipse", box(C, CY, 54), "gold", 4, 16, "dome", solid=False)
    c.add("ellipse", box(C, CY, 12), "red", 1, 3, "dome", solid=False)
    for i, a in enumerate(A):
        c.assign("poly", [pol(C, CY, 60, a - 40), pol(C, CY, 175, a), pol(C, CY, 60, a + 40)], arms[i])
    for i, a in enumerate(A):
        tank(c, *pol(C, CY, 108, a), 12, 12, "ember", tk[i])
    for i, a in enumerate((54, 126)):
        slab(c, "poly", [pol(C, CY, 68, a - 18), pol(C, CY, 88, a - 9), pol(C, CY, 88, a + 9), pol(C, CY, 68, a + 18)], pl[i])
    for i, a in enumerate(A):
        x, y = pol(C, CY, 140, a)
        turret(c, x, y, 7, "steel", tu[i], twin=False, length=14)
    c.add("ellipse", box(C, CY + 34, 12, 10), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, CY + 34, 13, 11), cmd))
    return c.finish()


# --- 9 ------------------------------------------------------------------------------------------
def skywhale():
    """Armored airship: six gas cells give the lift (each one popped sinks it a bit), four
    engine pods on outriggers with a tank each, dorsal turrets, bridge at the nose."""
    c = Cv()
    c.part("keel")
    cell = [c.part("cell_%d" % i, parent="keel", lift=1 / 6) for i in range(6)]
    pod = [c.part("pod_%d" % i, parent="keel", thrust=.25) for i in range(4)]
    tk = [c.part("tank_%d" % i, parent="pod_%d" % i, explosive=18) for i in range(4)]
    tu = [c.part("turret_%d" % i, parent="keel") for i in range(2)]
    br = c.part("bridge", parent="keel", critical=.5)
    pl = [c.part("cowl_%d" % i, parent="pod_%d" % i, armor=5) for i in range(4)]
    PY = (120, 210)
    for y in PY:
        c.add("line", [(110, y), (40, y)], "gunmetal", 3, 2, width=9, mirror=True)
        c.add("ellipse", box(40, y, 14, 26), "gunmetal", 4, 6, "dome", mirror=True)
        c.add("line", [(24, y - 28), (56, y - 28)], "steel", 4, 1, "flat", width=4, mirror=True)
    for f in ([(150, 44), (112, 6), (100, 10), (136, 62)],):
        c.add("poly", f, "crimson", 2.5, 3, mirror=True)
    c.add("ellipse", box(C, 160, 92, 146), "ivory", 6, 40, "dome")
    for k in range(-3, 4):
        c.groove([(C + k * 24, 18), (C + k * 26, 302)], 0.9)
    for y in (90, 160, 230):
        c.groove([(C - 92, y), (C + 92, y)], 1.2)
    c.add("rect", (C - 12, 30, C + 12, 278), "gunmetal", 2, 3, solid=False)
    c.add("line", [(C, 4), (C, 40)], "crimson", 3, 2, width=5)
    for i, (x0, x1) in enumerate(((0, C - 12), (C + 12, W))):
        for j, (y0, y1) in enumerate(((0, 112), (112, 208), (208, 300))):
            c.assign("rect", (x0, y0, x1, y1), cell[i * 3 + j])
    k = 0
    for s in (0, 1):
        for y in PY:
            x = 40 if s == 0 else mx(40)
            c.assign("ellipse", box(x, y, 15, 30), pod[k])
            c.assign("line", [(110 if s == 0 else mx(110), y), (x, y)], pod[k], width=10)
            tank(c, 76 if s == 0 else mx(76), y, 11, 8, "acid", tk[k])
            slab(c, "rect", box(x, y + 18, 12, 6), pl[k])
            c.guns.append((x, y + 25))
            k += 1
    turret(c, C, 110, 11, "steel", tu[0], length=18)
    turret(c, C, 206, 11, "steel", tu[1], length=18)
    c.add("ellipse", box(C, 292, 14, 12), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, 292, 15, 13), br))
    return c.finish()


# --- 10 -----------------------------------------------------------------------------------------
def monolith():
    """Slab-armored block: three glowing tanks visible in cooling trenches, four grav pods
    (lift + thrust), a spinal cannon and twin sensor eyes (critical) at the front."""
    c = Cv()
    c.part("block")
    gp = [c.part("grav_%d" % i, parent="block", lift=.25, thrust=.25) for i in range(4)]
    tk = [c.part("tank_%d" % i, parent="block", explosive=24) for i in range(3)]
    cn = c.part("cannon", parent="block")
    sn = c.part("sensors", parent="block", critical=.5)
    tu = [c.part("turret_%d" % i, parent="block") for i in range(4)]
    pl = [c.part("flank_l", parent="block", armor=6), c.part("flank_r", parent="block", armor=6),
          c.part("nose_plate", parent="block", armor=6)]
    G = [(80, 120), (80, 222), (mx(80), 120), (mx(80), 222)]
    for x, y in G:
        c.add("rect", box(x, y, 15, 30), "gunmetal", 4, 4)
        c.add("rect", box(x, y - 30, 9, 3), "ember", 0, 1, "flat", solid=False)
        c.add("ellipse", box(x, y, 8, 8), "plasma", 1, 3, "dome", solid=False)
    c.add("poly", sym([(C, 10), (130, 24), (96, 70), (90, 250), (120, 300), (C, 314)]), "gold", 5, 12)
    c.add("line", [(C, 250), (C, 334)], "gunmetal", 7, 2, width=12)
    for i, (x, y) in enumerate(G):
        c.assign("rect", box(x, y, 16, 31), gp[i])
    for y in (80, 150, 220):
        c.add("rect", box(C, y, 44, 13), "obsidian", -2.5, 1, "flat", solid=False)
    for i, y in enumerate((80, 150, 220)):
        c.add("rect", box(C, y, 34, 7), "magenta", 1, 2, solid=False)
        for x in range(int(C) - 30, int(C) + 31, 10):
            c.groove([(x, y - 7), (x, y + 7)], 0.6)
        c.post.append(("rect", box(C, y, 36, 9), tk[i]))
    c.post.append(("line", [(C, 252), (C, 334)], cn))
    slab(c, "rect", (98, 62, 124, 262), pl[0])
    slab(c, "rect", (mx(124), 62, mx(98), 262), pl[1])
    slab(c, "poly", [(130, 286), (C, 304), (249, 286), (244, 278), (C, 294), (135, 278)], pl[2])
    for i, (x, y) in enumerate(((112, 50), (112, 270), (mx(112), 50), (mx(112), 270))):
        turret(c, x, y, 8, "steel", tu[i], twin=False, length=14)
    c.add("ellipse", box(168, 300, 7, 6), "red", 1, 3, "dome", solid=False, mirror=True)
    c.post += [("ellipse", box(168, 300, 8, 7), sn), ("ellipse", box(mx(168), 300, 8, 7), sn)]
    c.guns.append((C, 333))
    return c.finish()


DESIGNS = [("1 Dreadnought", dreadnought), ("2 Citadel ring", citadel), ("3 Leviathan wing", leviathan),
           ("4 Hive Mother", hive_mother), ("5 Hexa gunship", hexa), ("6 Catamaran carrier", catamaran),
           ("7 Mantis", mantis), ("8 Star fort", starfort), ("9 Skywhale airship", skywhale),
           ("10 Monolith", monolith)]


def mask(c):
    n = len(c.parts)
    cols = [(235, 235, 235)] + [tuple(int(v * 255) for v in colorsys.hsv_to_rgb((i * 0.381966) % 1, .75, 1)) for i in range(1, n)]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    for y in range(H):
        for x in range(W):
            if c.S[y][x]:
                p = max(c.P[y][x], 1) - 1
                col = cols[p]
                if c.parts[p].get("armor"):
                    col = (150, 160, 175) if (x + y) % 3 else (90, 95, 110)
                if c.parts[p].get("explosive"):
                    col = (255, 60, 30) if (x // 2 + y // 2) % 2 else (255, 200, 40)
                px[x, y] = col + (255,)
    return im


def build(i):
    name, fn = DESIGNS[i]
    c = fn()
    spr = c.render()
    solid = sum(1 for y in range(H) for x in range(W) if c.S[y][x])
    plated = sum(1 for y in range(H) for x in range(W) if c.S[y][x] and c.parts[max(c.P[y][x], 1) - 1].get("armor"))
    stats = "%d parts  %d tanks  %d guns  plates %d%%" % (
        len(c.parts), sum(1 for p in c.parts if p.get("explosive")), len(c.guns), round(100 * plated / solid))
    return name, spr.tobytes(), mask(c).tobytes(), c.guns, stats


if __name__ == "__main__":
    with Pool(10) as pool:
        res = pool.map(build, range(len(DESIGNS)))
    cw, ch = W + 20, H + H // 2 + 50
    sheet = Image.new("RGBA", (cw * 5, ch * 2), (30, 36, 28, 255))
    d = ImageDraw.Draw(sheet)
    ref = Image.open(os.path.join(REPO, "enemies", "warden", "sprite.png")).convert("RGBA")
    for i, (name, spr, msk, guns, stats) in enumerate(res):
        spr = Image.frombytes("RGBA", (W, H), spr)
        msk = Image.frombytes("RGBA", (W, H), msk)
        x, y = (i % 5) * cw + 10, (i // 5) * ch + 6
        d.text((x, y), name, fill=(240, 236, 220))
        d.text((x + 150, y), stats, fill=(170, 180, 160))
        sheet.alpha_composite(spr, (x, y + 16))
        small = msk.resize((W // 2, H // 2), Image.NEAREST)
        sheet.alpha_composite(small, (x, y + 22 + H))
        sd = ImageDraw.Draw(sheet)
        for gx, gy in guns:
            sd.rectangle((x + gx / 2 - 1, y + 22 + H + gy / 2 - 1, x + gx / 2 + 1, y + 22 + H + gy / 2 + 1), outline=(255, 40, 40))
        sheet.alpha_composite(ref, (x + W // 2 + 30, y + 22 + H))
        d.text((x + W // 2 + 30, y + 26 + H + 120), "enemy for scale", fill=(150, 160, 140))
        d.text((x + 2, y + 26 + H + H // 2), "parts (tanks = checker, plates = grey, guns = red)", fill=(150, 160, 140))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs", "sketches", "boss_concepts.png"))
    print("sheet written")
