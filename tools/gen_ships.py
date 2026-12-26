"""Enemy ships in the hard-surface style (tools/hs.py): sprite + part mask + skeleton json.

Run:  python tools/gen_ships.py [names]   (all without names; then open the project in the Godot editor once to import)
Front = bottom of the image: enemies fly down.
"""
import math
import os
import sys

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
    plate(c, "front_plate", "poly", arc_poly(R * 0.74, R + 2, 62, 118))
    plate(c, "side_plate", "poly", arc_poly(R * 0.74, R + 2, 152, 208), mirror=True)  # gaps on the diagonals
    plate(c, "rear_plate", "poly", arc_poly(R * 0.74, R + 2, 242, 298))
    c.save(os.path.join(ROOT, "enemies", "war_halo"), "war_halo", guns, spin=[0.3, 0.9])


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
    plate(c, "front_plate", "poly", arc_poly(41, 61, 65, 115))
    plate(c, "side_plate", "poly", arc_poly(41, 61, 155, 205), mirror=True)  # the turret corners stay bare
    plate(c, "rear_plate", "poly", arc_poly(41, 61, 245, 295))
    plate(c, "deck_plate", "poly", arc_poly(24, 39, 158, 202), mirror=True)  # from the front, the reactor stays open
    c.save(os.path.join(ROOT, "enemies", "warden"), "warden", guns, spin=[0.15, 0.45])


def plate(c, name, kind, g, armor=5, mirror=False, margin=3):
    """Armor plate: hands the pixels inside a shape to a new part with "armor" (hits per pixel;
    the game restyles it as riveted steel). It takes only pixels of the part most of the shape
    covers, its host (the plate's parent), and stays `margin` px clear of every other part, so it
    never cuts a joint between parts. See docs/enemy-design.md for the limits."""
    from collections import Counter
    for i, geom in enumerate([g] + ([c._mirror(kind, g)] if mirror else [])):
        m = c._mask(kind, geom, 1)
        cells = [(x, y) for y in range(c.h) for x in range(c.w) if m[y][x] and c.S[y][x]]
        host = Counter(max(c.P[y][x], 1) for x, y in cells).most_common(1)[0][0]

        def clear(x, y):
            for dy in range(-margin, margin + 1):
                for dx in range(-margin, margin + 1):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < c.w and 0 <= yy < c.h and c.S[yy][xx] and max(c.P[yy][xx], 1) != host:
                        return False
            return True

        take = [(x, y) for x, y in cells if max(c.P[y][x], 1) == host and clear(x, y)]
        assert take, "plate %s covers nothing" % name
        idx = c.part(name + (("_r" if i else "_l") if mirror else ""), parent=c.parts[host - 1]["name"], armor=armor)
        for x, y in take:
            c.P[y][x] = idx
        # host scraps the plate cut off from the rest of the host would fall away: plate them too
        seen, comps = set(), []
        for y in range(c.h):
            for x in range(c.w):
                if c.S[y][x] and max(c.P[y][x], 1) == host and (x, y) not in seen:
                    comp, stack = [], [(x, y)]
                    seen.add((x, y))
                    while stack:
                        px, py = stack.pop()
                        comp.append((px, py))
                        for qx, qy in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                            if 0 <= qx < c.w and 0 <= qy < c.h and (qx, qy) not in seen and c.S[qy][qx] \
                                    and max(c.P[qy][qx], 1) == host:
                                seen.add((qx, qy))
                                stack.append((qx, qy))
                    comps.append(comp)
        comps.sort(key=len)
        for comp in comps[:-1]:
            if any(c.P[qy][qx] == idx for px, py in comp
                   for qx, qy in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1))
                   if 0 <= qx < c.w and 0 <= qy < c.h):
                for px, py in comp:
                    c.P[py][px] = idx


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
    for x in (20, 38):  # armored engine cowlings, facing forward
        plate(c, "cowl_%d" % x, "rect", box(x, 68, 6, 6), mirror=True, margin=1)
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
    plate(c, "side_plate", "rect", (37, 51, 47, 67), mirror=True)  # between the rotor arms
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
    plate(c, "edge_plate", "poly", [(6, 46), (38, 80), (43, 75), (11, 42)], mirror=True)
    plate(c, "cowl", "ellipse", box(42, 60, 7, 8), mirror=True, margin=1)  # engine fronts
    plate(c, "tip", "poly", [(3, 40), (26, 18), (31, 25), (9, 45)], mirror=True)  # outer trailing edge
    c.save(os.path.join(ROOT, "enemies", "kite"), "kite", guns)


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


def small(c, size=74):
    """Cuts the canvas down to the size x size px around its centre."""
    a, b = (c.w - size) // 2, (c.w + size) // 2
    for k in "SHMP":
        setattr(c, k, [row[a:b] for row in getattr(c, k)[a:b]])
    c.w = c.h = size


def hexagon(x, y, rad, turn=0):
    return [pol(x, y, rad, turn + k * 60) for k in range(6)]


def hexcell(c, x, y, rad, mat, name, parent, **props):
    p = c.part(name, parent=parent, **props)
    c.add("poly", hexagon(x, y, rad), mat, 5, 3)
    c.assign("poly", hexagon(x, y, rad), p)
    return p


def face(c, name, x, y, rad, a0, a1, margin=0):
    plate(c, name, "poly", arc_poly(rad * .66, rad * 1.15, a0 - 15, a1 + 15, cx=x, cy=y), margin=margin)


def rift():
    """Two blades held by one small heart: cut a side off, or shoot the eye (critical)."""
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
    plate(c, "spine", "poly", [(42, 16), (27, 44), (33, 46), (46, 22)], mirror=True)
    plate(c, "tail", "poly", [(36, 74), (42, 92), (47, 94), (41, 74)], mirror=True)
    c.save(os.path.join(ROOT, "enemies", "rift"), "rift", [(53, 109), (66, 109), (24, 69), (95, 69)], face=True)


def eclipse():
    """Dagger through a hollow ring: shots pass through the gaps. Red gem = critical, the rear drive blows."""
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
    plate(c, "crest", "poly", arc_poly(34, 42, 185, 245, cy=54), mirror=True)  # outer half only: the ring stays whole
    c.save(os.path.join(ROOT, "enemies", "eclipse"), "eclipse", [(15, 72), (104, 72), (58, 112), (61, 112)], face=True)


def prism():
    """Crystal with four shards on thin links. Its heart blows."""
    c = hs.Canvas()
    c.part("crystal")
    top = pair(c, "shard_rear", parent="crystal", thrust=.5, lift=.25)
    low = pair(c, "shard_front", parent="crystal", lift=.25)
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
    plate(c, "fin", "poly", [(34, 5), (20, 26), (30, 46), (31, 22)], mirror=True)
    c.save(os.path.join(ROOT, "enemies", "prism"), "prism", [(27, 99), (92, 99), (C, 110), (C, 106)], face=True)


def triskel():
    """Three arms and no nose: spins as it flies. One arm lost makes it wobble, two bring it down."""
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
    c.save(os.path.join(ROOT, "enemies", "triskel"), "triskel", guns, spin=[0.6, 1.6])


def skew():
    """Lopsided: a big blade and a small pod with the fuel cell. Each lost side flies differently."""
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
    plate(c, "spine", "poly", [(56, 6), (36, 22), (25, 50), (31, 50), (40, 27), (55, 13)])
    plate(c, "guard", "poly", [(92, 14), (102, 44), (96, 70), (94, 62), (98, 44), (89, 22)])  # the pod's outside
    c.save(os.path.join(ROOT, "enemies", "skew"), "skew", [(43, 110), (41, 100), (96, 66), (94, 62)],
           face=True, front=[-1, 0], mirror=True)


def lantern():
    """Shield bearer: a big orb in an armored cage projects a field over the ships around it ("field": px).
    Open mouth at the bottom. Without the orb the field is gone; the ship flies on."""
    c = hs.Canvas(zoom=.75)
    c.part("yoke")
    arms = pair(c, "arm", parent="yoke", lift=.5, thrust=.2)
    drive = c.part("drive", parent="yoke", thrust=.6)
    orb = c.part("emitter", parent="yoke", field=150)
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
    guns = c.zoomed([pol(C, 60, 44, 108), pol(C, 60, 44, 72)])
    small(c, 90)
    c.save(os.path.join(ROOT, "enemies", "lantern"), "lantern", [(x - 15, y - 15) for x, y in guns], spin=[0.4, 1.2])


def liner():
    """Cargo ship, no guns: sealed hex containers ("cargo": what is in them), four outside and one in the middle.
    Engine behind, bow window in front (critical). Losing two outer containers brings it down."""
    hull, box_mat = "gunmetal", "obsidian"
    c = hs.Canvas()
    c.part("middle")
    R = 11  # a touch smaller than the spacing: the cells meet in a clean seam
    spots = [pol(C, 60, 19.4, k) for k in (30, 150, 210, 330)]
    rear, bow = pol(C, 60, 19.4, 270), pol(C, 60, 19.4, 90)
    for i, (x, y) in enumerate(spots):
        hexcell(c, x, y, R, box_mat, "box_%d" % i, "middle", lift=1 / 4, cargo="ammo")
    hexcell(c, *rear, R, hull, "engine", "middle", thrust=1)
    c.add("poly", hexagon(C, 60, R), hull, 5, 3)
    c.assign("poly", hexagon(C, 60, R), 1)
    hexcell(c, *bow, R, hull, "bow", "middle")
    for x, y in spots + [(C, 60)]:  # one slot each, nothing more
        c.add("rect", box(x, y, 3.5, 1), None, -1.5, 1, "flat", solid=False)
    c.assign("poly", hexagon(C, 60, 7), c.part("hold", parent="middle", cargo="prize"))
    x, y = rear
    c.add("rect", box(x, y - 6.5, 5, 2), "obsidian", -1.5, 1, "flat", solid=False)
    glow(c, "rect", box(x, y - 7, 3.5, .5), "ember")
    x, y = bow
    c.add("rect", box(x, y + 1, 5, 2), "glass", -1, 1, "flat", solid=False)
    c.assign("rect", box(x, y + 1, 5.5, 2.5), c.part("window", parent="bow", critical=.5))
    face(c, "face_0", *spots[0], R, -15, 75)
    face(c, "face_1", *spots[1], R, 105, 195)
    face(c, "bow_lip", *bow, R, 45, 135)
    face(c, "face_2", *spots[2], R, 165, 255)
    face(c, "face_3", *spots[3], R, -75, 15)
    small(c)
    c.save(os.path.join(ROOT, "enemies", "liner"), "liner", [])


def urchin():
    """Ball of twelve spines around an eye (critical). The spines are its shots (urchin.gd): a gun on every tip.
    The rim they grow from carries the lift."""
    c = hs.Canvas()
    c.part("hub")
    rims = [c.part("rim_%d" % k, parent="hub", lift=.25, thrust=.25) for k in range(4)]
    eye = c.part("eye", parent="hub", critical=.5)
    n, guns, spines = 12, [], []
    wedges = [[pol(C, C, 15, a - 6), pol(C, C, 22, a - 6), pol(C, C, 30, a - 8), pol(C, C, 34, a),
               pol(C, C, 30, a + 8), pol(C, C, 22, a + 6), pol(C, C, 15, a + 6)] for a in range(75, 435, 30)]
    for w in wedges:
        c.add("poly", w, "gunmetal", 4, 2)
    for i in range(n):
        t, tip = 90 + i * 360 / n, 54 if i % 2 == 0 else 47
        spines.append(c.part("spine_%d" % i, parent="rim_%d" % (((i + 1) // 3) % 4)))
        c.add("poly", [pol(C, C, 17, t - 17), pol(C, C, 30, t - 7), pol(C, C, tip, t - 1), pol(C, C, tip, t + 1),
                       pol(C, C, 30, t + 7), pol(C, C, 17, t + 17)], "chitin", 5, 4, "ridge")
        c.paint("poly", [pol(C, C, tip - 10, t - 5), pol(C, C, tip, t - 1), pol(C, C, tip, t + 1), pol(C, C, tip - 10, t + 5)], "ivory")
        guns.append(pol(C, C, tip - 2, t))
    c.add("ellipse", box(C, C, 21), "chitin", 6, 9, "dome")
    for i in range(n):  # sockets the spines grow from
        glow(c, "ellipse", box(*pol(C, C, 16.5, 90 + i * 360 / n), 1.4), "acid")
    c.add("ellipse", box(C, C, 10.5), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, C, 7), "acid")
    for i, p in enumerate(spines):
        c.assign("poly", arc_poly(20, 60, 75 + i * 30, 105 + i * 30), p)
    for k, p in enumerate(rims):
        c.assign("poly", arc_poly(11.5, 21.2, 45 + k * 90, 135 + k * 90), p)
    c.assign("ellipse", box(C, C, 11.5), 1)
    c.assign("ellipse", box(C, C, 8), eye)
    for i, w in enumerate(wedges):  # armour between the spines, on the rim; their roots stay bare
        c.assign("poly", w, rims[i // 3 if i % 3 < 2 else (i // 3 + 1) % 4])
        plate(c, "wedge_%d" % i, "poly", w, margin=0)
    c.save(os.path.join(ROOT, "enemies", "urchin"), "urchin", guns, spin=[0.25, 0.7])


def wasp():
    """What the Hive launches: 30 px, one gun in the sting."""
    c = hs.Canvas(30, 30)
    c.part("body")
    w = pair(c, "wing", parent="body", lift=.5, thrust=.5)
    sting = c.part("sting", parent="body")
    c.add("poly", [(13, 8), (3, 4), (3, 14), (12, 17)], "obsidian", 3, 3, "ridge", mirror=True)
    c.add("poly", [(14.5, 3), (10, 11), (11, 19), (14, 27), (15, 27), (18, 19), (19, 11)], "gold", 5, 4, "ridge")
    for y in (10, 14):
        c.paint("line", [(9, y), (20, y)], "obsidian")
    glow(c, "ellipse", box(14.5, 19, 1.5), "magenta")
    both(c, "rect", (0, 0, 9, 29), w)
    c.assign("rect", (0, 21, 29, 29), sting)
    c.save(os.path.join(ROOT, "enemies", "hive"), "wasp", [(14.5, 25)], own=True, face=True)
    return c.render()


def hive():
    """Honeycomb carrier: six cells with a wasp each (a tank until hive.gd launches it), round the dome with the
    queen (critical). What fills a cell goes with its wasp and leaves an open ring. The cells carry the lift."""
    bug = wasp()
    c = hs.Canvas()
    c.part("comb")
    queen = c.part("queen", parent="comb", critical=.5)
    at = [pol(C, C, 34, 30 + k * 60) for k in range(6)]
    cells = [c.part("cell_%d" % k, parent="comb", lift=1 / 6, thrust=1 / 6) for k in range(6)]
    wasps = [c.part("wasp_%d" % k, parent="cell_%d" % k, explosive=11) for k in range(6)]
    # shells along the two outer sides of each cell, and a little round the corners (83 deg: a third of the next side)
    shells = [[pol(x, y, r, 30 + k * 60 + d) for r, d in [(20, -83), (22.5, -60), (22.5, 0), (22.5, 60), (20, 83),
                                                          (14, 83), (15, 60), (15, 0), (15, -60), (14, -83)]]
              for k, (x, y) in enumerate(at)]
    for (x, y), shell in zip(at, shells):
        c.add("poly", shell, "gunmetal", 4, 2)
        c.add("poly", hexagon(x, y, 19.5, 30), "gold", 5, 3)
        c.add("poly", hexagon(x, y, 14.5, 30), "obsidian", -4, 2, solid=False)
    c.add("poly", hexagon(C, C, 20, 30), "gunmetal", 8, 5)
    c.add("ellipse", box(C, C, 11), "obsidian", -2, 1, "flat", solid=False)
    c.add("ellipse", box(C, C, 9.5), "redglass", 6, 6, "dome", solid=False)
    for k in range(6):
        glow(c, "ellipse", box(*pol(C, C, 14.5, k * 60), 1.2), "ember")
    for (x, y), shell, cell, w in zip(at, shells, cells, wasps):
        c.assign("poly", shell, cell)
        c.assign("poly", hexagon(x, y, 20.5, 30), cell)
        c.assign("poly", hexagon(x, y, 13.5, 30), w)
    c.assign("poly", hexagon(C, C, 19, 30), 1)
    c.assign("ellipse", box(C, C, 10), queen)
    for k, shell in enumerate(shells):  # an armoured shell outside every cell; the notches between them stay bare
        plate(c, "shell_%d" % k, "poly", shell, margin=1)

    def fill(im):  # the wasps, cut to their cells
        for (x, y), w in zip(at, wasps):
            for by in range(30):
                for bx in range(30):
                    px, py = round(x - 14.5) + bx, round(y - 14.5) + by
                    if bug.getpixel((bx, by))[3] and 0 <= px < 120 and 0 <= py < 120 and c.P[py][px] == w:
                        im.putpixel((px, py), bug.getpixel((bx, by)))
    c.save(os.path.join(ROOT, "enemies", "hive"), "hive", [], over=fill, spin=[0.15, 0.45])


def maw():
    """Skull with a burning throat (tank), covered by two plated jaws that are bodies of their own (jaw, the left
    one; maw.gd mirrors, places and swings them round HINGE)."""
    c = hs.Canvas()
    c.part("skull")
    pods = pair(c, "pod", parent="skull", lift=.5, thrust=.5)
    throat = c.part("throat", parent="skull", explosive=12)
    c.add("poly", sym([(40, 40), (45, 74), (C, 84)]), "obsidian", 2, 3)
    for k in range(3):
        c.add("ellipse", box(C, 60, 15 - k * 3), "gunmetal" if k % 2 == 0 else "obsidian", -1, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, 60, 7), "ember")
    c.add("poly", sym([(46, 8), (30, 18), (28, 34), (42, 44)]), "gunmetal", 11, 6)
    c.add("ellipse", box(37, 32, 6), "steel", 3, 3, "dome", solid=False, mirror=True)
    glow(c, "rect", (49, 9, 70, 11), "ember")
    glow(c, "rect", (46, 30, 51, 32), "red", mirror=True)
    c.groove([(C, 14), (C, 40)])
    both(c, "rect", (0, 0, 43, 46), pods)
    c.assign("ellipse", box(C, 60, 10), throat)
    plate(c, "brow", "poly", [(47, 14), (57, 14), (57, 27), (47, 27)], mirror=True, margin=2)
    c.save(os.path.join(ROOT, "enemies", "maw"), "maw", [(C, 61)], face=True)

    c = hs.Canvas(60, 104)
    c.part("hinge")
    jaw = c.part("jaw", parent="hinge")
    c.add("poly", [(33, 8), (19, 20), (13, 44), (22, 70), (41, 90), (54, 94), (52, 78), (55, 66), (51, 54), (55, 42),
                   (51, 30), (54, 16)], "crimson", 9, 9, "ridge")
    glow(c, "line", [(44, 34), (43, 54), (48, 76)], "ember", width=1)
    c.add("ellipse", box(33, 16, 7), "steel", 3, 3, "dome", solid=False)
    c.assign("rect", (0, 0, 59, 103), jaw)
    c.assign("ellipse", box(33, 16, 10), 1)
    plate(c, "guard", "poly", [(12, 26), (11, 46), (20, 72), (40, 93), (56, 97), (55, 85), (44, 81), (30, 66), (22, 46), (23, 28)],
          margin=1)
    c.save(os.path.join(ROOT, "enemies", "maw"), "jaw", [], own=True)


def serpent():
    """A chain of bodies (serpent.gd): the head, and the links that follow it: gun, plate, tank, tail."""
    folder, S, m = os.path.join(ROOT, "enemies", "serpent"), 56, 27.5

    def s(left):
        return left + [(S - 1 - x, y) for x, y in reversed(left)]
    c = hs.Canvas(S, S)
    c.part("skull", critical=.6)
    fins = pair(c, "fin", parent="skull", lift=.5, thrust=.5)
    fangs = pair(c, "fang", parent="skull")
    c.add("poly", s([(20, 6), (12, 18), (10, 32), (17, 44), (24, 52)]), "teal", 7, 9, "ridge")
    c.add("poly", [(12, 16), (3, 8), (6, 28), (12, 34)], "gold", 4, 3, "ridge", mirror=True)
    c.add("poly", [(17, 42), (15, 54), (22, 49)], "gold", 4, 3, "ridge", mirror=True)
    glow(c, "poly", [(15, 28), (21, 33), (21, 37), (16, 34)], "ember", mirror=True)
    c.groove([(m, 8), (m, 26)])
    both(c, "rect", (0, 0, 12, 36), fins)
    both(c, "poly", [(12, 45), (21, 45), (23, 55), (12, 55)], fangs)
    plate(c, "brow", "poly", [(20, 8), (25, 8), (25, 22), (14, 22), (14, 18)], mirror=True, margin=2)
    plate(c, "horn", "poly", [(2, 6), (10, 13), (10, 32), (5, 28)], mirror=True, margin=2)  # outside of the fins
    c.save(folder, "serpent", [(17, 51), (38, 51)])

    for kind in ("gun", "plate", "tank", "tail"):
        c = hs.Canvas(S, S)
        c.part("hull")
        if kind == "tail":
            c.add("poly", s([(24, 9), (20, 20), (18, 34), (22, 46)]), "teal", 6, 7, "ridge")
            c.add("poly", [(21, 21), (8, 8), (13, 34), (20, 32)], "gold", 4, 3, "ridge", mirror=True)
            plate(c, "vane", "poly", [(7, 7), (13, 12), (13, 32), (12, 34)], mirror=True)
            plate(c, "scale", "poly", [(20, 37), (35, 37), (34, 41), (21, 41)])
            glow(c, "line", [(m, 14), (m, 30)], "ember", width=2)
            c.save(folder, kind, [], own=True)
            continue
        c.add("poly", s([(20, 9), (13, 20), (14, 36), (21, 45)]), "teal", 7, 8, "ridge")
        c.add("rect", (22, 5, 33, 11), "gunmetal", 2, 2)
        c.add("poly", [(14, 20), (5, 15), (7, 27), (14, 33)], "gold", 4, 3, "ridge", mirror=True)
        fins = pair(c, "fin", parent="hull")
        both(c, "rect", (0, 12, 12, 34), fins)
        guns = []
        if kind == "gun":
            t = c.part("turret", parent="hull")
            c.add("ellipse", box(m, 26, 8), "obsidian", 1, 1, "flat", solid=False)
            c.add("ellipse", box(m, 26, 6.5), "gunmetal", 4, 4, "dome", solid=False)
            glow(c, "ellipse", box(m, 24, 1.5), "ember")
            for x in (24, 30):
                c.add("line", [(x, 26), (x, 40)], "steel", 5, 1, "flat", width=2)
                guns.append((x, 39))
            c.assign("ellipse", box(m, 26, 8), t)
            c.assign("rect", (22, 26, 33, 41), t)
            plate(c, "scale", "poly", [(18, 11), (12, 20), (13, 36), (18, 42), (18, 36), (16, 32), (16, 20), (21, 14), (21, 11)],
                mirror=True, margin=1)
            for fin, side in zip(fins, "lr"):  # these cover the whole flank: the fins hang on them, not on the hull
                c.parts[fin - 1]["parent"] = "scale_" + side
        elif kind == "tank":
            t = c.part("cell", parent="hull", explosive=12)
            c.add("ellipse", box(m, 27, 9, 11), "obsidian", -2, 1, "flat", solid=False)
            glow(c, "ellipse", box(m, 27, 7, 9), "ember")
            for y in (24, 31):
                c.paint("line", [(18, y), (37, y)], "obsidian", width=2)
            c.assign("ellipse", box(m, 27, 8, 10), t)  # its sides stay bare: the easy place to cut the chain
        else:
            plate(c, "scale", "poly", [(20, 17), (17, 22), (17, 34), (20, 38), (23, 38), (23, 17)], mirror=True, margin=2)
            glow(c, "line", [(m, 16), (m, 38)], "ember", width=2)
        plate(c, "fin_plate", "poly", [(3, 13), (10, 16), (10, 32), (5, 29)], mirror=True, margin=2)
        c.save(folder, kind, guns, own=True)


def lancer():
    """A drill with three engines behind it (lancer.gd). The edges of the drill and the shoulders are armoured, the rear is bare."""
    c = hs.Canvas()
    c.part("hull")
    fins = pair(c, "fin", parent="hull", lift=.5)
    eng = [c.part("engine_%d" % i, parent="hull", thrust=1 / 3) for i in range(3)]
    tank = c.part("fuel", parent="hull", explosive=13)
    drill = c.part("drill", parent="hull")
    c.add("poly", [(48, 30), (26, 14), (30, 42), (48, 58)], "crimson", 5, 5, "ridge", mirror=True)
    for x in (47, C):
        c.add("rect", (x - 6, 6, x + 6, 28), "gunmetal", 5, 3, mirror=x != C)
        glow(c, "rect", (x - 3, 6, x + 3, 11), "ember", mirror=x != C)
    c.add("poly", sym([(46, 22), (42, 44), (46, 66), (52, 72)]), "obsidian", 7, 6)
    glow(c, "ellipse", box(C, 44, 5, 8), "ember")
    c.add("poly", sym([(41, 62), (40, 72), (C, 116)]), "steel", 11, 12, "ridge")
    for y in (70, 79, 88, 97):  # the drill's thread
        w = (116 - y) * 0.42
        c.groove([(C - w, y - 3), (C + w, y + 5)], 2, 2)
    both(c, "poly", [(44, 24), (20, 8), (24, 48), (42, 60)], fins)
    for i, x in enumerate((47, C, W - 1 - 47)):
        c.assign("rect", (x - 6, 5, x + 6, 21), eng[i])
    c.assign("ellipse", box(C, 44, 6, 9), tank)
    c.assign("rect", (30, 66, 89, 119), drill)
    plate(c, "edge", "poly", [(38, 71), (45, 71), (59, 103), (59, 118)], mirror=True, margin=1)
    plate(c, "shoulder", "poly", [(24, 10), (27, 14), (32, 41), (44, 55), (44, 60), (28, 44)], mirror=True, margin=1)
    c.save(os.path.join(ROOT, "enemies", "lancer"), "lancer", [])


def wraith():
    """Manta that fades out (wraith.gd). Two guns under the reactor (critical); each wing is half its lift."""
    c = hs.Canvas()
    c.part("spine")
    wings = pair(c, "wing", parent="spine", lift=.5, thrust=.5)
    eye = c.part("reactor", parent="spine", critical=.5)
    guns = pair(c, "gun", parent="spine")
    c.add("poly", sym([(56, 12), (44, 26), (22, 32), (3, 62), (10, 60), (16, 74), (26, 66), (34, 84), (44, 74), (51, 98),
                       (C, 112)]), "violet", 8, 12, "ridge")
    c.add("poly", sym([(56, 22), (50, 40), (50, 70), (56, 92)]), "obsidian", 5, 5, "ridge", solid=False)
    c.groove([(44, 32), (22, 50), (14, 66)], mirror=True)
    c.groove([(46, 44), (36, 60), (34, 76)], mirror=True)
    glow(c, "line", [(47, 30), (28, 42), (10, 58)], "magenta", mirror=True)
    glow(c, "poly", [(52, 74), (57, 80), (57, 86), (53, 82)], "magenta", mirror=True)
    glow(c, "ellipse", box(C, 46, 4, 7), "magenta")
    both(c, "poly", [(47, 0), (47, 88), (0, 100), (0, 20)], wings)
    both(c, "poly", [(48, 74), (58, 74), (58, 96), (48, 96)], guns)
    c.assign("ellipse", box(C, 46, 5, 8), eye)
    plate(c, "claw", "poly", [(2, 66), (10, 62), (16, 77), (26, 69), (34, 87), (45, 77), (45, 68), (35, 77), (27, 60), (17, 67),
                               (12, 54), (2, 58)], mirror=True)
    c.save(os.path.join(ROOT, "enemies", "wraith"), "wraith", [(54, 82), (65, 82), (54, 90), (65, 90)], face=True)


def lodestone():
    """A dark core (critical) in a gold ring with a magnet pole at either end (lodestone.gd): the guns sit on the poles."""
    c = hs.Canvas()
    c.part("shell")
    ring = pair(c, "ring", parent="shell", lift=.5, thrust=.5)
    poles = c.part("pole_l", parent="ring_l"), c.part("pole_r", parent="ring_r")
    core = c.part("core", parent="shell", critical=.5)
    c.add("ring", box(C, C, 54, 30), "gold", 5, 3, width=10)
    for k in range(12):
        x, y = C + math.cos((k + .5) * math.pi / 6) * 49, C + math.sin((k + .5) * math.pi / 6) * 25
        glow(c, "ellipse", box(x, y, 1.5), "magenta")
    at = [(18, 34), (101, 85)]
    for x, y in at:
        c.add("ellipse", box(x, y, 11), "gunmetal", 6, 5, "dome")
        glow(c, "ellipse", box(x, y, 3.5), "magenta")
    c.add("ellipse", box(C, C, 24), "violet", 8, 8, "dome")
    c.add("ellipse", box(C, C, 16), "obsidian", -5, 2, "flat", solid=False)
    glow(c, "ellipse", box(C, C, 8), "magenta")
    c.add("ellipse", box(C, C, 4), "obsidian", -1, 1, "flat", solid=False)
    c.assign("rect", (0, 0, C, 119), ring[0])
    c.assign("rect", (C, 0, 119, 119), ring[1])
    c.assign("ellipse", box(C, C, 24), 1)
    for (x, y), p in zip(at, poles):
        c.assign("ellipse", box(x, y, 11), p)
    c.assign("ellipse", box(C, C, 9), core)
    lower = [(C + math.cos(math.radians(k)) * 58, C + math.sin(math.radians(k)) * 34) for k in range(100, 194, 6)]
    inner = [(C + math.cos(math.radians(k)) * 38, C + math.sin(math.radians(k)) * 17) for k in range(190, 96, -6)]
    plate(c, "band", "poly", lower + inner, margin=2)
    plate(c, "band_r", "poly", [(W - 1 - x, W - 1 - y) for x, y in lower + inner], margin=2)
    plate(c, "cheek", "poly", arc_poly(17, 26, 148, 212), mirror=True, margin=2)
    c.save(os.path.join(ROOT, "enemies", "lodestone"), "lodestone", at + [(x, y + 6) for x, y in at], spin=[.2, .5])


def facet():
    """Two mirrors in front of a small ship (facet.gd). "glass": the way each mirror faces; shots glance off that side."""
    c = hs.Canvas()
    c.part("hull")
    arms = pair(c, "arm", parent="hull", lift=.3, thrust=.1)
    glass = [c.part("mirror_l", parent="arm_l", lift=.2, glass=[-.82, .57]),
             c.part("mirror_r", parent="arm_r", lift=.2, glass=[.82, .57])]
    core = c.part("core", parent="hull", critical=.5)
    drive = c.part("drive", parent="hull", thrust=.8)
    muzzle = c.part("lance", parent="hull")
    c.add("poly", sym([(52, 8), (44, 24), (48, 60), (54, 74)]), "obsidian", 7, 7, "ridge")
    c.add("line", [(50, 40), (28, 58)], "gunmetal", 3, 2, width=6, mirror=True)
    c.add("line", [(52, 60), (42, 80)], "gunmetal", 3, 2, width=6, mirror=True)
    c.add("rect", (56, 66, 63, 88), "gunmetal", 4, 2)
    glow(c, "rect", (58, 84, 61, 87), "plasma")
    c.add("poly", [(4, 38), (12, 34), (55, 94), (54, 110), (50, 108)], "steel", 4, 3, mirror=True)  # the frames
    c.add("poly", [(8, 42), (13, 39), (53, 96), (52, 104)], "glass", 5, 3, solid=False, mirror=True)
    for t in (.25, .5, .75):
        x, y = 8 + 44 * t, 38 + 62 * t
        c.groove([(x - 3, y + 4), (x + 7, y - 4)], mirror=True)
    c.add("ellipse", box(C, 40, 9.5), "obsidian", -2, 1, "flat", solid=False)
    glow(c, "ellipse", box(C, 40, 6.5), "plasma")
    glow(c, "rect", (54, 11, 65, 13), "plasma")
    both(c, "line", [(47, 42), (28, 58)], arms, width=8)
    both(c, "line", [(48, 66), (42, 80)], arms, width=8)
    both(c, "poly", [(0, 34), (12, 30), (57, 92), (57, 116), (48, 112)], glass)
    c.assign("rect", (56, 74, 63, 90), muzzle)
    c.assign("ellipse", box(C, 40, 7.5), core)
    c.assign("rect", (50, 6, 69, 18), drive)
    plate(c, "keel", "rect", (50, 54, 69, 70), margin=2)
    plate(c, "shoulder", "poly", [(52, 18), (44, 24), (46, 40), (50, 34), (54, 29), (56, 18)], mirror=True, margin=1)
    plate(c, "tip", "poly", [(2, 36), (13, 32), (21, 46), (12, 54)], mirror=True, margin=1)  # upper end of each mirror
    c.save(os.path.join(ROOT, "enemies", "facet"), "facet", [(58, 85), (61, 85), (58, 81), (61, 81)], face=True)


def gemini():
    """One of the twins, the left one (gemini.gd makes the other of the mirrored copy). The emitter on its right holds the wire."""
    c = hs.Canvas(56, 100)
    c.part("hull")
    horns = c.part("horn_t", parent="hull", lift=.5, thrust=.5), c.part("horn_b", parent="hull", lift=.5, thrust=.5)
    core = c.part("core", parent="hull", critical=.5)
    em = c.part("spark", parent="hull")
    c.add("poly", [(30, 4), (14, 16), (5, 42), (8, 70), (24, 96), (22, 74), (30, 62), (36, 50), (30, 38), (24, 26)],
          "gold", 7, 8, "ridge")
    c.add("poly", [(20, 34), (38, 40), (44, 50), (38, 60), (20, 66)], "obsidian", 5, 4)
    c.add("ellipse", box(43, 50, 6), "steel", 4, 3, "dome")
    glow(c, "ellipse", box(44, 50, 3.5), "magenta")
    glow(c, "ellipse", box(28, 50, 4), "magenta")
    c.groove([(20, 18), (12, 42), (15, 72)])
    c.assign("rect", (0, 0, 55, 33), horns[0])
    c.assign("rect", (0, 67, 55, 99), horns[1])
    c.assign("ellipse", box(28, 50, 5), core)
    c.assign("ellipse", box(44, 50, 6.5), em)
    plate(c, "edge", "poly", [(3, 34), (13, 34), (13, 66), (3, 66)], margin=1)
    plate(c, "blade_t", "poly", [(30, 2), (12, 15), (4, 33), (12, 33), (20, 20), (30, 10)], margin=1)
    plate(c, "blade_b", "poly", [(4, 67), (13, 67), (18, 80), (24, 90), (26, 99), (8, 80)], margin=1)
    c.save(os.path.join(ROOT, "enemies", "gemini"), "gemini", [])


def colony():
    """Seven cells on necks, a nucleus with a gun in each (colony.gd). It dies with the middle one (critical); a cell that comes
    off with a live nucleus flies on. No lift: it doesn't stall."""
    c = hs.Canvas()
    c.part("middle")
    core = c.part("nucleus", parent="middle", critical=.5)
    at = [(*pol(C, C, d, a), r) for a, d, r in ((20, 42, 14), (78, 43, 13), (140, 43, 14), (196, 44, 12), (255, 42, 14), (318, 43, 13))]
    for x, y, _ in at:
        c.add("line", [(C, C), (x, y)], "teal", 3, 3, width=9)
    guns, cells = [], []
    for i, (x, y, r) in enumerate([(C, C, 17)] + at):
        c.add("ellipse", box(x, y, r), "teal", 7, 8, "dome")
        c.add("ellipse", box(x, y, r * .55), "obsidian", -3, 1, "flat", solid=False)
        glow(c, "ellipse", box(x, y, r * .36), "acid")
        for k in range(5):
            c.bolt(*pol(x, y, r * .78, k * 72 + i * 25))
    for i, (x, y, r) in enumerate(at):
        cells.append(c.part("cell_%d" % i, parent="middle", thrust=1 / 6))
        n = c.part("nucleus_%d" % i, parent="cell_%d" % i)
        c.assign("line", [(C, C), (x, y)], cells[-1], width=11)
        c.assign("ellipse", box(x, y, r + 2), cells[-1])
        c.assign("ellipse", box(x, y, r * .55), n)
        guns.append((x, y))
    guns.append((C, C))
    c.assign("ellipse", box(C, C, 18), 1)
    c.assign("ellipse", box(C, C, 9), core)
    for i, (x, y, r) in enumerate(at):  # a shell on the outer side of every cell
        t = math.degrees(math.atan2(y - C, x - C))
        plate(c, "shell_%d" % i, "poly", arc_poly(r * .62, r * 1.2, t - 112, t + 112, cx=x, cy=y, n=20), margin=1)
    for i in range(6):  # and between the necks
        a = [20, 78, 140, 196, 255, 318, 380][i:i + 2]
        plate(c, "guard_%d" % i, "poly", arc_poly(11.5, 19, a[0] + 19, a[1] - 19), margin=1)
    c.save(os.path.join(ROOT, "enemies", "colony"), "colony", guns, spin=[.12, .35])


SHIPS = [war_halo, warden, hammer, strider, kite, rift, eclipse, prism, triskel, skew, lantern, liner, urchin, hive, maw, serpent,
         lancer, wraith, lodestone, facet, gemini, colony]

if __name__ == "__main__":
    for ship in SHIPS:
        if not sys.argv[1:] or ship.__name__ in sys.argv[1:]:
            ship()
    print("ships written")
