"""Boss ideas that were never built, but for the Crescent (crescent_sketches.py goes on from it).
Sheet: python docs/todo/tools/boss_sketches.py -> docs/todo/sketches/boss_concepts_2.png, in the hard-surface style (tools/hs.py). 560x250 (~10x the area of a 120x120
enemy, stretched wide), front = bottom. Round 2: purely mechanical. Every boss carries several fuel tanks (glowing), armor plates and many guns."""
import colorsys
import os
import sys
from multiprocessing import Pool

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(REPO, "tools"))
from PIL import Image, ImageDraw
import hs
from gen_ships import box, pol, arc_poly

W, H = 560, 250
C = (W - 1) / 2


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


def tank(c, x, y, rx, ry, glow, part, kind="ellipse"):
    """Glowing fuel cell in a dark socket, crossed by dark straps so it reads as a tank."""
    g = box(x, y, rx, ry)
    c.add(kind, box(x, y, rx + 2, ry + 2), "obsidian", -1.5, 1, "flat", solid=False)
    c.add(kind, g, glow, 1, 2, "dome", solid=False)
    for k in range(-2, 3):
        if rx >= ry:
            c.paint("line", [(x + k * rx * 0.4, y - ry), (x + k * rx * 0.4, y + ry)], "obsidian", width=2)
        else:
            c.paint("line", [(x - rx, y + k * ry * 0.4), (x + rx, y + k * ry * 0.4)], "obsidian", width=2)
    c.post.append((kind, box(x, y, rx + 2, ry + 2), part))


def slab(c, kind, g, part):
    c.add(kind, g, "steel", 1.5, 2, "bevel", solid=False)
    c.post.append((kind, g, part))


# --- 1 ------------------------------------------------------------------------------------------
def overlord():
    """Eight-engine heavy bomber: one huge straight wing, engines hung ahead of it (a lost wing
    half takes four), tanks between the engines, a bomb-bay tank in the fuselage, glass nose."""
    c = Cv()
    c.part("fuselage")
    wg = [c.part("wing_l", parent="fuselage", lift=.5), c.part("wing_r", parent="fuselage", lift=.5)]
    EX = (62, 118, 174, 228)
    eng = [c.part("engine_%d" % i, parent=("wing_l" if i < 4 else "wing_r"), thrust=1 / 8) for i in range(8)]
    tk = [c.part("tank_%d" % i, parent=("wing_l" if i < 2 else "wing_r" if i < 4 else "fuselage"), explosive=20) for i in range(5)]
    ck = c.part("nose", parent="fuselage", critical=.5)
    tu = [c.part("turret_%d" % i, parent="fuselage") for i in range(2)]
    pl = [c.part("cowls_l", parent="wing_l", armor=5), c.part("cowls_r", parent="wing_r", armor=5)]
    wing = [(258, 96), (40, 104), (8, 112), (8, 132), (40, 140), (258, 150)]
    c.add("poly", wing, "gunmetal", 3, 6, mirror=True)
    c.paint("poly", [(8, 112), (8, 132), (34, 139), (34, 105)], "crimson", mirror=True)
    c.add("poly", [(258, 20), (190, 26), (186, 40), (258, 44)], "gunmetal", 2.5, 4, mirror=True)
    c.add("poly", sym([(C, 4), (266, 16), (258, 60), (258, 200), (266, 226), (C, 246)]), "gunmetal", 4, 9)
    for x in EX:
        c.add("ellipse", box(x, 136, 10, 30), "steel", 4, 5, "dome", mirror=True)
        c.add("rect", box(x, 108, 6, 3), "ember", 0, 1, "flat", solid=False, mirror=True)
        c.add("ellipse", box(x, 162, 6, 3), "obsidian", -1, 1, "flat", solid=False, mirror=True)
    for x in range(30, 250, 12):
        c.groove([(x, 104), (x, 142)], mirror=True)
    for y in range(30, 220, 14):
        c.groove([(260, y), (299, y)])
    c.assign("poly", [(256, 90), (0, 90), (0, 170), (256, 170)], wg[0])
    c.assign("poly", c._mirror("poly", [(256, 90), (0, 90), (0, 170), (256, 170)]), wg[1])
    for i, x in enumerate(EX + tuple(mx(x) for x in EX)):
        c.assign("ellipse", box(x, 136, 11, 31), eng[i])
    for i, x in enumerate((90, 200, mx(90), mx(200))):
        tank(c, x, 122, 13, 10, "acid", tk[i])
    tank(c, C, 120, 12, 26, "ember", tk[4], kind="rect")
    for i, s in enumerate((False, True)):
        for x in EX:
            g = box(mx(x) if s else x, 160, 8, 6)
            slab(c, "rect", g, pl[i])
    c.add("ellipse", box(C, 222, 12, 18), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 222, 13, 19), ck))
    turret(c, C, 180, 11, "gold", tu[0], length=18)
    turret(c, C, 60, 9, "steel", tu[1], length=14)
    c.guns += [(10, 132), (mx(10), 132)] + [(x, 166) for x in (118, 228, mx(118), mx(228))]
    return c.finish()


# --- 2 ------------------------------------------------------------------------------------------
def rampart():
    """Flying wall: a long armored bar with a row of casemate turrets along its front face,
    four tanks in trenches behind the armor, big lift pods at both ends, engine bank at the rear."""
    c = Cv()
    c.part("bar")
    pod = [c.part("pod_l", parent="bar", lift=.5), c.part("pod_r", parent="bar", lift=.5)]
    eng = [c.part("engines_%d" % i, parent="bar", thrust=.25) for i in range(4)]
    tk = [c.part("tank_%d" % i, parent="bar", explosive=22) for i in range(4)]
    tu = [c.part("casemate_%d" % i, parent="bar") for i in range(6)]
    cmd = c.part("command", parent="bar", critical=.5)
    pl = [c.part("face_l", parent="bar", armor=6), c.part("face_r", parent="bar", armor=6)]
    EX = (150, 230)
    for x in EX:
        c.add("rect", (x - 30, 34, x + 30, 80), "gunmetal", 3, 4, mirror=True)
        for k in range(4):
            c.add("rect", box(x - 21 + k * 14, 38, 5, 3), "ember", 0, 1, "flat", solid=False, mirror=True)
    c.add("poly", sym([(C, 70), (60, 70), (40, 92), (40, 172), (70, 192), (C, 192)]), "steel", 4, 8)
    c.add("ellipse", box(46, 132, 44, 64), "gunmetal", 4, 12, "dome", mirror=True)
    c.add("ellipse", box(46, 132, 30, 46), "obsidian", -2.5, 2, solid=False, mirror=True)
    for k in range(3):
        c.add("line", [(46, 132), pol(46, 132, 29, k * 120 + 20)], "steel", 3.5, 1, "flat", solid=False, width=5, mirror=True)
    c.add("ellipse", box(46, 132, 7), "gold", 4, 3, "dome", solid=False, mirror=True)
    for x in range(96, 270, 22):
        c.groove([(x, 76), (x, 186)], mirror=True)
    c.groove([(90, 150), (470, 150)], 1.4)
    c.assign("ellipse", box(46, 132, 45, 65), pod[0])
    c.assign("ellipse", box(mx(46), 132, 45, 65), pod[1])
    for i, x in enumerate(EX + tuple(mx(x) for x in EX)):
        c.assign("rect", (x - 31, 30, x + 31, 76), eng[i])
    for i, x in enumerate((140, 220, mx(140), mx(220))):
        tank(c, x, 112, 26, 9, "plasma", tk[i], kind="rect")
    face = (92, 176, 262, 192)
    slab(c, "rect", face, pl[0])
    slab(c, "rect", (mx(262), 176, mx(92), 192), pl[1])
    for i, x in enumerate((112, 182, 250, mx(250), mx(182), mx(112))):
        turret(c, x, 170, 9, "gold", tu[i], length=24)
    c.add("rect", box(C, 120, 20, 32), "gunmetal", 3, 4, solid=False)
    c.add("ellipse", box(C, 132, 12, 14), "glass", 4, 5, "dome", solid=False)
    c.post.append(("rect", box(C, 120, 21, 33), cmd))
    return c.finish()


# --- 3 ------------------------------------------------------------------------------------------
def crescent():
    """Crescent wing, horns pointing forward: armored horns with cannons at the tips, six engines
    along the rear arc, four tanks along the wing, a command pod in the hollow."""
    c = Cv()
    CY = 390
    c.part("hub")
    wg = [c.part("wing_l", parent="hub", lift=.5), c.part("wing_r", parent="hub", lift=.5)]
    hn = [c.part("horn_l", parent="wing_l", armor=5), c.part("horn_r", parent="wing_r", armor=5)]
    tip = [c.part("tip_l", parent="horn_l"), c.part("tip_r", parent="horn_r")]
    eng = [c.part("engine_%d" % i, parent=("wing_l" if i < 3 else "wing_r"), thrust=1 / 6) for i in range(6)]
    tk = [c.part("tank_%d" % i, parent=("wing_l" if i < 2 else "wing_r"), explosive=20) for i in range(4)]
    ck = c.part("command", parent="hub", critical=.5)
    tu = c.part("turret", parent="hub")
    arc = arc_poly(300, 380, 228, 312, C, CY, 24)
    c.add("poly", arc, "teal", 4, 10)
    horn = [pol(C, CY, 380, 228), (34, 236), pol(C, CY, 300, 228)]
    c.add("poly", horn, "teal", 4, 6, mirror=True)
    c.add("poly", sym([(C, 74), (236, 90), (232, 140), (C, 168)]), "gunmetal", 4, 10)
    for a in range(232, 312, 8):
        c.groove([pol(C, CY, 304, a), pol(C, CY, 376, a)], 0.9)
    c.groove([pol(C, CY, 340, a) for a in range(228, 313, 4)], 1.1)
    EA = (238, 252, 264)
    for a in EA + tuple(540 - a for a in EA):
        x, y = pol(C, CY, 374, a)
        c.add("ellipse", box(x, y + 6, 9, 14), "gunmetal", 3.5, 4, "dome")
        c.add("rect", box(x, y - 6, 5, 3), "ember", 0, 1, "flat", solid=False)
    c.assign("rect", (0, 0, 228, H), wg[0])
    c.assign("rect", (mx(228), 0, W, H), wg[1])
    for i, a in enumerate(EA + tuple(540 - a for a in EA)):
        x, y = pol(C, CY, 374, a)
        c.assign("ellipse", box(x, y + 6, 10, 15), eng[i])
    for i, a in enumerate((244, 258, 296, 282)):
        tank(c, *pol(C, CY, 338, a), 12, 9, "ember", tk[i])
    slab(c, "poly", horn, hn[0])
    slab(c, "poly", c._mirror("poly", horn), hn[1])
    turret(c, 36, 206, 8, "gold", tip[0], length=18)
    turret(c, mx(36), 206, 8, "gold", tip[1], length=18)
    c.add("ellipse", box(C, 128, 14, 18), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 128, 15, 19), ck))
    turret(c, C, 150, 10, "steel", tu, length=24)
    c.guns += [(120, 140), (mx(120), 140)]
    return c.finish()


# --- 4 ------------------------------------------------------------------------------------------
def gantry():
    """Open lattice frame: two engine blocks at the ends carried by truss beams; four cargo tanks
    slung inside the frame; the cockpit module in the middle. Cut a side's beams and that whole
    end falls away."""
    c = Cv()
    c.part("module")
    tr = [c.part("truss_l", parent="module"), c.part("truss_r", parent="module")]
    eb = [c.part("block_l", parent="truss_l", lift=.5, thrust=.5), c.part("block_r", parent="truss_r", lift=.5, thrust=.5)]
    tk = [c.part("tank_%d" % i, parent=("truss_l" if i < 2 else "truss_r"), explosive=20) for i in range(4)]
    ck = c.part("cockpit", parent="module", critical=.5)
    tu = [c.part("turret_%d" % i, parent=("module" if i == 0 else "block_l" if i == 1 else "block_r")) for i in range(3)]
    pl = [c.part("bumper_l", parent="block_l", armor=6), c.part("bumper_r", parent="block_r", armor=6)]
    for x0 in range(110, 250, 34):
        c.add("line", [(x0, 78), (x0 + 34, 172)], "gunmetal", 2.5, 2, width=6, mirror=True)
        c.add("line", [(x0 + 34, 78), (x0, 172)], "gunmetal", 2.5, 2, width=6, mirror=True)
    c.add("rect", (100, 68, 459, 84), "steel", 3.5, 4)
    c.add("rect", (100, 166, 459, 182), "steel", 3.5, 4)
    for x in range(108, 452, 10):
        c.bolt(x, 76)
        c.bolt(x, 174)
    c.add("poly", [(10, 54), (104, 40), (112, 210), (14, 200)], "gunmetal", 5, 10, mirror=True)
    for k in range(4):
        c.add("rect", box(28 + k * 22, 46, 7, 4), "ember", 0, 1, "flat", solid=False, mirror=True)
    c.add("ellipse", box(60, 120, 24), "obsidian", -2, 2, solid=False, mirror=True)
    c.add("ellipse", box(60, 120, 10), "plasma", 1, 3, "dome", solid=False, mirror=True)
    c.add("rect", (C - 34, 60, C + 34, 196), "gunmetal", 4, 8)
    c.assign("rect", (96, 60, C - 36, 190), tr[0])
    c.assign("rect", (C + 36, 60, mx(96), 190), tr[1])
    c.assign("poly", [(8, 36), (106, 36), (114, 214), (8, 214)], eb[0])
    c.assign("poly", c._mirror("poly", [(8, 36), (106, 36), (114, 214), (8, 214)]), eb[1])
    for i, x in enumerate((150, 210, mx(150), mx(210))):
        tank(c, x, 125, 18, 40, "acid", tk[i])
    bump = [(14, 196), (112, 206), (112, 214), (14, 206)]
    slab(c, "poly", bump, pl[0])
    slab(c, "poly", c._mirror("poly", bump), pl[1])
    c.add("ellipse", box(C, 150, 16, 18), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 150, 17, 19), ck))
    turret(c, C, 100, 12, "gold", tu[0], length=20)
    turret(c, 60, 180, 9, "steel", tu[1], length=18)
    turret(c, mx(60), 180, 9, "steel", tu[2], length=18)
    return c.finish()


# --- 5 ------------------------------------------------------------------------------------------
def trimaran():
    """Three hulls on one broad wing: side hulls carry two tanks each and their own bow guns,
    the centre hull holds a fifth tank, the main turret and the bridge."""
    c = Cv()
    c.part("centre")
    wg = [c.part("wing_l", parent="centre", lift=.5), c.part("wing_r", parent="centre", lift=.5)]
    sh = [c.part("hull_l", parent="wing_l", thrust=.35), c.part("hull_r", parent="wing_r", thrust=.35)]
    tk = [c.part("tank_%d" % i, parent=("hull_l" if i < 2 else "hull_r" if i < 4 else "centre"), explosive=20) for i in range(5)]
    br = c.part("bridge", parent="centre", critical=.5)
    tu = [c.part("turret_%d" % i, parent=("centre" if i == 0 else "hull_l" if i == 1 else "hull_r")) for i in range(3)]
    pl = [c.part("bow_l", parent="hull_l", armor=5), c.part("bow_r", parent="hull_r", armor=5)]
    wing = [(C, 96), (80, 104), (6, 128), (10, 142), (80, 150), (C, 160)]
    c.add("poly", wing, "ivory", 3, 6, mirror=True)
    c.paint("poly", [(6, 128), (10, 142), (40, 146), (40, 118)], "crimson", mirror=True)
    hull = [(110, 30), (94, 56), (92, 190), (110, 236), (128, 190), (126, 56)]
    c.add("poly", hull, "ivory", 4, 8, mirror=True)
    c.add("poly", sym([(C, 4), (262, 30), (256, 200), (C, 248)]), "ivory", 4, 9)
    for y in range(40, 200, 16):
        c.groove([(96, y), (124, y)], mirror=True)
    for x in range(20, 240, 18):
        c.groove([(x, 110), (x, 150)], 0.8, mirror=True)
    c.add("rect", box(110, 34, 9, 3), "ember", 0, 1, "flat", solid=False, mirror=True)
    c.add("rect", box(C, 10, 12, 3), "ember", 0, 1, "flat", solid=False)
    c.assign("rect", (0, 90, 250, 165), wg[0])
    c.assign("rect", (mx(250), 90, W, 165), wg[1])
    c.assign("poly", hull, sh[0])
    c.assign("poly", c._mirror("poly", hull), sh[1])
    for i, (x, y) in enumerate(((110, 80), (110, 160), (mx(110), 80), (mx(110), 160), (C, 70))):
        tank(c, x, y, 11, 18, "plasma", tk[i])
    bow = [(96, 196), (110, 236), (124, 196), (118, 194), (110, 214), (102, 194)]
    slab(c, "poly", bow, pl[0])
    slab(c, "poly", c._mirror("poly", bow), pl[1])
    c.add("ellipse", box(C, 200, 12, 18), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 200, 13, 19), br))
    turret(c, C, 130, 14, "gold", tu[0], length=26)
    turret(c, 110, 116, 8, "steel", tu[1])
    turret(c, mx(110), 116, 8, "steel", tu[2])
    c.guns += [(10, 140), (mx(10), 140)]
    return c.finish()


# --- 6 ------------------------------------------------------------------------------------------
def anvil():
    """T-shaped: a narrow engine spine behind a massive forward crossbar that carries six guns,
    four tanks and the lift; armored front face with gun ports; bridge in the spine."""
    c = Cv()
    c.part("spine")
    bar = [c.part("bar_l", parent="spine", lift=.5), c.part("bar_r", parent="spine", lift=.5)]
    eng = [c.part("engine_%d" % i, parent="spine", thrust=1 / 3) for i in range(3)]
    tk = [c.part("tank_%d" % i, parent=("bar_l" if i < 2 else "bar_r" if i < 4 else "spine"), explosive=22) for i in range(5)]
    br = c.part("bridge", parent="spine", critical=.5)
    tu = [c.part("gun_%d" % i, parent=("bar_l" if i < 3 else "bar_r")) for i in range(6)]
    pl = [c.part("face_l", parent="bar_l", armor=6), c.part("face_r", parent="bar_r", armor=6)]
    for k, x in enumerate((C - 28, C, C + 28)):
        c.add("ellipse", box(x, 40, 12, 34), "gunmetal", 4, 5, "dome")
        c.add("rect", box(x, 8, 7, 3), "ember", 0, 1, "flat", solid=False)
    c.add("poly", sym([(C, 30), (246, 40), (240, 160), (C, 168)]), "steel", 4, 9)
    c.add("poly", sym([(C, 146), (40, 146), (8, 162), (8, 212), (30, 236), (C, 236)]), "gunmetal", 5, 10)
    c.paint("poly", [(8, 162), (8, 212), (30, 236), (30, 150)], "crimson", mirror=True)
    for x in range(40, 270, 20):
        c.groove([(x, 150), (x, 226)], 0.9, mirror=True)
    c.groove([(12, 190), (547, 190)], 1.3)
    c.assign("rect", (0, 140, 240, H), bar[0])
    c.assign("rect", (mx(240), 140, W, H), bar[1])
    for k, x in enumerate((C - 28, C, C + 28)):
        c.post.append(("ellipse", box(x, 40, 13, 35), eng[k]))
    for i, x in enumerate((80, 180, mx(80), mx(180))):
        tank(c, x, 168, 28, 10, "ember", tk[i], kind="rect")
    tank(c, C, 100, 14, 24, "acid", tk[4])
    face = [(30, 228), (230, 228), (230, 236), (30, 236)]
    slab(c, "poly", face, pl[0])
    slab(c, "poly", c._mirror("poly", face), pl[1])
    for i, x in enumerate((50, 130, 210, mx(210), mx(130), mx(50))):
        turret(c, x, 210, 9, "gold", tu[i], length=30)
    c.add("ellipse", box(C, 140, 12, 14), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, 140, 13, 15), br))
    return c.finish()


# --- 7 ------------------------------------------------------------------------------------------
def ziggurat():
    """Stepped flying fortress: four tiers rising to a command bridge, engine slots along the
    rear, four corner tanks on the lowest tier, turrets stepping up the tiers, armored lip."""
    c = Cv()
    c.part("core")
    t1 = [c.part("tier1_l", parent="core", lift=.5, thrust=.5), c.part("tier1_r", parent="core", lift=.5, thrust=.5)]
    tk = [c.part("tank_%d" % i, parent=("tier1_l" if i < 2 else "tier1_r"), explosive=22) for i in range(4)]
    br = c.part("bridge", parent="core", critical=.5)
    tu = [c.part("turret_%d" % i, parent=("tier1_l" if i == 0 else "tier1_r" if i == 1 else "core")) for i in range(5)]
    pl = [c.part("lip_l", parent="tier1_l", armor=6), c.part("lip_r", parent="tier1_r", armor=6)]
    c.add("poly", sym([(C, 30), (40, 30), (10, 60), (10, 210), (40, 236), (C, 236)]), "gunmetal", 3, 5)
    c.add("poly", sym([(C, 54), (100, 54), (80, 74), (80, 200), (100, 218), (C, 218)]), "steel", 3, 5, solid=False)
    c.add("poly", sym([(C, 76), (170, 76), (156, 90), (156, 184), (170, 200), (C, 200)]), "gunmetal", 3, 5, solid=False)
    c.add("poly", sym([(C, 98), (226, 98), (216, 108), (216, 172), (226, 184), (C, 184)]), "gold", 3, 5, solid=False)
    for k in range(10):
        c.add("rect", box(60 + k * 49, 34, 10, 3), "ember", 0, 1, "flat", solid=False)
    for x in range(20, 80, 10):
        c.groove([(x, 64), (x, 206)], 0.8, mirror=True)
    c.assign("rect", (0, 0, 78, H), t1[0])
    c.assign("rect", (mx(78), 0, W, H), t1[1])
    for i, (x, y) in enumerate(((44, 72), (44, 190), (mx(44), 72), (mx(44), 190))):
        tank(c, x, y, 18, 16, "magenta", tk[i])
    lip = [(40, 226), (C, 226), (C, 236), (40, 236)]
    slab(c, "poly", [(40, 228), (250, 228), (250, 236), (40, 236)], pl[0])
    slab(c, "poly", c._mirror("poly", [(40, 228), (250, 228), (250, 236), (40, 236)]), pl[1])
    turret(c, 44, 132, 9, "steel", tu[0], length=18)
    turret(c, mx(44), 132, 9, "steel", tu[1], length=18)
    turret(c, 120, 196, 9, "gold", tu[2], length=18)
    turret(c, mx(120), 196, 9, "gold", tu[3], length=18)
    turret(c, C, 182, 11, "steel", tu[4], length=22)
    c.add("rect", box(C, 136, 30, 14), "glass", 3, 4, solid=False)
    c.post.append(("rect", box(C, 136, 31, 15), br))
    return c.finish()


# --- 8 ------------------------------------------------------------------------------------------
def chevron():
    """Seven linked modules flying as a V: each carries its own engine and lift, struts chain
    them to the command module at the point. Cut a strut and everything beyond it drops."""
    c = Cv()
    P = [(C, 196), (C - 84, 152), (C - 168, 108), (C - 248, 66)]
    c.part("command")
    mods, prev = [], "command"
    for s in "lr":
        prev = "command"
        for k in (1, 2, 3):
            n = "mod_%s%d" % (s, k)
            mods.append(c.part(n, parent=prev, lift=1 / 7, thrust=1 / 7))
            prev = n
    tk = [c.part("tank_%d" % i, parent=("mod_l1", "mod_l2", "mod_r1", "mod_r2")[i], explosive=18) for i in range(4)]
    br = c.part("bridge", parent="command", critical=.5)
    pl = [c.part("plate_l", parent="mod_l3", armor=6), c.part("plate_r", parent="mod_r3", armor=6)]
    tu = [c.part("gun_%d" % i, parent=("mod_l3", "mod_r3", "command")[i]) for i in range(3)]
    for a, b in zip(P, P[1:]):
        c.add("line", [a, b], "steel", 3, 2, width=12, mirror=True)
    for k, (x, y) in enumerate(P):
        r = 34 if k == 0 else 28
        c.add("poly", [(x - r, y - r * 0.8), (x + r, y - r * 0.8), (x + r * 0.8, y + r * 0.7), (x, y + r), (x - r * 0.8, y + r * 0.7)],
              "violet", 4, 8, mirror=(k > 0))
        c.add("rect", box(x - r * 0.5, y - r * 0.8 + 2, 5, 3), "ember", 0, 1, "flat", solid=False, mirror=(k > 0))
        c.add("rect", box(x + r * 0.5, y - r * 0.8 + 2, 5, 3), "ember", 0, 1, "flat", solid=False, mirror=(k > 0))
        c.groove([(x - r * 0.7, y - 4), (x + r * 0.7, y - 4)], 1.0, mirror=(k > 0))
    for i, s in enumerate((False, True)):
        f = (lambda p: (mx(p[0]), p[1])) if s else (lambda p: p)
        for k in (1, 2, 3):
            x, y = f(P[k])
            c.assign("ellipse", box(x, y, 36), mods[i * 3 + k - 1])
            c.assign("line", [f(P[k - 1]), f(P[k])], mods[i * 3 + k - 1], width=13)
    c.assign("ellipse", box(*P[0], 36), 1)
    for i, (x, y) in enumerate((P[1], P[2], (mx(P[1][0]), P[1][1]), (mx(P[2][0]), P[2][1]))):
        tank(c, x, y + 4, 14, 12, "acid", tk[i])
    for i, x in enumerate((P[3][0], mx(P[3][0]))):
        slab(c, "poly", [(x - 22, y0 := P[3][1] + 14), (x + 22, y0), (x, P[3][1] + 28)], pl[i])
    turret(c, P[3][0], P[3][1] - 6, 8, "gold", tu[0], length=16)
    turret(c, mx(P[3][0]), P[3][1] - 6, 8, "gold", tu[1], length=16)
    turret(c, C, 216, 9, "gold", tu[2], length=18)
    c.add("ellipse", box(C, 186, 13, 12), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, 186, 14, 13), br))
    c.guns += [(P[1][0], P[1][1] + 26), (mx(P[1][0]), P[1][1] + 26)]
    return c.finish()


# --- 9 ------------------------------------------------------------------------------------------
def fanwing():
    """Heavy lifter: a broad wing with four big ducted fans set into it (each a quarter of lift),
    tanks between the fans, a central cargo fuselage with the cockpit and a chin turret."""
    c = Cv()
    c.part("fuselage")
    fan = [c.part("fan_%d" % i, parent="fuselage", lift=.25) for i in range(4)]
    eng = [c.part("engine_%d" % i, parent="fuselage", thrust=.5) for i in range(2)]
    tk = [c.part("tank_%d" % i, parent="fuselage", explosive=20) for i in range(4)]
    ck = c.part("cockpit", parent="fuselage", critical=.5)
    tu = [c.part("turret_%d" % i, parent="fuselage") for i in range(3)]
    pl = [c.part("lip_%d" % i, parent="fan_%d" % i, armor=5) for i in range(4)]
    FX = (70, 178, mx(178), mx(70))
    c.add("poly", sym([(C, 40), (130, 48), (14, 70), (6, 186), (40, 200), (C, 204)]), "gold", 3.5, 8)
    c.add("poly", sym([(C, 10), (258, 20), (250, 210), (C, 246)]), "gunmetal", 4, 9)
    for x in FX:
        c.add("ellipse", box(x, 128, 50), "gunmetal", 3, 5, solid=False)
        c.add("ellipse", box(x, 128, 42), "obsidian", -3, 2, solid=False)
        for k in range(5):
            c.add("line", [(x, 128), pol(x, 128, 41, k * 72 + x)], "steel", 3.5, 1, "flat", solid=False, width=6)
        c.add("ellipse", box(x, 128, 8), "gold", 4, 3, "dome", solid=False)
        for k in range(16):
            c.bolt(*pol(x, 128, 47, k * 22.5))
    c.add("rect", (C - 30, 6, C - 10, 30), "steel", 3, 3, mirror=False)
    c.add("rect", (C + 10, 6, C + 30, 30), "steel", 3, 3)
    c.add("rect", box(C - 20, 8, 6, 3), "ember", 0, 1, "flat", solid=False)
    c.add("rect", box(C + 20, 8, 6, 3), "ember", 0, 1, "flat", solid=False)
    for y in range(30, 220, 14):
        c.groove([(262, y), (297, y)])
    for i, x in enumerate(FX):
        c.assign("ellipse", box(x, 128, 51), fan[i])
    c.assign("rect", (C - 31, 4, C - 9, 31), eng[0])
    c.assign("rect", (C + 9, 4, C + 31, 31), eng[1])
    for i, x in enumerate((124, 230, mx(230), mx(124))):
        tank(c, x, 182 if x in (124, mx(124)) else 128, 10, 14, "acid", tk[i])
    for i, x in enumerate(FX):
        slab(c, "poly", arc_poly(43, 50, 50, 130, x, 128, 8), pl[i])
    c.add("ellipse", box(C, 220, 12, 16), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, 220, 13, 17), ck))
    turret(c, C, 170, 12, "gold", tu[0], length=22)
    turret(c, 124, 72, 8, "steel", tu[1], twin=False)
    turret(c, mx(124), 72, 8, "steel", tu[2], twin=False)
    c.guns += [(8, 180), (mx(8), 180)]
    return c.finish()


# --- 10 -----------------------------------------------------------------------------------------
def carrier():
    """Flying carrier: a wide flight deck with runway markings and parked fighters, the island
    tower to one side (bridge), four fuel hatches flush in the deck, gun sponsons along the
    front edge, an engine bank at the stern."""
    c = Cv()
    c.part("deck")
    hv = [c.part("deck_l", parent="deck", lift=.5), c.part("deck_r", parent="deck", lift=.5)]
    eng = [c.part("engines_%d" % i, parent="deck", thrust=.25) for i in range(4)]
    tk = [c.part("tank_%d" % i, parent=("deck_l" if i < 2 else "deck_r"), explosive=22) for i in range(4)]
    isl = c.part("island", parent="deck_r", critical=.5)
    tu = [c.part("sponson_%d" % i, parent=("deck_l" if i < 3 else "deck_r")) for i in range(6)]
    pl = c.part("bow_plate", parent="deck", armor=6)
    for i, x in enumerate((90, 200, mx(200), mx(90))):
        c.add("rect", (x - 34, 6, x + 34, 40), "gunmetal", 3, 4)
        for k in range(4):
            c.add("rect", box(x - 24 + k * 16, 10, 5, 3), "ember", 0, 1, "flat", solid=False)
    c.add("poly", [(30, 30), (529, 30), (552, 60), (552, 196), (520, 226), (40, 226), (8, 196), (8, 60)], "steel", 3, 6)
    c.paint("rect", (60, 112, 500, 146), "obsidian")
    for x in range(70, 500, 30):
        c.paint("rect", (x, 127, x + 14, 130), "gold")
    c.paint("line", [(60, 112), (500, 112)], "gold", width=2)
    c.paint("line", [(60, 146), (500, 146)], "gold", width=2)
    for x, y in ((120, 70), (170, 70), (220, 70), (120, 180), (170, 180)):
        c.add("poly", [(x, y - 14), (x + 14, y + 10), (x + 4, y + 6), (x, y + 14), (x - 4, y + 6), (x - 14, y + 10)], "gunmetal", 2, 2, solid=False)
    for x in range(20, 545, 26):
        c.groove([(x, 36), (x, 108)], 0.6)
        c.groove([(x, 150), (x, 220)], 0.6)
    c.assign("rect", (0, 40, C, H), hv[0])
    c.assign("rect", (C, 40, W, H), hv[1])
    for i, x in enumerate((90, 200, mx(200), mx(90))):
        c.assign("rect", (x - 35, 4, x + 35, 41), eng[i])
    for i, (x, y) in enumerate(((60, 74), (300, 186), (mx(150), 186), (mx(40), 90))):
        tank(c, x, y, 20, 8, "ember", tk[i], kind="rect")
    slab(c, "poly", [(40, 220), (520, 220), (512, 228), (48, 228)], pl)
    c.add("poly", [(410, 50), (470, 50), (476, 100), (404, 100)], "gunmetal", 6, 6)
    c.add("rect", (420, 60, 460, 76), "glass", 2, 3, solid=False)
    c.add("line", [(440, 84), (440, 96)], "steel", 3, 1, width=3)
    c.post.append(("poly", [(408, 48), (472, 48), (478, 102), (402, 102)], isl))
    for i, x in enumerate((60, 180, 260, mx(260), mx(180), mx(60))):
        turret(c, x, 208, 8, "gold", tu[i], length=22)
    return c.finish()


DESIGNS = [("1 Overlord bomber", overlord), ("2 Rampart wall", rampart), ("3 Crescent", crescent),
           ("4 Gantry frame", gantry), ("5 Trimaran", trimaran), ("6 Anvil", anvil),
           ("7 Ziggurat", ziggurat), ("8 Chevron chain", chevron), ("9 Fan-wing lifter", fanwing),
           ("10 Flying carrier", carrier)]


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
    cw, ch = W + W // 2 + 60, H + 40
    sheet = Image.new("RGBA", (cw * 2, ch * 5), (30, 36, 28, 255))
    d = ImageDraw.Draw(sheet)
    ref = Image.open(os.path.join(REPO, "enemies", "warden", "sprite.png")).convert("RGBA")
    for i, (name, spr, msk, guns, stats) in enumerate(res):
        spr = Image.frombytes("RGBA", (W, H), spr)
        msk = Image.frombytes("RGBA", (W, H), msk)
        x, y = (i % 2) * cw + 10, (i // 2) * ch + 6
        d.text((x, y), name, fill=(240, 236, 220))
        d.text((x + 170, y), stats, fill=(170, 180, 160))
        sheet.alpha_composite(spr, (x, y + 16))
        small = msk.resize((W // 2, H // 2), Image.NEAREST)
        sheet.alpha_composite(small, (x + W + 20, y + 16))
        sd = ImageDraw.Draw(sheet)
        for gx, gy in guns:
            sd.rectangle((x + W + 20 + gx / 2 - 1, y + 16 + gy / 2 - 1, x + W + 20 + gx / 2 + 1, y + 16 + gy / 2 + 1), outline=(255, 40, 40))
        sheet.alpha_composite(ref, (x + W + 20 + 10, y + 16 + H // 2 + 6))
        d.text((x + W + 160, y + 16 + H // 2 + 50), "normal enemy, same scale", fill=(150, 160, 140))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs", "todo", "sketches", "boss_concepts_2.png"))
    print("sheet written")
