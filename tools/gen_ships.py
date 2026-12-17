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


if __name__ == "__main__":
    war_halo()
    warden()
    print("ships written")
