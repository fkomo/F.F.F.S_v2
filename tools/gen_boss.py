"""The Crescent boss (detailed take on sketch D4): a tapering main arc carrying engines and fuel,
a close gun arc hung under it on a ladder of thin girders, curved armored claws at the tips.
Run: python tools/gen_boss.py          -> docs/todo/sketches/crescent_boss.png (preview)
     python tools/gen_boss.py <folder> -> also writes the game files (sprite.png, parts.png, json)
Front = bottom. 560x250 (~10x the area of a 120x120 enemy)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import hs
from gen_ships import box, pol

W, H = 560, 250
C = (W - 1) / 2
CY = 430  # both arcs curve around this point far below the sprite
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

MH = 44  # main arc: half span in degrees
GH = 34  # gun arc


def lin(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def at(r, a, t=0.0):
    """Point at radius r, angle a, shifted t px along the arc."""
    return pol(C, CY, r, a + math.degrees(t / r))


def band(rin, rout, a0, a1, n=40):
    """Arc band between two radius functions (or numbers) of the angle."""
    fi = rin if callable(rin) else (lambda a: rin)
    fo = rout if callable(rout) else (lambda a: rout)
    return [at(fo(a), a) for a in lin(a0, a1, n)] + [at(fi(a), a) for a in lin(a1, a0, n)]


def capsule(r, a, w, h, dr=0.0, n=20):
    """Ellipse bent onto the arc: w px along it, h px across it (radially), centre at r + dr."""
    return [at(r + dr + h * math.sin(k * 2 * math.pi / n), a, w * math.cos(k * 2 * math.pi / n)) for k in range(n)]


def slot(r, a, w, h):
    return [at(r - h, a, -w), at(r - h, a, w), at(r + h, a, w), at(r + h, a, -w)]


# main arc: inner radius and thickness vary with u in -1..1 (organic taper, slight waviness)
def um(a):
    return (a - 270) / MH


def m_in(a):
    return 338 + 8 * um(a) ** 2


def m_out(a):
    u = abs(um(a))
    return m_in(a) + 58 - 26 * u ** 1.4 + 3 * math.cos(u * 9)


def m_mid(a):
    return (m_in(a) + m_out(a)) / 2


def ug(a):
    return (a - 270) / GH


def g_in(a):
    u = abs(ug(a))
    return 282 + 4 * u * u - 16 * max(0.0, 1 - u / 0.24) ** 2  # the bridge bulges forward


def g_out(a):
    u = abs(ug(a))
    return 282 + 4 * u * u + 30 - 9 * u


def g_mid(a):
    return (g_in(a) + g_out(a)) / 2


def ang_m(u):
    return 270 + u * MH


def ang_g(u):
    return 270 + u * GH


def claw(side):
    """Curved claw continuing the main arc's tip, bending forward; returns (polygon, tip)."""
    a = ang_m(-1.0)
    p0 = at(m_mid(a), a)
    p1 = (8.0, 196.0)
    p2 = (38.0, 246.0)
    pts, left, right = [], [], []
    n = 16
    for k in range(n + 1):
        t = k / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        wdt = 15 * (1 - t) ** 0.8 + 1.5
        left.append((x + nx * wdt, y + ny * wdt))
        right.append((x - nx * wdt, y - ny * wdt))
        pts.append((x, y))
    poly = left + right[::-1]
    if side:
        poly = [(W - 1 - x, y) for x, y in poly]
        pts = [(W - 1 - x, y) for x, y in pts]
    return poly, pts


def mirror_pts(pts):
    return [(W - 1 - x, y) for x, y in pts]


def build():
    c = hs.Canvas(W, H)
    guns = []
    post = []  # part assignments that must run last (turrets, tanks, plates)

    # ---- parts (first = core: the middle of the main arc)
    c.part("spine")
    # lift: 30 % in the centre, so a whole torn-off side (35 %) cripples it but doesn't bring it down
    m1 = [c.part("main_l1", parent="spine", lift=.175), c.part("main_r1", parent="spine", lift=.175)]
    m2 = [c.part("main_l2", parent="main_l1", lift=.175), c.part("main_r2", parent="main_r1", lift=.175)]
    hn = [c.part("claw_l", parent="main_l2"), c.part("claw_r", parent="main_r2")]
    SPLIT = 0.48  # main arc: inner / outer segment boundary (u)
    EU = (0.22, 0.5, 0.78)
    eng = []
    for s in "lr":
        for k, u in enumerate(EU):
            eng.append(c.part("engine_%s%d" % (s, k), parent=("main_%s1" if u < SPLIT else "main_%s2") % s, thrust=1 / 6))
    TU = (0.36, 0.64)
    tk = []
    for s in "lr":
        for u in TU:
            tk.append(c.part("tank_%s%d" % (s, TU.index(u)), parent=("main_%s1" if u < SPLIT else "main_%s2") % s, explosive=14))
    py = c.part("pylons", parent="spine", armor=10)  # the bridge hangs on these: cut them and it falls
    gc = c.part("bridge", parent="pylons", lift=.3)
    g1 = [c.part("guns_l1", parent="main_l1"), c.part("guns_r1", parent="main_r1")]
    g2 = [c.part("guns_l2", parent="main_l2"), c.part("guns_r2", parent="main_r2")]
    frame = c.part("canopy_frame", parent="bridge", armor=10)
    ck = c.part("cockpit", parent="canopy_frame", critical=.3)  # sits inside the frame
    tur = [c.part("turret_%d" % i, parent=p) for i, p in enumerate(("guns_l1", "guns_l2", "guns_r1", "guns_r2", "canopy_frame"))]
    tips = [c.part("claw_gun_l", parent="claw_l"), c.part("claw_gun_r", parent="claw_r")]
    lip = [c.part("lip_%s%d" % (s, k), parent="guns_%s%d" % (s, k), armor=6) for s in "lr" for k in (1, 2)]
    cp = [c.part("claw_plate_l", parent="claw_l", armor=8), c.part("claw_plate_r", parent="claw_r", armor=8)]
    nose = c.part("bridge_plate", parent="bridge", armor=10)
    BELT = ((0.2, 0.27), (0.45, 0.55), (0.73, 0.97))  # gaps in front of the tanks: the fuel ports
    belt = [c.part("belt_%s%d" % (s, k), parent=("main_%s1" if (u0 + u1) / 2 < SPLIT else "main_%s2") % s, armor=7)
            for s in "lr" for k, (u0, u1) in enumerate(BELT)]
    belt_c = c.part("belt_c", parent="spine", armor=7)

    # ---- girder ladder between the arcs (drawn first: the arcs cover its ends)
    SU = [u for u in lin(-0.95, 0.95, 18) if abs(u) > 0.08]
    for u in SU:
        a = ang_g(u)
        r_a, r_b = g_out(a) - 3, m_in(a) + 3
        for t in (-3.0, 3.0):
            c.add("line", [at(r_a, a, t), at(r_b, a, t)], "steel", 2.5, 1, "flat", width=3)
        rm = (r_a + r_b) / 2
        c.add("line", [at(r_a + 2, a, -3), at(r_b - 2, a, 3)], "gunmetal", 2, 1, "flat", width=2)
    for u in (-0.04, 0.04):  # twin central pylons
        a = ang_g(u)
        c.add("line", [at(g_out(a) - 3, a), at(m_in(a) + 3, a)], "gunmetal", 3, 2, width=7)
    for sgn in (-1, 1):  # coolant pipes along the gap
        for dr in (-4, 4):
            c.add("line", [at((g_out(a) + m_in(a)) / 2 + dr, a) for a in lin(ang_g(sgn * 0.15), ang_g(sgn * 0.9), 16)], "teal", 1.5, 1, "flat", width=2)

    # ---- engines (behind the main arc's rear edge)
    for sgn in (-1, 1):
        for u in EU:
            a = ang_m(sgn * u)
            r = m_out(a)
            c.add("poly", capsule(r - 2, a, 9, 15), "gunmetal", 4, 4, "dome")
            c.add("poly", capsule(r + 11, a, 6, 3), "obsidian", -1, 1, "flat", solid=False)
            c.add("poly", capsule(r + 12, a, 4.5, 2), "ember", 0, 1, "flat", solid=False)
            for t in (-6, 6):
                c.groove([at(r - 12, a, t), at(r + 8, a, t)], 0.6)

    for sgn in (-1, 1):  # short fins between the engines
        for u in (0.34, 0.62, 0.9):
            a = ang_m(sgn * u)
            r = m_out(a)
            c.add("poly", [at(r - 3, a, -5), at(r + 9, a, -1), at(r + 9, a, 1), at(r - 3, a, 5)], "gunmetal", 3, 2)
    # ---- main arc
    c.add("poly", band(m_in, m_out, ang_m(-1), ang_m(1), 80), "gunmetal", 4, 9)
    for side in (0, 1):
        poly, _ = claw(side)
        c.add("poly", poly, "gunmetal", 4, 6)
    # panels: raised plates with sunk seams, alternating metal
    PU = lin(-0.98, 0.98, 16)
    for k, (ua, ub) in enumerate(zip(PU, PU[1:])):
        a, b = ang_m(ua) + 0.5, ang_m(ub) - 0.5
        mat = "steel" if k % 2 else "gunmetal"
        c.add("poly", band(lambda x: m_in(x) + 5, lambda x: m_mid(x) - 3, a, b, 6), mat, 1.2, 1.5, solid=False)
        c.add("poly", band(lambda x: m_mid(x) + 3, lambda x: m_out(x) - 5, a, b, 6), "teal" if k % 4 == 1 else mat, 1.0, 1.5, solid=False)
    c.groove([at(m_mid(a), a) for a in lin(ang_m(-0.98), ang_m(0.98), 60)], 1.2)
    c.paint("poly", band(lambda x: m_in(x) + 1, lambda x: m_in(x) + 4, ang_m(-0.9), ang_m(-0.12), 20), "teal")
    c.paint("poly", band(lambda x: m_in(x) + 1, lambda x: m_in(x) + 4, ang_m(0.12), ang_m(0.9), 20), "teal")
    # vents along the inner edge, bolts along the rim
    for sgn in (-1, 1):
        for u in (0.1, 0.28, 0.52, 0.86):
            a = ang_m(sgn * u)
            c.add("poly", slot(m_in(a) + 10, a, 6, 2.5), "obsidian", -1.5, 1, "flat", solid=False)
            for t in (-3, 0, 3):
                c.add("line", [at(m_in(a) + 8, a, t), at(m_in(a) + 12, a, t)], "steel", 0.6, 1, "flat", solid=False)
        for u in lin(0.05, 0.95, 24):
            a = ang_m(sgn * u)
            c.bolt(*at(m_out(a) - 3, a))
            c.bolt(*at(m_in(a) + 6.5, a))
    # rear centre: sensor mast and a gold chevron
    c.add("line", [at(m_out(270) - 6, 270), at(m_out(270) + 14, 270)], "steel", 3, 1, "flat", width=3)
    c.add("ellipse", box(*at(m_out(270) + 14, 270), 2), "red", 1, 1, "flat")
    c.paint("poly", [at(m_mid(270) + 8, 270, -16), at(m_mid(270) - 4, 270), at(m_mid(270) + 8, 270, 16),
                     at(m_mid(270) + 3, 270, 16), at(m_mid(270) - 9, 270), at(m_mid(270) + 3, 270, -16)], "gold")
    for sgn in (-1, 1):
        a = ang_m(sgn * 0.97)
        c.add("ellipse", box(*at(m_out(a) - 4, a), 1.6), "red", 1, 1, "flat", solid=False)

    # ---- gun arc: five modules with sunk seams, the bridge in the middle
    GU = (-1.0, -0.62, -0.25, 0.25, 0.62, 1.0)
    for ua, ub in zip(GU, GU[1:]):  # separate modules, chamfered ends, each on its own girders
        a, b = ang_g(ua), ang_g(ub)
        ch = 1.4
        mod = [at(g_out(x), x) for x in lin(a + 0.7, b - 0.7, 12)] + [at(g_in(x), x) for x in lin(b - 0.7 - ch, a + 0.7 + ch, 12)]
        c.add("poly", mod, "steel", 4, 6)
        mid = (ua + ub) / 2
        mat = "gunmetal" if abs(mid) < 0.1 else "steel"
        c.add("poly", band(lambda x: g_in(x) + 4, lambda x: g_out(x) - 3, a + 2.2, b - 1.6, 8), mat, 1.5, 2, solid=False)
    for side, sgn in ((0, -1), (1, 1)):  # turret sponsons bulging forward
        for u, part in ((0.44, g1[side]), (0.81, g2[side])):
            a = ang_g(sgn * u)
            c.add("poly", capsule(g_in(a) + 3, a, 11, 8), "steel", 4, 3, "dome")
            post.append(("poly", capsule(g_in(a) + 3, a, 12, 9), part))
    for sgn in (-1, 1):
        for u in lin(0.3, 0.95, 10):
            a = ang_g(sgn * u)
            c.bolt(*at(g_out(a) - 2.5, a))
        c.paint("poly", band(lambda x: g_out(x) - 7, lambda x: g_out(x) - 5, ang_g(sgn * 0.28), ang_g(sgn * 0.95), 10)
                if sgn > 0 else band(lambda x: g_out(x) - 7, lambda x: g_out(x) - 5, ang_g(-0.95), ang_g(-0.28), 10), "teal")

    # ---- part regions
    for side, sgn in ((0, -1), (1, 1)):
        def rng(u0, u1, f=ang_m):
            a, b = sorted((f(sgn * u0), f(sgn * u1)))
            return a, b
        a, b = rng(0.2, SPLIT)
        c.assign("poly", band(lambda x: m_in(x) - 3, lambda x: m_out(x) + 30, a, b, 20), m1[side])
        a, b = rng(SPLIT, 1.05)
        c.assign("poly", band(lambda x: m_in(x) - 3, lambda x: m_out(x) + 30, a, b, 20), m2[side])
        a, b = rng(0.25, 0.62, ang_g)
        c.assign("poly", band(lambda x: g_in(x) - 3, lambda x: g_out(x) + 1, a, b, 12), g1[side])
        a, b = rng(0.62, 1.05, ang_g)
        c.assign("poly", band(lambda x: g_in(x) - 3, lambda x: g_out(x) + 1, a, b, 12), g2[side])
        # the gap between the arcs (girders, braces, pipes) belongs to the gun module it holds up
        for u0, u1, part in ((0.25, 0.62, g1[side]), (0.62, 1.05, g2[side])):
            a, b = rng(u0, u1, ang_g)
            c.assign("poly", band(lambda x: g_out(x) - 1, lambda x: m_in(x) + 2, a, b, 12), part)
        poly, _ = claw(side)
        c.assign("poly", poly, hn[side])
    a, b = ang_g(-0.25), ang_g(0.25)
    c.assign("poly", band(lambda x: g_in(x) - 3, lambda x: g_out(x) + 1, a, b, 12), gc)
    c.assign("poly", band(lambda x: g_out(x) + 2, lambda x: m_in(x) + 2, a, b, 12), py)
    k = 0
    for side, sgn in ((0, -1), (1, 1)):
        for u in EU:
            a = ang_m(sgn * u)
            c.assign("poly", capsule(m_out(a) - 2, a, 10, 16), eng[k])
            k += 1

    # ---- fuel tanks: capsules lying along the main arc, in dark sockets with end caps
    k = 0
    for sgn in (-1, 1):
        for u in TU:
            a = ang_m(sgn * u)
            r = m_mid(a) - 1
            c.add("poly", capsule(r, a, 16, 8.5), "obsidian", -1.5, 1, "flat", solid=False)
            c.add("poly", capsule(r, a, 13, 6.5), "plasma", 1, 2, "dome", solid=False)
            for t in (-13, 13):
                c.add("poly", capsule(r, a + math.degrees(t / r), 2.5, 6.5), "steel", 2, 1, "dome", solid=False)
            for t in (-5, 0, 5):
                c.paint("line", [at(r - 6, a, t), at(r + 6, a, t)], "obsidian", width=1)
            post.append(("poly", capsule(r, a, 17, 9.5), tk[k]))
            k += 1

    # ---- armor: gun arc front lip, claw plates, bridge nose
    for side, sgn in ((0, -1), (1, 1)):
        for k, (u0, u1) in enumerate(((0.27, 0.62), (0.62, 0.98))):  # one plate per gun module
            a, b = sorted((ang_g(sgn * u0), ang_g(sgn * u1)))
            g = band(lambda x: g_in(x) - 1, lambda x: g_in(x) + 6, a, b, 10)
            c.add("poly", g, "steel", 1.5, 2, solid=False)
            post.append(("poly", g, lip[side * 2 + k]))
        poly, pts = claw(side)
        n = len(poly) // 2
        cl = poly[3:n - 3] + poly[n + 3:2 * n - 3]
        c.add("poly", cl, "steel", 1.5, 2, solid=False)
        post.append(("poly", cl, cp[side]))
        for t in (0.25, 0.5):  # warning stripes on the claw roots
            i = int(t * (len(pts) - 1))
            c.paint("line", [poly[i], poly[2 * n - 1 - i]], "crimson", width=3)
    g = band(lambda x: g_in(x) - 1, lambda x: g_in(x) + 5, ang_g(-0.2), ang_g(0.2), 10)
    c.add("poly", g, "steel", 1.5, 2, solid=False)
    post.append(("poly", g, nose))
    # armor belt along the main arc's front edge, set back from the girder roots so joints stay hull
    for side, sgn in ((0, -1), (1, 1)):
        for k, (u0, u1) in enumerate(BELT):
            a, b = sorted((ang_m(sgn * u0) + sgn * 0.4, ang_m(sgn * u1) - sgn * 0.4))
            g = band(lambda x: m_in(x) + 4, lambda x: m_in(x) + 11, a, b, 16)
            c.add("poly", g, "steel", 1.5, 2, solid=False)
            post.append(("poly", g, belt[side * 3 + k]))
    g = band(lambda x: m_in(x) + 4, lambda x: m_in(x) + 11, ang_m(-0.2) + 0.4, ang_m(0.2) - 0.4, 10)
    c.add("poly", g, "steel", 1.5, 2, solid=False)
    post.append(("poly", g, belt_c))

    # ---- turrets (barrels point down / forward)
    def turret(x, y, r, mat, part, twin=True, length=14):
        c.add("ellipse", box(x, y, r + 2), "obsidian", 1, 1, "flat", solid=False)
        c.add("ellipse", box(x, y, r), mat, 4, r * 0.6, "dome", solid=False)
        c.add("ellipse", box(x - r * 0.3, y - r * 0.3, r * 0.25), "steel", 1, 1, "dome", solid=False)
        for dx in ((-2.5, 2.5) if twin else (0,)):
            c.add("line", [(x + dx, y), (x + dx, y + length)], "gunmetal", 5, 1, "flat", width=2)
            guns.append((x + dx, y + length - 1))
        post.extend([("ellipse", box(x, y, r + 2.5), part), ("rect", (x - 4, y, x + 4, y + length), part)])

    k = 0
    for side, sgn in ((0, -1), (1, 1)):
        for j, u in enumerate((0.44, 0.81)):
            a = ang_g(sgn * u)
            x, y = at(g_mid(a), a)
            turret(x, y, 7, "steel", tur[side * 2 + j], length=14)
    # bridge: canopy with frame, heavy twin cannon under it
    bx, by = at(g_mid(270) - 3, 270)
    c.add("ellipse", box(bx, by - 2, 17, 10), "gunmetal", 2, 3, "dome", solid=False)
    c.add("ellipse", box(bx, by - 3, 13, 7), "glass", 4, 4, "dome", solid=False)
    c.paint("line", [(bx, by - 10), (bx, by + 4)], "gunmetal", width=1)
    c.paint("line", [(bx - 13, by - 3), (bx + 13, by - 3)], "gunmetal", width=1)
    for dx in (-21, 21):
        c.add("ellipse", box(bx + dx, by - 2, 2.5), "red", 1, 1, "flat", solid=False)
    post.append(("ellipse", box(bx, by - 2, 19, 12), frame))  # a heavy frame: only the glass is soft
    post.append(("ellipse", box(bx, by - 3, 12, 6), ck))
    turret(bx, by + 14, 8, "gold", tur[4], length=18)
    # armored visor over the canopy's front half: shots from below can't reach the glass, blasts can
    c.add("poly", [(bx - 15, by - 4), (bx + 15, by - 4), (bx + 12, by + 3), (bx - 12, by + 3)], "steel", 3, 2, solid=False)
    for dx in (-8, 0, 8):
        c.paint("line", [(bx + dx, by - 3), (bx + dx, by + 2)], "obsidian", width=1)
    post.append(("poly", [(bx - 16, by - 5), (bx + 16, by - 5), (bx + 13, by + 4), (bx - 13, by + 4)], frame))
    # claw tip guns
    for side in (0, 1):
        _, pts = claw(side)
        x, y = pts[-4]
        guns.append((x, y + 4))
        post.append(("ellipse", box(x, y + 2, 5, 7), tips[side]))
        c.add("ellipse", box(x, y, 3), "red", 1, 1, "flat", solid=False)

    for kind, g, p in post:
        c.assign(kind, g, p)
    for _ in range(2):  # shave 1-px slivers: pixels touching the ship only by a corner fall off in game
        thin = [(x, y) for y in range(H) for x in range(W) if c.S[y][x] and sum(
            1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= x + dx < W and 0 <= y + dy < H and c.S[y + dy][x + dx]) <= 1]
        for x, y in thin:
            c.S[y][x], c.P[y][x], c.M[y][x], c.H[y][x] = False, 0, None, 0.0
    return c, guns


def preview(c, guns, path):
    import colorsys
    spr = c.render()
    n = len(c.parts)
    cols = [(235, 235, 235)] + [tuple(int(v * 255) for v in colorsys.hsv_to_rgb((i * 0.381966) % 1, .75, 1)) for i in range(1, n)]
    msk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = msk.load()
    plated = solid = 0
    for y in range(H):
        for x in range(W):
            if c.S[y][x]:
                solid += 1
                p = max(c.P[y][x], 1) - 1
                col = cols[p]
                if c.parts[p].get("armor"):
                    plated += 1
                    col = (150, 160, 175) if (x + y) % 3 else (90, 95, 110)
                if c.parts[p].get("explosive"):
                    col = (255, 60, 30) if (x // 2 + y // 2) % 2 else (255, 200, 40)
                px[x, y] = col + (255,)
    sheet = Image.new("RGBA", (W * 2 + 20, H * 2 + H + 60), (30, 36, 28, 255))
    sheet.alpha_composite(spr.resize((W * 2, H * 2), Image.NEAREST), (10, 10))
    sheet.alpha_composite(spr, (10, H * 2 + 30))
    sheet.alpha_composite(msk, (W + 10, H * 2 + 30))
    d = ImageDraw.Draw(sheet)
    for gx, gy in guns:
        d.rectangle((W + 10 + gx - 1, H * 2 + 30 + gy - 1, W + 10 + gx + 1, H * 2 + 30 + gy + 1), outline=(255, 40, 40))
    ref = Image.open(os.path.join(ROOT, "enemies", "warden", "sprite.png")).convert("RGBA")
    sheet.alpha_composite(ref, (W - 120, H * 2 + 30 + H - 120))
    d.text((12, H * 2 + 14), "game size (with a normal enemy for scale)", fill=(170, 180, 160))
    d.text((W + 12, H * 2 + 14), "parts: %d   tanks = checker, plates = grey (%d%%), guns = red (%d)"
           % (len(c.parts), round(100 * plated / solid), len(guns)), fill=(170, 180, 160))
    sheet.save(path)


if __name__ == "__main__":
    c, guns = build()
    preview(c, guns, os.path.join(ROOT, "docs", "todo", "sketches", "crescent_boss.png"))
    if len(sys.argv) > 1:
        c.save(sys.argv[1], "crescent", guns)
        import json
        jp = os.path.join(sys.argv[1], "crescent.json")
        d = json.load(open(jp))
        d["hull"] = 2  # every plain hull pixel takes 2 hits (enemies/README.md)
        json.dump(d, open(jp, "w"), indent="\t")
    print("boss written")
