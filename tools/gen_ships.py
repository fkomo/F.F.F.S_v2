"""Enemy ships in the hard-surface style (tools/hs.py): sprite + part mask + skeleton json.

Run:  python tools/gen_ships.py   (then open the project in the Godot editor once to import)
Front = bottom of the image: enemies fly down.
"""
import math
import os

import hs

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W = 120
C = (W - 1) / 2


def box(cx, cy, ax, ay=None):
    ay = ax if ay is None else ay
    return (cx - ax, cy - ay, cx + ax, cy + ay)


def pol(cx, cy, r, a_deg):
    a = math.radians(a_deg)
    return (cx + math.cos(a) * r, cy + math.sin(a) * r)


def arc_poly(r0, r1, a0, a1, cx=C, cy=C, n=12):
    return [pol(cx, cy, r1, a0 + (a1 - a0) * k / n) for k in range(n + 1)] + \
           [pol(cx, cy, r0, a1 - (a1 - a0) * k / n) for k in range(n + 1)]


def war_halo(R=55, hull="obsidian", alt="gunmetal", ring="crimson", dome="redglass", light="red",
             turrets=4, plates=28, dome_r=17):
    """Armoured saucer. Rim quarters carry lift + thrust, a gun turret on each quarter of the ring,
    the glass dome holds the crew (critical)."""
    c = hs.Canvas()
    core = c.part("hull")
    p_dome = c.part("dome", parent="hull", critical=0.5)
    rims = [c.part("rim_%d" % i, parent="hull", lift=1 / 4, thrust=1 / 4) for i in range(4)]
    tur = [c.part("turret_%d" % i, parent="hull") for i in range(turrets)]

    c.add("ellipse", box(C, C, R), hull, 5, 9, "dome")
    step = 360 / plates
    for i in range(plates):  # rim armour plates, alternating tone, seams, hatches
        if i % 2:
            c.paint("poly", arc_poly(R * 0.82, R, i * step, (i + 1) * step), alt)
        c.groove([pol(C, C, R * 0.82, i * step), pol(C, C, R - 1, i * step)], 1.0)
        if i % 3 == 0:
            c.add("rect", box(*pol(C, C, R * 0.9, (i + 0.5) * step), 1.5, 1.5), "obsidian", -0.8, 1, "flat", solid=False)
    c.add("ellipse", box(C, C, R * 0.81), None, -2.4, 1, "bevel", solid=False)
    c.add("ellipse", box(C, C, R * 0.71), "obsidian", -1.6, 1, "bevel", solid=False)  # light trench
    n_lights = plates // 2
    for i in range(n_lights):
        c.add("ellipse", box(*pol(C, C, R * 0.76, (i + 0.5) * 360 / n_lights), 1.6), light, 0.4, 1, "flat", solid=False)
    c.add("ellipse", box(C, C, R * 0.6), ring, 4.5, 2.5, "bevel", solid=False)
    for i in range(turrets * 2):
        a = 90 + (i + 0.5) * 360 / (turrets * 2)
        c.groove([pol(C, C, R * 0.45, a), pol(C, C, R * 0.59, a)], 0.9)
    for a in range(0, 360, 20):
        c.bolt(*pol(C, C, R * 0.53, a))
    c.add("ellipse", box(C, C, R * 0.44), hull, -1.2, 1, "bevel", solid=False)
    guns = []
    for i in range(turrets):
        a = 90 + i * 360 / turrets
        tx, ty = pol(C, C, R * 0.53, a)
        c.add("ellipse", box(tx, ty, 6), "obsidian", 1, 1, "flat", solid=False)
        c.add("ellipse", box(tx, ty, 5), hull, 3.5, 2.5, "dome", solid=False)
        c.add("line", [pol(C, C, R * 0.55, a), pol(C, C, R * 0.8, a)], alt, 5, 1, "flat", solid=False, width=2)
        c.add("ellipse", box(*pol(C, C, R * 0.8, a), 1), light, 0, 1, "flat", solid=False)
        guns.append(pol(C, C, R * 0.78, a))
    c.add("ellipse", box(C, C, dome_r + 2), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(C, C, dome_r), dome, 9, dome_r * 0.6, "dome", solid=False)
    for a in (45, 135, 225, 315):
        c.add("line", [pol(C, C, dome_r * 0.35, a), pol(C, C, dome_r, a)], hull, 0.8, 1, "flat", solid=False)

    for i, p in enumerate(rims):  # quarters centred on the turrets
        a = 90 + i * 90
        c.assign("poly", arc_poly(R * 0.7, R + 2, a - 45, a + 45), p)
    for i, p in enumerate(tur):
        a = 90 + i * 360 / turrets
        c.assign("ellipse", box(*pol(C, C, R * 0.53, a), 6.5), p)
        c.assign("line", [pol(C, C, R * 0.55, a), pol(C, C, R * 0.82, a)], p, width=4)
    c.assign("ellipse", box(C, C, dome_r + 0.5), p_dome)
    c.save(os.path.join(ROOT, "enemies", "war_halo"), "war_halo", guns)


def warden():
    """Octagonal fortress. Eight armour plates carry lift + thrust, four twin-barrel turrets,
    a gold reactor hatch in the middle that blows when hit."""
    c = hs.Canvas()
    c.part("deck")
    hatch = c.part("reactor", parent="deck", explosive=18)
    armor = [c.part("armor_%d" % k, parent="deck", lift=1 / 8, thrust=1 / 8) for k in range(8)]
    tur = [c.part("turret_%d" % k, parent="deck") for k in range(4)]

    oct_ = [pol(C, C, 52, 22.5 + k * 45) for k in range(8)]
    c.add("poly", oct_, "gunmetal", 5, 5, "bevel")
    c.add("poly", [pol(C, C, 40, 22.5 + k * 45) for k in range(8)], "steel", 2.5, 2, "bevel", solid=False)
    for k in range(8):
        c.groove([pol(C, C, 40, k * 45 + 22.5), pol(C, C, 51, k * 45 + 22.5)], 1.2)
    for k in range(8):
        a = k * 45
        c.paint("poly", arc_poly(41, 50, a - 14, a + 14), "crimson" if k in (2, 6) else "gunmetal")
    for k in range(8):  # deck panels: vents, hatches, seams
        a = k * 45
        c.groove([pol(C, C, 23, a), pol(C, C, 39, a)], 0.9)
        for j in range(4):
            c.groove([pol(C, C, 26 + j * 3, a + 10), pol(C, C, 26 + j * 3, a + 30)], 0.8)
        c.add("rect", box(*pol(C, C, 33, a - 20), 2.5, 2.5), "gunmetal", -0.8, 1, "flat", solid=False)
        c.bolt(*pol(C, C, 37, a - 32))
    c.add("poly", [pol(C, C, 22, 22.5 + k * 45) for k in range(8)], "obsidian", -1.5, 1, "bevel", solid=False)
    for k in range(4):  # reactor hatch petals
        a = 45 + k * 90
        c.add("poly", [(C, C), pol(C, C, 20, a - 40), pol(C, C, 20, a + 40)], "gold", 3, 3, "ridge", solid=False)
    c.add("ellipse", box(C, C, 5), "ember", 0, 1, "flat", solid=False)
    guns = []
    for a in (45, 135, 225, 315):
        tx, ty = pol(C, C, 40, a)
        c.add("ellipse", box(tx, ty, 8), "obsidian", 1, 1, "flat", solid=False)
        c.add("ellipse", box(tx, ty, 6.5), "steel", 4, 3, "dome", solid=False)
        for dx in (-2, 2):
            c.add("line", [(tx + dx, ty), (tx + dx, ty + 12)], "gunmetal", 5, 1, "flat", solid=False, width=2)
            guns.append((tx + dx, ty + 11))
    for k in range(16):
        c.bolt(*pol(C, C, 46, k * 22.5 + 11))

    for k, p in enumerate(armor):
        c.assign("poly", arc_poly(40.5, 60, k * 45 - 22.5, k * 45 + 22.5), p)
    c.assign("poly", [pol(C, C, 21, 22.5 + k * 45) for k in range(8)], hatch)
    for k, a in enumerate((45, 135, 225, 315)):
        tx, ty = pol(C, C, 40, a)
        c.assign("ellipse", box(tx, ty, 8), tur[k])
        c.assign("rect", (tx - 4, ty, tx + 4, ty + 13), tur[k])
    c.save(os.path.join(ROOT, "enemies", "warden"), "warden", guns)


def sym(left):
    """Left-half outline (top to bottom) -> full symmetric polygon."""
    return left + [(W - 1 - x, y) for x, y in reversed(left)]


def turret(c, x, y, r, mat, guns, twin=True, length=10):
    """Domed turret with barrels pointing down (the front); appends its muzzles to guns."""
    c.add("ellipse", box(x, y, r + 1.5), "obsidian", 1, 1, "flat", solid=False)
    c.add("ellipse", box(x, y, r), mat, 3.5, r * 0.6, "dome", solid=False)
    for dx in ((-2, 2) if twin else (0,)):
        c.add("line", [(x + dx, y), (x + dx, y + length)], "gunmetal", 4.5, 1, "flat", width=2)
        guns.append((x + dx, y + length - 1))


def hammer():
    """Heavy bomber. Four engines hang on the wings (a lost wing takes two with it),
    a chin turret, wing-tip guns, a bomb bay that blows, glass nose = crew (critical)."""
    c = hs.Canvas()
    c.part("hull")
    wl, wr = c.part("wing_l", parent="hull", lift=.5), c.part("wing_r", parent="hull", lift=.5)
    eng = [c.part("engine_%d" % i, parent=("wing_l" if i < 2 else "wing_r"), thrust=.25) for i in range(4)]
    nose = c.part("nose", parent="hull", critical=.5)
    bay = c.part("bomb_bay", parent="hull", explosive=22)
    tur = c.part("turret", parent="hull")
    guns = []
    c.add("poly", [(56, 38), (8, 48), (4, 54), (8, 58), (56, 62)], "gunmetal", 2.5, 3, mirror=True)
    c.paint("poly", [(14, 47), (8, 48), (4, 54), (8, 58), (14, 58)], "crimson", mirror=True)
    c.add("poly", [(53, 8), (36, 12), (35, 18), (53, 20)], "gunmetal", 2, 2, mirror=True)
    c.add("poly", sym([(57, 3), (52, 10), (49, 30), (50, 84), (54, 104), (59.5, 114)]), "gunmetal", 4, 5)
    for x in (20, 38):
        c.add("ellipse", box(x, 58, 4.5, 14), "steel", 3.5, 3, "dome", mirror=True)
        c.add("ellipse", box(x, 70, 3, 2), "obsidian", -1, 1, "flat", solid=False, mirror=True)
        c.add("ellipse", box(x, 45, 2.5, 1.5), "ember", 0, 1, "flat", solid=False, mirror=True)
    for x in range(12, 50, 6):
        c.groove([(x, 49), (x, 59)], mirror=True)
    for y in range(26, 96, 10):
        c.groove([(51, y), (68, y)])
    c.add("rect", box(C, 58, 5, 13), "obsidian", -1.5, 1, "bevel", solid=False)
    for y in range(48, 70, 4):
        c.add("rect", box(C, y + 2, 3.5, 1), "gold", 1, 1, "flat", solid=False)
    c.add("ellipse", box(C, 103, 5, 9), "glass", 4, 4, "dome", solid=False)
    c.groove([(55, 100), (64, 100)], 0.8)
    turret(c, C, 82, 5, "steel", guns)
    c.add("ellipse", box(C, 6, 2.5, 2.5), "red", 0, 1, "flat", solid=False)
    guns += [(6, 54), (113, 54), (C, 113)]

    c.assign("rect", (0, 36, 47, 64), wl)
    c.assign("rect", (72, 36, 119, 64), wr)
    for i, x in enumerate((20, 38, 81, 99)):
        c.assign("ellipse", box(x, 58, 5, 15), eng[i])
    c.assign("ellipse", box(C, 103, 5.5, 10), nose)
    c.assign("rect", box(C, 58, 5, 13), bay)
    c.assign("ellipse", box(C, 82, 6.5), tur)
    c.assign("rect", (56, 82, 63, 93), tur)
    c.save(os.path.join(ROOT, "enemies", "hammer"), "hammer", guns)


def strider():
    """Quad-rotor gunship. Each rotor pod carries a quarter of lift and thrust, so losing one
    pulls it toward that corner. Chin turret, guns on the front pods, fuel tank blows."""
    c = hs.Canvas()
    c.part("body")
    pods = [c.part("rotor_%d" % i, parent="body", lift=.25, thrust=.25) for i in range(4)]
    ck = c.part("cockpit", parent="body", critical=.5)
    tank = c.part("fuel", parent="body", explosive=14)
    tur = c.part("chin_turret", parent="body")
    guns = []
    P = [(24, 28), (95, 28), (24, 90), (95, 90)]
    for x, y in P:
        c.add("line", [(C, 59), (x, y)], "steel", 3, 2, width=7)
    c.add("poly", sym([(52, 22), (42, 32), (38, 60), (42, 86), (52, 98)]), "steel", 5, 6)
    c.paint("poly", sym([(52, 22), (42, 32), (44, 34), (54, 26)]), "gold")
    for x, y in P:
        c.add("ellipse", box(x, y, 17), "gunmetal", 3, 3, "bevel")
        c.add("ellipse", box(x, y, 13.5), "obsidian", -2.5, 1.5, "bevel", solid=False)
        for k in range(3):
            c.add("line", [(x, y), pol(x, y, 12.5, k * 120 + (x + y) * 3)], "steel", 3.5, 1, "flat", solid=False, width=2)
        c.add("ellipse", box(x, y, 3), "gold", 4, 2, "dome", solid=False)
        for k in range(8):
            c.bolt(*pol(x, y, 15.5, k * 45))
    for y in (40, 50, 70):
        c.groove([(41, y), (78, y)])
    c.add("rect", box(C, 60, 6, 5), "obsidian", -1, 1, "flat", solid=False)
    c.add("rect", box(C, 60, 4, 3), "acid", 0, 1, "flat", solid=False)
    c.add("ellipse", box(C, 84, 7, 6), "glass", 4, 4, "dome", solid=False)
    turret(c, C, 96, 5, "gold", guns, length=12)
    guns += [(24, 106), (95, 106)]

    for i, (x, y) in enumerate(P):
        c.assign("ellipse", box(x, y, 18), pods[i])
    c.assign("ellipse", box(C, 84, 7.5, 6.5), ck)
    c.assign("rect", box(C, 60, 6.5, 5.5), tank)
    c.assign("ellipse", box(C, 96, 6.5), tur)
    c.assign("rect", (56, 96, 63, 110), tur)
    c.save(os.path.join(ROOT, "enemies", "strider"), "strider", guns)


def kite():
    """Stealth flying wing: sawtooth trailing edge, dorsal engine humps, explosive core,
    guns on the wing tips and the nose."""
    c = hs.Canvas()
    c.part("hull")
    wl, wr = c.part("wing_l", parent="hull", lift=.5), c.part("wing_r", parent="hull", lift=.5)
    el, er = c.part("engine_l", parent="hull", thrust=.5), c.part("engine_r", parent="hull", thrust=.5)
    ck = c.part("cockpit", parent="hull", critical=.5)
    core = c.part("core", parent="hull", explosive=18)
    c.add("poly", sym([(59.5, 34), (48, 20), (38, 32), (26, 18), (3, 40), (6, 47), (59.5, 108)]), "obsidian", 4, 7)
    c.add("poly", sym([(59.5, 30), (52, 36), (50, 80), (59.5, 104)]), "obsidian", 2, 4, solid=False)
    c.add("ellipse", box(42, 50, 6.5, 16), "obsidian", 3, 4, "dome", mirror=True)
    c.add("rect", box(42, 36, 4, 1.5), "red", 0, 1, "flat", solid=False, mirror=True)
    c.add("rect", box(42, 63, 3.5, 2), "obsidian", -1.5, 1, "flat", solid=False, mirror=True)
    c.groove([(26, 20), (50, 92)], mirror=True)
    c.groove([(10, 42), (36, 30)], mirror=True)
    c.paint("poly", [(3, 40), (6, 47), (14, 50), (16, 38)], "crimson", mirror=True)
    for k in range(5):
        c.add("ellipse", box(*pol(C, 60, 9 + k * 6, 90), 0.8), "red", 0, 1, "flat", solid=False)
    c.add("rect", box(C, 58, 4, 9), "obsidian", -1.5, 1, "bevel", solid=False)
    c.add("ellipse", box(C, 86, 4, 7), "redglass", 3.5, 3, "dome", solid=False)
    guns = [(10, 47), (109, 47), (55, 100), (64, 100)]

    wing = [(0, 15), (34, 15), (34, 75), (0, 50)]
    c.assign("poly", wing, wl)
    c.assign("poly", c._mirror("poly", wing), wr)
    c.assign("ellipse", box(42, 50, 7, 17), el)
    c.assign("ellipse", box(77, 50, 7, 17), er)
    c.assign("ellipse", box(C, 86, 4.5, 7.5), ck)
    c.assign("rect", box(C, 58, 4.5, 9.5), core)
    c.save(os.path.join(ROOT, "enemies", "kite"), "kite", guns)


if __name__ == "__main__":
    war_halo()
    warden()
    hammer()
    strider()
    kite()
    print("ships written")
