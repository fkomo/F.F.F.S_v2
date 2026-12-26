"""Planes for the player next to the Classic and the Talon (hard-surface style, 64x64, nose up), chosen in the pause menu:
Warbird, Biplane, Jumbo, Seaplane and Shuttle. The first seven parts are those of player/player.json, in its order.

Run:  python tools/planes.py [name ...]   -> player/<name>/ (sprite.png, parts.png, <name>.json); no name: all of them
"""
import os
import sys

import hs
from gen_ships import box
from talon import C, W, sym

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "player")


def plane(engine_on="hull", thrust=0.5):
    """An empty canvas with the parts every player ship has, as [canvas, wings, engines, cockpit, reactor].
    engine_on: what the engines hang on, "hull" or "wing". thrust: share of each."""
    c = hs.Canvas(W, W)
    c.part("hull")
    wings = [c.part("wing_" + s, parent="hull", lift=0.5) for s in "lr"]
    engines = [c.part("engine_" + s, parent=engine_on if engine_on == "hull" else "wing_" + s, thrust=thrust) for s in "lr"]
    return c, wings, engines, c.part("cockpit", parent="hull", critical=0.5), c.part("reactor", parent="hull", explosive=8)


def halves(c, kind, g, pair):
    """Assigns a shape on the left to the first part of the pair, its mirror image to the second."""
    c.assign(kind, g, pair[0])
    c.assign(kind, c._mirror(kind, g), pair[1])


def warbird():
    """Propeller fighter: long cowling, elliptical wings with stripes, bubble canopy."""
    c, wings, engines, ck, re = plane()
    wing = [(28, 19), (17, 20), (8, 22.5), (3, 26), (2, 29), (5, 32), (12, 35), (20, 37), (28, 38)]
    c.add("poly", wing, "olive", 2.5, 3, mirror=True)
    for x in (11, 15):  # stripes round the wings
        c.paint("rect", (x, 18, x + 1, 38), "white", mirror=True)
    c.paint("rect", (13, 18, 14, 38), "obsidian", mirror=True)
    c.paint("poly", [(8, 22), (0, 24), (0, 34), (6, 33)], "scarlet", mirror=True)
    c.groove([(5, 30), (20, 34)], mirror=True)
    for x in (19, 21):  # guns in the leading edge
        c.add("rect", (x, 15, x, 21), "gunmetal", 2, 1, "flat", mirror=True)
    c.add("poly", [(30, 50), (22, 51), (19, 54), (21, 57), (30, 58)], "olive", 2, 2, mirror=True)
    c.add("poly", sym([(31.5, 5), (27, 6), (25.5, 10), (25.5, 20), (26.5, 34), (28.5, 48), (30, 61), (31.5, 62)]), "olive", 3.5, 4, "dome")
    c.paint("poly", sym([(31.5, 5), (27, 6), (25.5, 10), (25.5, 13), (31.5, 13)]), "scarlet")
    c.paint("rect", (30, 13, 33, 22), "obsidian")  # no glare in front of the canopy
    for y in (14, 16, 18):  # exhaust stubs
        c.add("rect", (25, y, 26, y), "gunmetal", 1, 1, "flat", mirror=True)
    c.add("ellipse", box(C, 4.5, 2.5, 3.5), "canary", 3, 2.5, "dome")
    c.paint("rect", (28, 45, 35, 46), "white")
    c.add("rect", (31, 49, 32, 62), "scarlet", 2, 1, "flat")  # fin
    c.add("ellipse", box(C, 28, 3, 6), "glass", 2.5, 2.5, "dome", solid=False)
    c.groove([(29, 26), (34, 26)], 0.8)
    c.groove([(29, 30), (34, 30)], 0.8)
    c.add("ellipse", box(C, 39, 1.5, 2), "ember", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 15, 25, 39), wings)
    halves(c, "rect", (24, 6, 29, 19), engines)
    c.assign("ellipse", box(C, 28, 3.5, 6.5), ck)
    c.assign("ellipse", box(C, 39, 2, 2.5), re)
    return c, [(C, 1), (19, 16), (44, 16)], [31, 61], [[31.5, 3, 12]]


def biplane():
    """Stunt biplane: two wings with struts, radial engine, the pilot's head in an open cockpit."""
    c, wings, engines, ck, re = plane()
    c.add("poly", [(28, 24), (9, 24), (6, 26), (5, 29), (7, 32), (12, 34), (28, 34)], "canary", 1.5, 2, mirror=True)  # lower wing
    c.groove([(8, 31), (27, 31)], 0.8, mirror=True)
    c.add("poly", [(30, 49), (23, 50), (20, 53), (22, 57), (30, 58)], "scarlet", 2, 2, mirror=True)
    c.paint("poly", [(23, 50), (20, 53), (22, 57), (24, 57), (24, 50)], "white", mirror=True)
    c.add("poly", sym([(31.5, 8), (27, 9), (26, 14), (26.5, 34), (28.5, 48), (30, 60), (31.5, 61)]), "scarlet", 3, 4, "dome")
    c.add("poly", [(32, 13), (8, 13), (3, 15), (1, 19), (3, 23), (8, 25), (28, 25), (32, 23)], "scarlet", 4, 3, mirror=True)  # upper wing
    for ray in ([(31, 26), (24, 12), (19, 12)], [(31, 26), (13, 12), (6, 12)], [(31, 26), (0, 14), (0, 20)]):
        c.paint("poly", ray, "white", mirror=True)
    c.groove([(5, 23), (28, 23)], 0.8, mirror=True)
    for x in (10, 20):  # struts between the wings
        c.add("line", [(x, 24), (x, 30)], "obsidian", 2, 1, "flat", mirror=True)
    c.add("ellipse", box(C, 8, 6.5, 5.5), "steel", 3, 3, "dome")
    c.paint("ellipse", box(C, 8, 4.5, 3.5), "gunmetal")
    for a, b in (((31, 8), (25, 6)), ((31, 8), (26, 11)), ((31, 8), (28, 3))):  # between the cylinders
        c.groove([a, b], 1.5, mirror=True)
    c.add("ellipse", box(C, 6, 2.5, 3.5), "canary", 3, 2, "dome")
    c.add("ellipse", box(C, 34, 4, 5.5), "obsidian", -1.5, 1, "flat", solid=False)
    c.add("ellipse", box(C, 34.5, 2.6, 2.6), "ivory", 4, 2.5, "dome", solid=False)
    c.paint("rect", (30, 32, 33, 33), "glass")  # goggles
    c.add("rect", (31, 48, 32, 61), "white", 2, 1, "flat")
    c.add("ellipse", box(C, 44, 1.5, 2), "ember", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 12, 26, 35), wings)
    halves(c, "rect", (24, 3, 29, 12), engines)
    c.assign("ellipse", box(C, 34, 4, 5.5), ck)
    c.assign("ellipse", box(C, 44, 2, 2.5), re)
    return c, [(C, 3), (11, 14), (52, 14)], [31, 60], [[31.5, 3, 12]]


def jumbo():
    """Airliner with four jets under swept wings."""
    c, wings, engines, ck, re = plane("wing", 0.3)
    outer = [c.part("engine_%s2" % s, parent="wing_" + s, thrust=0.2) for s in "lr"]
    for x, y in ((18, 21), (9, 30)):  # the jets reach out in front of the wing
        c.add("rect", (x - 2, y, x + 2, y + 12), "azure", 3, 2.5, "dome", mirror=True)
        c.paint("rect", (x - 2, y, x + 2, y + 1), "white", mirror=True)
    c.add("poly", [(28, 18), (24, 23), (3, 42), (0, 48), (4, 48), (14, 42), (20, 40), (28, 40)], "white", 1.5, 2, mirror=True)
    c.paint("poly", [(5, 40), (0, 46), (0, 50), (4, 48), (7, 46)], "azure", mirror=True)
    c.groove([(7, 44), (15, 39), (20, 37), (26, 37)], 0.9, mirror=True)  # flaps
    c.add("poly", [(30, 49), (20, 57), (19, 61), (23, 60), (30, 58)], "white", 1.5, 2, mirror=True)
    c.paint("poly", [(22, 55), (18, 58), (18, 62), (22, 61)], "azure", mirror=True)
    c.add("poly", sym([(31.5, 1), (29, 3), (27.5, 6), (26.5, 12), (26.5, 44), (28.5, 53), (30.5, 62), (31.5, 63)]), "white", 4.5, 5, "dome")
    c.paint("poly", [(29, 6), (34, 6), (35, 8), (28, 8)], "obsidian")  # the pilots' windows
    for y in range(12, 46, 2):  # the rows of windows, just in sight on both sides
        c.paint("rect", (27, y, 27, y), "azure", mirror=True)
    c.add("poly", sym([(31.5, 44), (30.5, 50), (30.5, 63), (31.5, 63)]), "azure", 3, 1, "flat")  # fin
    c.add("ellipse", box(C, 31, 1.5, 1.5), "red", 0, 1, "flat", solid=False)  # beacon

    halves(c, "rect", (0, 18, 26, 49), wings)
    halves(c, "rect", (15, 20, 21, 30), engines)
    halves(c, "rect", (6, 29, 12, 38), outer)
    c.assign("rect", (28, 4, 35, 12), ck)
    c.assign("ellipse", box(C, 31, 2.5, 2.5), re)
    return c, [(C, 2), (14, 33), (49, 33)], [31, 62], []


def seaplane():
    """Twin-engined seaplane: straight wing, two long floats."""
    c, wings, engines, ck, re = plane("wing")
    floats = [c.part("float_" + s, parent="wing_" + s) for s in "lr"]
    c.add("poly", [(11, 4), (9, 9), (8.5, 20), (8.5, 42), (10, 54), (11, 57), (12, 57), (13, 54), (14.5, 42), (14.5, 20), (14, 9), (12, 4)],
          "white", 3, 3, "dome", mirror=True)
    c.paint("rect", (7, 4, 16, 9), "scarlet", mirror=True)
    c.add("rect", (11, 10, 12, 52), "steel", 1, 1, "flat", solid=False, mirror=True)  # keel
    c.erase("rect", (0, 21, 31, 31), mirror=True)  # the wing lies flat over them
    c.add("poly", [(30, 49), (20, 50), (18, 53), (20, 57), (30, 58)], "canary", 2, 2, mirror=True)
    c.add("poly", [(32, 19), (5, 20), (1, 22), (0, 26), (2, 30), (6, 32), (32, 33)], "canary", 3, 3, mirror=True)
    c.paint("poly", [(4, 18), (0, 18), (0, 34), (4, 34)], "scarlet", mirror=True)
    c.paint("rect", (6, 18, 7, 34), "white", mirror=True)
    c.groove([(8, 30), (27, 30)], 0.9, mirror=True)
    c.add("poly", sym([(31.5, 2), (29, 4), (27.5, 9), (27, 16), (27, 38), (29, 50), (30.5, 61), (31.5, 62)]), "canary", 4, 4.5, "dome")
    c.paint("poly", sym([(31.5, 2), (29, 4), (27.8, 8), (31.5, 8)]), "scarlet")
    c.paint("rect", (27, 38, 36, 39), "scarlet")
    c.add("poly", [(20, 18), (19, 30), (21, 36), (22, 36), (24, 30), (23, 18)], "canary", 3, 2.5, "dome", mirror=True)  # nacelles
    c.add("ellipse", box(21.5, 15.5, 4, 4), "gunmetal", 4, 2.5, "dome", mirror=True)
    c.add("ellipse", box(21.5, 15.5, 1.5, 1.5), "steel", 2, 1.5, "dome", mirror=True)
    c.paint("rect", (18, 19, 25, 19), "obsidian", mirror=True)
    c.add("rect", (31, 48, 32, 61), "scarlet", 2.5, 1, "flat")
    c.add("poly", sym([(31.5, 11), (29, 12), (28.5, 17), (31.5, 18)]), "glass", 2, 2, "dome", solid=False)
    c.groove([(31.5, 11), (31.5, 18)], 0.6)
    c.add("ellipse", box(C, 27, 1.5, 2), "ember", 0, 1, "flat", solid=False)

    halves(c, "rect", (0, 3, 16, 18), floats)
    halves(c, "rect", (7, 33, 17, 58), floats)
    halves(c, "rect", (0, 19, 26, 32), wings)
    halves(c, "rect", (18, 33, 25, 36), wings)
    halves(c, "rect", (17, 11, 25, 22), engines)
    c.assign("rect", (28, 9, 35, 19), ck)
    c.assign("ellipse", box(C, 27, 2, 2.5), re)
    return c, [(C, 3), (6, 21), (57, 21)], [31, 61], [[21.5, 12, 8], [41.5, 12, 8]]


def shuttle():
    """Space shuttle: black and white delta wing, the doors of its bay open on what powers it."""
    c, wings, engines, ck, re = plane()
    c.add("poly", [(27, 20), (23, 27), (20, 37), (3, 51), (2, 56), (27, 57)], "white", 2.5, 3, mirror=True)
    c.paint("poly", [(27, 20), (23, 27), (20, 37), (3, 51), (2, 56), (5, 56), (6, 53), (22, 40), (25, 28), (28, 22)], "obsidian", mirror=True)
    c.groove([(4, 53), (25, 53)], 1.0, mirror=True)
    c.add("poly", sym([(31.5, 1), (28.5, 3), (26, 8), (25, 15), (25, 55), (27, 57), (31.5, 57)]), "white", 4, 4, "dome")
    c.paint("poly", sym([(31.5, 1), (28.5, 3), (27, 6), (31.5, 6)]), "obsidian")
    c.add("rect", (28, 19, 35, 41), "gunmetal", -2.5, 1, "flat", solid=False)
    for y in (24, 36):
        c.add("rect", (28, y, 35, y), "steel", 1.5, 1, "flat", solid=False)
    c.add("rect", (23, 19, 26, 41), "steel", 2, 1.5, mirror=True)  # the open doors
    c.groove([(24, 30), (26, 30)], 1.0, mirror=True)
    c.add("poly", sym([(31.5, 8), (28, 9), (27, 13), (31.5, 12)]), "glass", -1.5, 1, "flat", solid=False)  # the pilots' windows
    c.add("rect", (31, 7, 32, 13), "white", 1.5, 1, "flat")
    c.add("ellipse", box(C, 30, 2.5, 3), "plasma", 1, 1, "flat", solid=False)
    c.add("ellipse", box(25.5, 51, 3, 6), "white", 3, 3, "dome", mirror=True)  # pods beside the fin
    for x, y in ((25.5, 58), (31.5, 58.5)):
        c.add("poly", [(x - 1.5, y - 2), (x + 1.5, y - 2), (x + 2.5, y + 3), (x - 2.5, y + 3)], "gunmetal", 2, 2, mirror=x < 30)
        c.paint("rect", (x - 1.5, y + 3, x + 1.5, y + 3), "ember", mirror=x < 30)
    c.add("rect", (31, 44, 32, 57), "obsidian", 3, 1, "flat")

    halves(c, "rect", (0, 18, 22, 58), wings)
    halves(c, "rect", (20, 45, 28, 62), engines)
    c.assign("rect", (27, 7, 36, 15), ck)
    c.assign("ellipse", box(C, 30, 3, 3.5), re)
    return c, [(C, 2), (8, 48), (55, 48)], [31, 60], []


PLANES = {f.__name__: f for f in (warbird, biplane, jumbo, seaplane, shuttle)}

if __name__ == "__main__":
    for name in sys.argv[1:] or PLANES:
        c, guns, tail, props = PLANES[name]()
        c.save(os.path.join(ROOT, name), name, guns, tail=tail, **({"props": props} if props else {}))  # first gun = laser nose gun
