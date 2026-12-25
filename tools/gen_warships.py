"""Generates the eight bosses of the stages (docs/enemy-design.md section 11): enemies/<name>/, one set of files per body.
run: python tools/gen_warships.py [name ...] [--preview out.png] -> all of them, or only those; then reimport in Godot.
--preview draws the assembled ships enlarged, as they stand shut and open, and beside each its parts.

They are drawn with Hull and the metals of tools/boss_max_sketches.py (needs NumPy), at the size of the sketches, with
(0, 0) in the middle of the ship and the front at the bottom. A Body adds the part mask and the json (enemies/README.md)."""
import colorsys
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

from boss_max_sketches import BAND, KNOT, SILOS, SPINE, STONES, SWEEP, Hull, along, bar, bearing, cap, car, command_ship, disc, fighter, gem, heart, lay, missile, mix, ngon, nightfall as flying_wing, pol, rect, seg, shrink, stone, tile, tower, triple, wall, wedge
from weapon_sketches import REPO

MID = 480, 270  # where (0, 0) lies on the canvas


class Body(Hull):
    """A Hull whose pixels belong to parts. The first part is the core and has whatever no other part claims."""

    def __init__(self, core="core", **props):
        super().__init__(*MID)
        self.parts, self.p, self.guns = [dict(name=core, **props)], np.zeros(self.s.shape, np.uint8), []

    def part(self, name, pts, parent="core", only=None, **props):
        """Hands the pixels in a shape to a part. only: just those that belong to this part now."""
        names = [q["name"] for q in self.parts]
        if name not in names:
            self.parts.append(dict(name=name, parent=parent, **props))
            names.append(name)
        box, m = self.mask(pts)
        m &= self.s[box]
        if only:
            m &= self.p[box] == names.index(only)
        self.p[box][m] = names.index(name)

    def cut(self, pts):
        """A hole right through."""
        box, m = self.mask(pts)
        self.s[box] &= ~m
        self.h[box][m] = 0

    def tidy(self):
        """Every pixel hangs together with the core, crossing between parts only from parent to child, as the game has it:
        scraps cut off from the rest of their part go to a neighbour that holds, and lone ones go."""
        ys, xs = np.nonzero(self.s)
        box = np.s_[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2]
        solid, part = self.s[box], self.p[box]  # views: what changes in them changes the ship
        names = [q["name"] for q in self.parts]
        up = [names.index(q["parent"]) if "parent" in q else -1 for q in self.parts]
        ok = np.array([[a == b or up[a] == b or up[b] == a for b in range(len(up))] for a in range(len(up))])
        roll = lambda q, d: np.roll(q, d, (0, 1))
        near = (1, 0), (-1, 0), (0, 1), (0, -1)

        def spread(one, among):
            """Grows a set of pixels to all it hangs together with, among those allowed."""
            while True:
                more = one.copy()
                for d in near:
                    more |= solid & roll(more, d) & among(d)
                if (more == one).all():
                    return one
                one = more

        core, seen, pieces = solid & (part == 0), np.zeros_like(solid), []
        for y, x in np.argwhere(core):
            if not seen[y, x]:
                one = np.zeros_like(solid)
                one[y, x] = True
                pieces.append(spread(one, lambda d: core))
                seen |= pieces[-1]
        held = max(pieces, key=np.sum)
        while True:
            held = spread(held, lambda d: ok[part, roll(part, d)])
            loose = solid & ~held
            if not loose.any():
                return
            for d in near:
                m = loose & roll(held, d)
                if m.any():
                    part[m] = roll(part, d)[m]
                    break
            else:
                solid &= ~loose

    def save(self, folder, name, own=False, **props):
        self.tidy()
        colour, solid, _ = self.lit()
        ys, xs = np.nonzero(solid)
        x0, y0, w, h = xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        box = np.s_[y0:y0 + h, x0:x0 + w]
        alpha = (solid[box] * 255).astype(np.uint8)[..., None]
        sprite = np.dstack([colour[box].round().clip(0, 255).astype(np.uint8), alpha])
        tints = [(255, 255, 255)] + [tuple(int(c * 255) for c in colorsys.hsv_to_rgb(i * .381966 % 1, 1 if i % 2 else .7, 1))
                                     for i in range(1, len(self.parts))]
        assert len(set(tints)) == len(tints)
        mask = np.dstack([np.array(tints, np.uint8)[self.p[box]], alpha])
        os.makedirs(folder, exist_ok=True)
        files = (name + ".png", name + "_parts.png") if own else ("sprite.png", "parts.png")
        for f, a in zip(files, (sprite, mask)):
            Image.fromarray(a, "RGBA").save(os.path.join(folder, f), optimize=True)
        guns = []
        for g in self.guns:  # on the nearest solid pixel
            k = np.argmin((xs - g[0]) ** 2 + (ys - g[1]) ** 2)
            guns.append([int(xs[k] - x0), int(ys[k] - y0)])
        parts = [dict(q, color="#%02x%02x%02x" % t) for q, t in zip(self.parts, tints)]
        with open(os.path.join(folder, name + ".json"), "w") as f:
            json.dump({"sprite": files[0], "mask": files[1], "guns": guns, "pivot": [MID[0] - int(x0), MID[1] - int(y0)],
                       **props, "parts": parts}, f, indent="\t")
        area = solid.sum()
        plated = sum((solid & (self.p == i)).sum() for i, q in enumerate(self.parts) if "armor" in q)
        print("%-10s %4d x %-4d %6d px, %2d %% plated, %d guns" % (name, w, h, area, 100 * plated / area, len(guns)))
        self.shot, self.tints = Image.fromarray(sprite, "RGBA"), Image.fromarray(mask, "RGBA")
        self.pivot = MID[0] - int(x0), MID[1] - int(y0)
        return self


# --- Cyclone: a hub with an eye, two shutters over it, and two rotors of three blades --------------------------------
TIP, ROOT = 200, 46  # px from the middle a blade ends and begins at (its root lies under the hub)


def blade_edges(r):
    """The angles of a blade's two edges, r px from the middle."""
    k = max(0, min(1, (r - ROOT) / (TIP - ROOT)))
    return -42 + 104 * k ** (1 / .85), 34 + 28 * k ** (1 / 1.7)


def ring_part(r0, r1, u=0.0, v=1.0):
    """The stretch of a blade between two radii, and between shares u and v of the way from its outer edge to its inner."""
    rs = [r0 + (r1 - r0) * k / 8 for k in range(9)]
    at = lambda r, k: pol(0, 0, r, blade_edges(r)[0] + (blade_edges(r)[1] - blade_edges(r)[0]) * k)
    return [at(r, u) for r in rs] + [at(r, v) for r in reversed(rs)]


def blade(front):
    b = Body("root", critical=.3)
    metals = ("steel", "gunmetal", "gunmetal", "obsidian") if front else ("gunmetal", "obsidian", "obsidian", "obsidian")
    tones = (.7, .1, .9, .6) if front else (.6, .3, 1.2, .6)
    n = 7
    rs = [ROOT + (TIP - ROOT) * (q / n) for q in range(n + 1)]
    outer = [pol(0, 0, r, blade_edges(r)[0]) for r in rs]
    inner = [pol(0, 0, r, blade_edges(r)[1]) for r in rs]
    rows = []
    for q, (o, i) in enumerate(zip(outer, inner)):
        z = 30 - 15 * q / n
        rows.append([(*o, 5), (*mix(o, i, .16), 12 - 3 * q / n), (*mix(o, i, .4), z), (*mix(o, i, .7), z - 1), (*i, 6)])
    b.add(outer + inner[::-1], "obsidian", 5, 4, z=0)
    b.loft(rows, metals, tones)
    for q, (c, d) in enumerate(zip(rows, rows[1:-1])):
        b.panels(c[2], d[2], d[3], c[3], 2, 2, seed=q if front else 35 + q, busy=.22)
        b.groove([c[1][:2], c[2][:2]], 1)
        b.groove([c[3][:2], c[4][:2]], 1)
        p, q = mix(c[3], c[4], .42)[:2], mix(d[3], d[4], .42)[:2]
        b.strip([mix(p, q, .06), mix(p, q, .94)], "plasma", 2.4)
    b.cut(disc(0, 0, 62))  # the corners of the root would show in the open lane
    b.part("mid", wedge(0, 0, 100, TIP + 9, -80, 90), "root")
    b.part("tip", wedge(0, 0, 152, TIP + 9, -80, 90), "mid")
    if front:
        for k, r in enumerate((88, 126, 158)):
            o, i = blade_edges(r)
            x, y = pol(0, 0, r, o + (i - o) * (.44, .46, .47)[k])
            size = (10, 10, 8)[k]
            b.add(disc(x, y, size + 4), "obsidian", 2, 2, z="top")
            turn = bearing((0, 0), (x, y))
            b.turret(x, y, turn, r=size, metal="steel", length=size * 2.4)
            for q in b.muzzles[-2:]:  # muzzles are on the screen, 3 px off the barrels
                b.guns.append((q[0] - (x / r) * 5, q[1] - (y / r) * 5))
            with b.at(x, y, turn):
                b.part("turret_%d" % k, disc(0, 0, size + 4), ("root", "mid", "tip")[k])
                b.part("turret_%d" % k, rect(-size * .8, 0, size * .8, size * 2.4 + 2))
    for k, (r0, r1) in enumerate(((68, 97), (104, 149), (156, 186))):
        host = ("root", "mid", "tip")[k]
        b.part("edge_" + host, ring_part(r0, r1, 0, .4 if front else .3), host, only=host, armor=5)
        if k:
            b.part("lip_" + host, ring_part(r0, r1 - 4, .86, 1), host, only=host, armor=5)
    return b


def hub():
    b = Body("ring", critical=.2)
    b.add(ngon(0, 0, 66, 12, 15), "obsidian", 8, 6, z=14)
    b.add([(-52, 26), (52, 26), (52, 56), (40, 70), (-40, 70), (-52, 56)], "obsidian", 8, 5, z=14)  # the gate the lane runs through
    for k in range(12):
        a = k * 30
        if a == 90:
            continue
        q = [pol(0, 0, 62, a - 13.5), pol(0, 0, 62, a + 13.5), pol(0, 0, 44, a + 13), pol(0, 0, 44, a - 13)]
        b.block(q, shrink(q, 4), 20, 27, "gunmetal" if k % 4 else "steel", tone=.2)
        if a not in (60, 120):
            b.lamp(*pol(0, 0, 53, a), "plasma", 1.6)
    for s in b.both():
        q = [(-50, 34), (-22, 34), (-22, 68), (-39, 68), (-50, 55)]
        b.block(q, shrink(q, 4), 21, 29, "steel", tone=.2)
        b.strip([(-24.5, 36), (-24.5, 66)], "plasma", 1.4)
    b.add(disc(0, 0, 42), "obsidian", 0, 1, "flat", z=20, tone=-1)
    b.add(disc(0, 0, 40), "steel", 6, 5, z=20)
    b.cut(disc(0, 0, 30))
    b.cut(rect(-20, 0, 20, 90))
    for k in range(12):  # the rim is plated, block by block
        a = k * 30
        if a in (60, 90, 120):
            continue
        b.part("rim_%d" % k, wedge(0, 0, 55.5, 70, a - 13, a + 13), "ring", armor=6)
    for name, s in (("gate_l", -1), ("gate_r", 1)):
        b.part(name, [(s * 28, 42), (s * 54, 42), (s * 54, 58), (s * 40, 72), (s * 28, 72)], "ring", armor=6)
    return b


def eye():
    b = Body("eye", critical=.6)
    b.add(disc(0, 0, 34), "obsidian", 3, 3, z=4)
    b.add(disc(0, 0, 28), "plasma", 1, 1, "flat", z=4)
    b.add(disc(0, 0, 20), "plasma", 6, 14, "dome", z=5)
    for k in range(6):
        b.groove([pol(0, 0, 21, k * 60 + 30), pol(0, 0, 28, k * 60 + 30)])
        b.add(bar(pol(0, 0, 21, k * 60 + 30), pol(0, 0, 28, k * 60 + 30), 2), "obsidian", 1, 1, "flat", solid=False)
    return b


def shutter():
    """The left one; the right one is its mirror image."""
    b = Body("leaf")
    leaf = [(0, -33)] + [pol(0, 0, 33, a) for a in range(-100, -229, -8)] + [(-21, 36), (-21, 64), (0, 64)]
    b.add(leaf, "gunmetal", 5, 3, z=9, tone=-.2)
    for a in (-120, -180, 120):
        b.groove([pol(0, 0, 10, a), pol(0, 0, 32, a)], 1.4)
    b.paint([pol(0, 0, 8, -120), pol(0, 0, 33, -120), pol(0, 0, 36, -150), pol(0, 0, 33, 180), pol(0, 0, 8, 180)], None, .8)
    q = [(-17, 34), (-2, 34), (-2, 61), (-17, 61)]
    b.block(q, shrink(q, 3), 14, 18, "steel", tone=-.2)
    b.cut(ngon(0, 0, 11, 6, 30))
    b.part("bolt", rect(-17, 38, -3, 61), "leaf", armor=5)
    return b


def cyclone():
    out = os.path.join(REPO, "enemies", "cyclone")
    kit = {"hub": hub().save(out, "cyclone", hull=3, spin=[.8, .8]),
           "blade": blade(True).save(out, "blade", True, hull=3, spin=[.8, .8]),
           "rear": blade(False).save(out, "rear", True, hull=3, spin=[.8, .8]),
           "eye": eye().save(out, "eye", True, hull=3, spin=[.8, .8]),
           "shutter": shutter().save(out, "shutter", True, hull=3)}

    def lane(turn, wide, flip):
        """No blade of a rotor turned that far reaches into the lane below the hub."""
        for r in range(62, TIP):
            o, i = blade_edges(r)
            half = np.degrees(np.arcsin(wide / r))
            for k in range(3):
                lo, hi = sorted(((180 - o) if flip else o, (180 - i) if flip else i))
                if (lo + turn + k * 120 - 90 - half) % 360 > 360 - (hi - lo) - 2 * half or (lo + turn + k * 120 - 90 - half) % 360 == 0:
                    return False
        return True

    for name, flip in (("front", False), ("rear", True)):
        for wide in range(30, 10, -1):
            good = [t for t in range(120) if lane(t, wide, flip)]
            if good:
                print("%s rotor: a lane of %d px at %s degrees" % (name, wide * 2, good))
                break

    def built(shut, front, rear):
        blades = [(kit["rear"], 0, 0, rear + k * 120, True) for k in range(3)] + [(kit["blade"], 0, 0, front + k * 120) for k in range(3)]
        gap = 0 if shut else 28
        return assembled(440, 440, blades + [(kit["eye"], 0, 0), (kit["shutter"], -gap, 0), (kit["shutter"], gap, 0, 0, True), (kit["hub"], 0, 0)])
    return kit, [built(True, -8, 70), built(False, 20, 100)]


# --- Vertigo: arms, five floors of three corners each, a core on top, and two side towers ----------------------------
FLOORS = [186 * .747 ** k for k in range(6)]  # px from the middle to the tips of each floor
SLOT = 11  # half as wide as the gap between two corners of a floor


def corner(k):
    """A third of a floor, the one with its tip at the bottom. The next floor covers its inner end."""
    r, big_one = FLOORS[k], FLOORS[k] > 90
    metal = ("glass", "gunmetal")[k % 2]
    b = Body("root", critical=.35)
    o, up = ngon(0, 0, r, 3, 90), ngon(0, 0, FLOORS[k + 1], 3, 102)
    roof = shrink(o, max(2.2, r * .03))
    b.block(o, roof, 14, 27, metal, tone=.5, lo=1.6, hi=6.6)
    for i, v in enumerate(roof):
        c, d = sorted(up, key=lambda p: (p[0] - v[0]) ** 2 + (p[1] - v[1]) ** 2)[:2]
        b.face([(*v, 22), (*c, 28), (*d, 28)], metal, .2, 1.7, 5.6)
        inner = shrink([v, c, d], 5 if big_one else 3.5)
        b.add(inner, None, 1.8, 1.6, solid=False)
        n = max(2, round(r / 46))
        for t in (q / n for q in range(1, n)):
            b.groove([mix(inner[0], inner[2], t), mix(inner[0], inner[1], t) if t < .5 else mix(inner[1], inner[2], t * .9)], 1)
        b.strip([mix(v, d, .1), mix(v, d, .95)], "plasma", 1.7 if big_one else 1)
    for a in (30, 150):  # the slot's walls, lit
        with b.at(0, 0, a - 90):
            for s in (-1, 1):
                b.add(rect(s * SLOT, 0, s * (SLOT + 5), r), "gunmetal", 3, 2, z=27, solid=False)
                b.add([(s * (SLOT + 1.5), 0), (s * (SLOT + 1.5), r)], "plasma", 0, 1, "flat", solid=False, width=1.4)
            b.cut(rect(-SLOT, -5, SLOT, r))
    b.cut(wedge(0, 0, 0, 300, 150, 390))
    b.cut(disc(0, 0, FLOORS[k + 1] / 2 - 3))
    tip = r - 9 - r * .1
    b.part("tip", [(-r, tip - r * .16), (r, tip - r * .16), (r, r + 9), (-r, r + 9)], "root")
    with b.at(0, 0, 60):  # plates on one of its edges, beside the slot
        b.part("edge", rect(SLOT + 5, r / 2 - max(5, r * .07), r * .42, r / 2 + 2), "root", only="root", armor=4)
    b.guns.append(b.pt(0, r - 7))
    if k < 3:
        n = max(5.5, r * .058)
        y = r * .72 if k else r * .7
        b.add(ngon(0, y, n + 4, 8, 22), "obsidian", 2, 2, z="top", solid=False)
        b.turret(0, y, 0, r=n, metal="steel", length=n * 2)
        b.guns += [(q[0], q[1] - 5) for q in b.muzzles[-2:]]
        b.part("turret", disc(0, y, n + 3), "root")
        b.part("turret", rect(-n * .7, y, n * .7, y + n * 2 + 1), "root")
    return b


def side_tower():
    b = Body("heart", critical=.35)
    tower(b, 84, 4, 90, 12, (480, 700), 10, 10, 0, 1)
    b.guns = [b.pt(*pol(0, 0, 77, a)) for a in (90, 210, 330)]
    b.guns += [(q[0], q[1]) for q in b.muzzles[1::2]]
    for k, a in enumerate((90, 210, 330)):
        b.part("arm_%d" % k, wedge(0, 0, 42, 90, a - 40, a + 40), "heart")
        with b.at(0, 0, a - 30):
            b.part("edge_%d" % k, rect(-24, 33, 0, 46), "heart", only="heart", armor=4)
    return b


def arms():
    """What the towers stand on; its middle lies behind the core, so that the lane from below ends at that."""
    b = Body("spine", critical=.25)
    for s in b.both():
        for x, w in ((-52, 34), (-96, 28), (-138, 24)):
            b.nozzle(x, -84 + (abs(x) - 52) * .06, w, 20, 0, "plasma")
        b.add([(0, -92), (-250, -78), (-268, -52), (-250, -28), (-70, -26), (0, -26)], "obsidian", 8, 6, z=0)
        b.panels((-20, -84), (-236, -72), (-236, -37), (-20, -32), 9, 3, 5, busy=.25)
        for y in (-66, -40):
            b.tube([(-150, y), (-246, y + 2)], 6, "gunmetal", z=8, clamps=16)
    b.part("arm_l", rect(-290, -130, -120, 30), "spine")
    b.part("arm_r", rect(120, -130, 290, 30), "spine")
    return b


def core():
    b = Body("core", critical=.5)
    o = ngon(0, 0, FLOORS[5], 3, 90)
    b.block(o, shrink(o, 3), 20, 33, "gunmetal", tone=.5, lo=1.6, hi=6.6)
    b.add(shrink(o, 5), "obsidian", 1, 2, z=33)
    b.add(shrink(o, 6.5), "plasma", 0, 1, "flat", solid=False, tone=-1.6)
    b.add(shrink(o, 10), "plasma", 0, 1, "flat", solid=False, tone=.4)
    return b


def vertigo():
    out = os.path.join(REPO, "enemies", "vertigo")
    turning = dict(hull=3, spin=[.5, .5])
    kit = {"arms": arms().save(out, "vertigo", hull=3), "side": side_tower().save(out, "side", True, hull=2, spin=[.5, .5]),
           "core": core().save(out, "core", True, **turning)}
    for k in range(5):
        kit["floor_%d" % k] = corner(k).save(out, "floor_%d" % k, True, hull=2, spin=[.5, .5])

    def built(turn, step):
        them = [(kit["arms"], 0, 0), (kit["side"], -246, -50, 40), (kit["side"], 246, -50, -40, True)]
        them += [(kit["floor_%d" % k], 0, 0, turn + step * k + 120 * i) for k in range(5) for i in range(3)]
        return assembled(680, 440, them + [(kit["core"], 0, 0, turn + step * 5)])
    return kit, [built(0, 12), built(60, 0)]


# --- Solstice: a collar of twelve magnets round a star, a ring of eight blocks, and four spears ----------------------
SPEARS = {"spear_front": (90, 186, 27), "spear_left": (180, 322, 32), "spear_right": (0, 322, 32), "spear_back": (270, 156, 23)}


def collar():
    b = Body("collar", critical=.3)
    for x, w in ((-54, 30), (-18, 34), (18, 34), (54, 30)):
        b.nozzle(x, -144 + abs(x) * .12, w, 20)
        b.add(rect(x - w * .4, -146, x + w * .4, -88), "obsidian", 5, 4, z=1)
        b.groove([(x, -140), (x, -98)], 1.4)
    b.add(wedge(0, 0, 84, 98, 0, 360), "obsidian", 5, 3, z=1)
    for k in range(12):
        with b.at(*pol(0, 0, 82, k * 30 + 15), k * 30 + 105):
            b.add([(-16, -8), (16, -8), (12, 8), (-12, 8)], "gunmetal", 9, 4, z=4)
            b.add([(-7, 6), (7, 6), (4, 15), (-4, 15)], "obsidian", 6, 3, z=4)
            b.add([(-4, 11), (4, 11), (2.5, 16), (-2.5, 16)], "ember", 0, 1, "flat", solid=False)
            b.groove([(-12, -1), (12, -1)], 1)
            b.part("magnet_%d" % k, [(-16, -9), (16, -9), (12, 17), (-12, 17)], "collar")
    return b


def block():
    """One of the eight, the one at the bottom; its front is gold, and its back is lit by the star."""
    b = Body("block", critical=.3)
    wide = 45 - 2 * 4.4
    a = [90 - wide / 2 + wide * t for t in (0, .5, 1)]
    out, brow, top, back = ([pol(0, 0, r, q) for q in a] for r in (162, 151, 128, 98))
    b.add(out + back[::-1], "obsidian", 6, 3, z=2)
    for i in (0, 1):
        b.face([(*top[i], 30), (*brow[i], 18), (*brow[i + 1], 18), (*top[i + 1], 30)], "ivory", .2, 2.2, 6.6)
        b.face([(*brow[i], 18), (*out[i], 6), (*out[i + 1], 6), (*brow[i + 1], 18)], "gold", .3, 2.4, 6.8)
        b.face([(*top[i], 30), (*back[i], 20), (*back[i + 1], 20), (*top[i + 1], 30)], "ivory", -.2, 2.2, 6.4)
    for t in (.24, .76):
        q = a[0] + wide * t
        b.groove([pol(0, 0, 100, q), pol(0, 0, 162, q)], 1.2)
    b.add([pol(0, 0, 102, a[0] + 2 + (wide - 4) * t) for t in (0, .5, 1)], "ember", .3, 1, "flat", solid=False, width=2)
    b.turret(0, 126, 0, r=11, metal="steel", length=24)
    b.guns = [(q[0], q[1] - 5) for q in b.muzzles]
    b.part("turret", disc(0, 126, 14), "block")
    b.part("turret", rect(-9, 126, 9, 153), "block")
    for i, s in enumerate((-1, 1)):
        q = 90 + s * wide * .37
        b.part("plate_" + "lr"[i], wedge(0, 0, 146, 170, q - wide * .13, q + wide * .13), "block", armor=4)
    return b


def spear(a, n, w):
    b = Body("root", critical=.3)
    with b.at(0, 0, a - 90):
        m = n - 74
        c, e = 74 + m * .3, 74 + m * .56
        for s in (-1, 1):
            b.face([(0, c, 46), (0, 74, 36), (s * w, c, 27)], "gold", .3, 2.4, 7)
            b.face([(0, c, 46), (s * w, c, 27), (s * w * .44, e, 26), (0, e, 40)], "gold", .3, 2.4, 7)
            b.face([(0, e, 40), (s * w * .44, e, 26), (0, n, 19)], "gold", .3, 2.4, 7)
            b.groove([(s * w * .9, c + 5), (s * 4, c + m * .1)], 1.2)
            b.groove([(s * w * .8, c + m * .1), (s * 3, c + m * .17)], 1.2)
            if n > 200:
                b.face([(s * w * .42, e - 30, 32), (s * w * 1.35, e + 4, 20), (s * w * .3, e + 26, 30)], "ivory", .2, 2.2, 6.6)
                b.groove([(s * w * .5, e - 8), (s * w * .95, e + 3)], 1)
        b.strip([(0, c + 14), (0, n - 36)], "ember", 1.8)
        b.add(ngon(0, c - 6, 9, 6), "obsidian", 2, 2, z=44)
        b.add(ngon(0, c - 6, 6, 6), "ember", .4, 1, "flat", solid=False)
        b.part("needle", rect(-60, e, 60, n + 9), "root")
        for i, s in enumerate((-1, 1)):
            b.part("cheek_" + "lr"[i], [(s * w * .7, c - 9), (s * w * 1.1, c), (s * w * .66, c + m * .16), (s * w * .4, c + m * .1)], "root", only="root", armor=4)
    return b


def solstice():
    out = os.path.join(REPO, "enemies", "solstice")
    kit = {"collar": collar().save(out, "solstice", hull=3), "block": block().save(out, "block", True, hull=2, spin=[.2, .2])}
    for name, q in SPEARS.items():
        kit[name] = spear(*q).save(out, name, True, hull=2)

    def built(turn, there):
        return assembled(680, 440, [(kit["collar"], 0, 0)] + [(kit["block"], 0, 0, turn + 45 * k) for k in there] + [(kit[q], 0, 0) for q in SPEARS])
    return kit, [built(20, range(8)), built(0, (1, 3, 4, 5, 6))]


# --- Amethyst: a spine with eight turrets, eight cut stones and the great one ----------------------------------------
def spine():
    b = Body("hull", critical=.3)
    for s in b.both():
        for x, y, w in ((-122, -60, 26), (-198, -72, 22)):
            b.add([(x - w * .7, y + 24), (x - w * .6, y - 2), (x + w * .6, y - 2), (x + w * .7, y + 24)], "gunmetal", 6, 4, z=1)
            b.nozzle(x, y, w, 18, 7, "magenta")
        for p, q in zip(SPINE, SPINE[1:]):
            b.add(bar(p, q, 60, 60), "obsidian", 8, 6, z=0)
        for p, q in zip(SPINE, SPINE[1:]):
            a0, a1, m0, m1, b0, b1 = ((x, y + d) for d in (-24, -6, 21) for x, y in (p, q))
            b.face([(*m0, 17), (*a0, 9), (*a1, 9), (*m1, 17)], "gunmetal", .2)
            b.face([(*m0, 17), (*b0, 9), (*b1, 9), (*m1, 17)], "gunmetal", .2)
            for k in (.33, .66):
                b.groove([mix(a0, a1, k), mix(b0, b1, k)], 1.3)
            for x, y in along(mix(a0, b0, .2), mix(a1, b1, .2), 7):
                b.add(rect(x - 1.5, y - 2.5, x + 1.5, y + 2.5), "gunmetal", 1.6, 1, solid=False)
            b.strip([mix(b0, b1, .08), mix(b0, b1, .92)], "magenta", 1.4)
        for x, y in ((-46, -18), (-122, -22), (-199, -36), (-269, -54)):
            b.add(ngon(x, y, 16, 8, 22), "obsidian", 3, 2, z=15)
            b.turret(x, y, 0, r=9, metal="violet", length=22)
        for x, y, w, *_ in STONES:  # their mounts
            b.add(ngon(x, y - 6, w * .95, 8, 22), "gunmetal", 4, 3, z=15)
            b.add(ngon(x, y - 6, w * .6, 8, 22), "obsidian", -3, 1, "flat", solid=False, tone=-1)
    for x in (-54, -19, 19, 54):
        b.nozzle(x, -96 + abs(x) * .16, 30, 20, 0, "magenta")
    o = [(-68, -96), (68, -96), (90, -66), (74, 34), (44, 70), (-44, 70), (-74, 34), (-90, -66)]
    b.add(o, "obsidian", 8, 6, z=8)
    t = shrink(o, 7)
    b.block(t, shrink(t, 14), 14, 24, "gunmetal", tone=.1, up=-.4)
    for s in b.both():
        b.panels((-60, -84), (-24, -84), (-24, 50), (-60, 26), 2, 6, 4, busy=.3)
        for y in (-52, -30, -8):
            b.lamp(-75 + (y + 52) * .1, y, "magenta", 1.4)
    b.guns = [(q[0], q[1] - 5) for q in b.muzzles]
    for i, s in enumerate((-1, 1)):
        side = "lr"[i]
        box = lambda p, q: rect(min(s * p, s * q), -140, max(s * p, s * q), 40)
        b.part("sleeve_" + side, box(91, 110), "hull", armor=5)
        b.part("arm_" + side, box(110, 330), "sleeve_" + side)
        for k, (x, y) in enumerate(((-46, -18), (-122, -22), (-199, -36), (-269, -54))):
            b.part("turret_%s%d" % (side, k), rect(-s * x - 11, y - 12, -s * x + 11, y + 23), "arm_" + side if k else "hull")
        b.part("plate_" + side, [(s * 74, 34), (s * 44, 70), (s * 30, 58), (s * 58, 24)], "hull", armor=5)
    return b


def cut_stone(w, up, down, great=False):
    b = Body("root", critical=.2)
    stone(b, 0, 0, w, up, down, 0, 28 if great else 19, 26 if great else None)
    b.guns = [b.pt(0, down - 3)]
    b.part("tip", rect(-w, down * .62, w, down + 5), "root")
    if not great:  # its light: shot through to that, it shatters
        q = .28
        b.part("slit", [(0, -up * q), (-w * q * .72, -up * q * .3), (-w * q * .76, w * .12), (0, down * q), (w * q * .76, w * .12), (w * q * .72, -up * q * .3)], "root", explosive=int(w * .62))
    sh = w * .12
    b.part("face", [(w * 1.05, sh), (w * .62, down * .3), (w * .5, down * .22), (w * .76, sh - 6)], "root", only="root", armor=4)
    return b


def amethyst():
    out = os.path.join(REPO, "enemies", "amethyst")
    kit = {"spine": spine().save(out, "amethyst", hull=3), "great": cut_stone(54, 130, 182, True).save(out, "great", True, hull=3)}
    for k, (x, y, w, up, down, turn) in enumerate(STONES):
        kit["stone_%d" % k] = cut_stone(w, up, down).save(out, "stone_%d" % k, True, hull=2)

    def built(there):
        them = [(kit["spine"], 0, 0)]
        for k, (x, y, w, up, down, turn) in enumerate(STONES):
            if k in there:
                them += [(kit["stone_%d" % k], x, y, turn), (kit["stone_%d" % k], -x, y, -turn, True)]
        return assembled(680, 440, them + [(kit["great"], 0, 22)])
    return kit, [built(range(4)), built((0,))]


# --- Nightfall: the middle, two wings with eight silos each, and what opens in them: silos and turrets ----------------
SEAM = [(-54, -122), (-54, -50), (-66, -50), (-66, -16), (-54, -16), (-54, 18), (-66, 18), (-66, 52), (-54, 52), (-54, 150)]  # where the wings part
TRAPS = (-36, -22), (-156, -66), (-284, -46)  # turrets, as in nightfall.gd


def nightfall():
    out = os.path.join(REPO, "enemies", "nightfall")
    m = Body("hull", critical=.81, glass=[0, 1])
    flying_wing(guns=(), h=m, traps=TRAPS)
    for s in (-1, 1):
        m.cut([(-s * x, y) for x, y in SEAM] + [(s * 470, 150), (s * 470, -122)])
        m.part("engine_" + "lr"[s > 0], rect(min(s * 40, s * 90), -120, max(s * 40, s * 90), -50), "hull", glass=[0, 1])
        m.part("plate_" + "lr"[s > 0], [(s * 40, 110), (s * 8, 126), (s * 8, 112), (s * 36, 98)], "hull", armor=5)
    w = Body("wing", critical=.2, glass=[0, 1])
    flying_wing(guns=(), h=w, traps=TRAPS)
    w.cut(SEAM + [(470, 150), (470, -122)])
    w.part("edge", [(-318, -18), (-326, -44), (-306, -48), (-298, -14)], "wing", armor=5)
    w.part("lip", [(-150, 59), (-54, 103), (-54, 94), (-150, 50)], "wing", armor=5)

    o = Body("frame", critical=.3)
    o.add(rect(-16, -14, 16, 14, 2), "crimson", 2, 2, tone=0)
    o.add(rect(-11, -10, 11, 10), "obsidian", -1, 1, "flat", tone=-2)
    o.add(rect(-9, -8, 9, 8), "red", .3, 1, "flat")
    o.add(disc(0, 0, 8), "obsidian", 0, 1, "flat", z=5, tone=-2)
    o.add(disc(0, 0, 7), "ivory", 3, 2.5, z=8, tone=1)
    o.add(disc(0, 0, 4.2), "ivory", 2, 2, z=11, tone=1.5)
    o.add(disc(0, 0, 1.8), "crimson", 1, 1, "flat", tone=0)
    for k in (-1, 1):  # its doors stand up
        o.add(rect(k * 18 - 3, -13, k * 18 + 3, 13, 1), "obsidian", 8, 2.5, z=14, tone=1.4)
        o.add([(k * 15.5, -11), (k * 15.5, 11)], "crimson", 0, 1, "flat", solid=False, width=1.6)
        o.part("door_" + "lr"[k > 0], rect(k * 18 - 4, -14, k * 18 + 4, 14), "frame", armor=3)
    o.part("missile", disc(0, 0, 8), "frame", explosive=30)

    t = Body("turret", critical=.5)
    t.add(rect(-12, -12, 12, 12, 3), "crimson", 2, 2, tone=-.5)
    t.turret(0, 0, 0, r=9, metal="crimson")
    t.guns = [(q[0], q[1] - 5) for q in t.muzzles]

    r = Body("missile", critical=.4)
    missile(r, 0, 0, 0, 1.15)
    r.part("warhead", rect(-6, 2, 6, 20), "missile", explosive=9)

    kit = {"middle": m.save(out, "nightfall", hull=2), "wing": w.save(out, "wing", True, hull=2), "silo": o.save(out, "silo", True, hull=4),
           "turret": t.save(out, "turret", True, hull=3), "missile": r.save(out, "missile", True)}

    def built(open_, guns):
        them = [(kit["wing"], 0, 0), (kit["wing"], 0, 0, 0, True), (kit["middle"], 0, 0)]
        for s in (-1, 1):
            them += [(kit["silo"], -s * x, y, -s * SWEEP, s > 0) for k, (x, y) in enumerate(SILOS) if k in open_]
            them += [(kit["turret"], -s * x, y) for k, (x, y) in enumerate(TRAPS) if k in guns]
        return assembled(680, 320, them)
    return kit, [built((), ()), built(range(8), range(3))]


# --- Gordian: a band in a knot, cut into fourteen pieces, one round each place where it crosses itself; its cars; its core
def band_piece(i):
    """From half way to the crossing before to half way to the next. Bridges are even, tunnels odd."""
    x = [BAND.cross[-1] - BAND.long, *BAND.cross, BAND.cross[0] + BAND.long]
    a, q, z = (x[i] + x[i + 1]) / 2, x[i + 1], (x[i + 1] + x[i + 2]) / 2
    b = Body("band", critical=.2)
    for n in (-100, -50, 0, 50, 100):  # its engines, on the straight at the top
        if a <= BAND.turns[6] + n + 122 < z:
            b.nozzle(n, -142, 38, 20, glow="red")
    turns = [t + k for k in (-BAND.long, 0, BAND.long) for t in BAND.turns]
    cuts = sorted([a, q, z] + [t for t in turns if a < t < z])
    lay(b, list(zip(cuts, cuts[1:])), ())
    for k, (_, y) in enumerate(KNOT):
        if y > 0 and any(a < BAND.turns[k] + d < z for d in (-BAND.long, 0, BAND.long)):
            cap(b, k)
    b.part("crossing", [BAND.beside(q - 23, -26), BAND.beside(q + 23, -26), BAND.beside(q + 23, 26), BAND.beside(q - 23, 26)], "band", armor=5)
    return b


def gordian():
    out = os.path.join(REPO, "enemies", "gordian")
    g = Body("core", critical=.3)
    gem(g, 0, 80)
    for s in (-1, 1):
        for t in (-1, 1):
            g.part("claw_" + "lr"[s > 0] + "ud"[t > 0], bar((s * 40, 80 + t * 30), (s * 54, 80 + t * 45), 30, 30), "core", armor=4)
    kit = {"core": g.save(out, "gordian", hull=3)}
    for i in range(14):
        kit["band_%d" % i] = band_piece(i).save(out, "band_%d" % i, True, hull=2 if i % 13 else 3)
    c = Body("car", critical=.4)
    car(c, 0, 0, 0, None)
    c.guns = [c.pt(-2, 0)]
    kit["car"] = c.save(out, "car", True, hull=2)

    def built(there):
        them = [(kit["band_%d" % i], 0, 0) for i in (*range(1, 14, 2), *range(0, 14, 2)) if i in there]
        cars = [BAND.long * (k + .5) / 12 for k in range(12)]
        return assembled(720, 420, them + [(kit["core"], 0, 0)] + [(kit["car"], *BAND.at(s), np.degrees(BAND.heading(s))) for s in cars if BAND.high(s) > .5])
    return kit, [built(range(14)), built([0, 1, 2, 5, 6, 7, 8, 13])]


# --- Phalanx: a command ship with six masts, and four kinds of shields ------------------------------------------------
def phalanx():
    out = os.path.join(REPO, "enemies", "phalanx")
    s = Body("core", critical=.82)
    command_ship(s, 0, 0)
    for k in range(6):
        a = k * 60 + 30
        s.part("mast_%d" % k, bar(pol(0, 0, 76, a), pol(0, 0, 104, a), 26, 26), "core")
    for k in (0, 60, 120, 180, 240, 300):
        s.part("side_%d" % (k // 60), [pol(0, 0, 76, k - 15), pol(0, 0, 76, k + 15), pol(0, 0, 60, k + 15), pol(0, 0, 60, k - 15)], "core", armor=4)
    kit = {"ship": s.save(out, "phalanx", hull=3)}
    for kind in ("wall", "gun", "coil", "bomb"):
        t = Body("plate", critical=.3)
        tile(t, 0, 0, 0, kind)
        t.guns = [(q[0], q[1] - 5) for q in t.muzzles]
        for q in (-1, 1):  # its front corners
            t.part("edge_" + "lr"[q > 0], [(q * 36, 4), (q * 36, 24), (q * 22, 32), (q * 20, 18)], "plate", armor=4)
        if kind == "bomb":
            t.part("bomb", disc(0, 0, 12), "plate", explosive=34)
        kit[kind] = t.save(out, kind, True)
    return kit, [assembled(680, 440, [(kit["ship"], 0, -51)] + [(kit[kind], x, y, turn) for x, y, turn, kind in wall()])]


# --- Zenith: a disc in eight sides of three decks each, what stands on them, and its heart -----------------------------
DECK_R, CITY_R, RADIUS = 545, 412, 640  # px from the middle of the disc: where the middle of a deck and of a piece of the city is; its edge


def deck(outer):
    """A sixth of the way round the part you see: rim, gallery with two guns, and the floor its weapons stand on. outer: at the left of a side."""
    b = Body("floor")
    with b.at(0, -DECK_R):
        P = lambda r, d: pol(0, 0, r, 90 + d)
        b.add(wedge(0, 0, 470, RADIUS - 2, 82.5, 97.5), "obsidian", 6, 5, z=0)
        for k in range(4):
            a = 82.5 + k * 3.75
            seg(b, 616, 26, RADIUS, 8, a, a + 3.75, "crimson" if k in (1, 2) and not outer else "gunmetal", (-.2, .1, .4, .1)[k], .14, lo=2.0, hi=5.6)
            seg(b, 606, 26, 616, 26, a, a + 3.75, "steel", 0, .14)
        b.add(wedge(0, 0, 574, 606, 82.5, 97.5), "obsidian", 0, 1, "flat", z=12, tone=-.6)
        for k in range(4):
            a = 84.4 + k * 3.75
            if k % 2:
                x, y = pol(0, 0, 590, a)
                b.add(disc(x, y, 14), "gunmetal", 2, 2, z=12)
                b.turret(x, y, a - 90, r=10, metal="crimson")
                b.part("gun_%d" % k, disc(x, y, 14), "floor")
            else:
                b.add(bar(pol(0, 0, 575, a), pol(0, 0, 606, a), 7), "gunmetal", 9, 3, z=12)
                b.lamp(*pol(0, 0, 590, a), "ember", 1.6)
        b.guns = [(q[0], q[1] - 5) for q in b.muzzles[::2]]
        for k in range(2):
            a = 82.5 + k * 7.5
            seg(b, 472, 26, 574, 26, a, a + 7.5, "gunmetal", (-.1, .1)[k], .06)
            b.panels(pol(0, 0, 474, a), pol(0, 0, 474, a + 7.5), pol(0, 0, 572, a + 7.5), pol(0, 0, 572, a), 3, 5, seed=k + 60 + 9 * outer)
        for r in (SILO_R):  # the lids of its silos
            with b.at(*P(r, 0), 0):
                b.add(rect(-21, -12, 21, 12, 3), "gunmetal", 3, 3, solid=False, tone=.3)
                b.groove([(0, -11), (0, 11)], 1.4)
                b.paint(rect(-4, -10, 4, -7), "crimson")
        if outer:  # where one side ends and the next begins
            b.add(bar(P(472, 7), P(606, 7), 9), "obsidian", 0, 1, "flat", z=14, tone=-1)
            b.add(bar(P(474, 7.1), P(604, 7.1), 4), "ember", 0, 1, "flat", z=14)
        for k, (d0, d1) in enumerate(((-6.4, -4.4), (-1, 1), (4.4, 6.4))):
            b.part("rim_%d" % k, [P(622, d0), P(622, d1), P(645, d1), P(645, d0)], "floor", armor=5)
    return b


SILO_R = 500, 546


def city():
    """An eighth of the inner ring: towers, and the trench with the power."""
    b = Body("ring")
    with b.at(0, -CITY_R):
        b.add(wedge(0, 0, 352, 472, 67.5, 112.5), "obsidian", 6, 5, z=0)
        b.add(wedge(0, 0, 452, 472, 67.5, 112.5), "obsidian", 0, 1, "flat", z=4, tone=-1)
        b.add(wedge(0, 0, 457, 467, 67.5, 112.5), "ember", 0, 1, "flat", z=5)
        for k in range(36):
            a = 67.5 + k * 1.25
            b.add(bar(pol(0, 0, 452, a), pol(0, 0, 472, a), 8 if k % 6 == 0 else 3), "gunmetal", 0, 1, "flat", z=22 if k % 6 == 0 else 10)
        for k in range(12):
            a = 67.5 + k * 3.75
            seg(b, 440, 40, 452, 22, a, a + 3.75, "steel", 0, .1)
            seg(b, 370, 40, 440, 40, a, a + 3.75, "gunmetal", -.8, .05)
        for k in range(26):
            rng, r, a = random.Random(k), 376, 68.4 + k * 1.72
            while r < 434:
                deep, w = rng.uniform(9, 20), rng.uniform(4, 6)
                if rng.random() < .82:
                    with b.at(*pol(0, 0, r + deep / 2, a), a - 90):
                        b.add(rect(-w, -deep / 2, w, deep / 2), rng.choice(("gunmetal", "gunmetal", "steel", "obsidian")), rng.uniform(3, 14), 2, z=40, tone=rng.uniform(-.6, .8))
                        for _ in range(rng.randrange(4)):
                            x, y = rng.uniform(2 - w, w - 2), rng.uniform(2 - deep / 2, deep / 2 - 2)
                            b.add(rect(x - .6, y - .6, x + .6, y + .6), "ember", 0, 1, "flat", solid=False)
                r += deep + 2
    return b


def zenith():
    out = os.path.join(REPO, "enemies", "zenith")
    h = Body("ring", critical=.88)
    heart((480, 9999), MID, h=h)
    h.guns = [(q[0], q[1]) for q in (h.pt(*pol(0, 0, 126, 22.5 + k * 45)) for k in range(8))]
    h.part("eye", disc(0, 0, 36), "ring", critical=.8)
    for k, (x, y) in enumerate(ngon(0, 0, 97, 8, 22.5)):
        a = math.degrees(math.atan2(y, x))
        h.part("turret_%d" % k, bar(pol(0, 0, 82, a), pol(0, 0, 130, a), 32), "ring")
        h.part("plate_%d" % k, bar(pol(0, 0, 80, k * 45 - 4), pol(0, 0, 88, k * 45 - 4), 34), "ring", armor=5)
    kit = {"heart": h.save(out, "zenith", hull=3)}
    kit["deck_0"], kit["deck_1"] = (deck(q).save(out, "deck_%d" % i, True, hull=3) for i, q in enumerate((True, False)))
    kit["city"] = city().save(out, "city", True, hull=3)

    c = Body("cell")  # what lies open once a side has nothing left to fire with
    with c.at(0, -462):
        c.add(wedge(0, 0, 449, 477, 80, 100), "steel", 5, 4, z=10)
        c.add(wedge(0, 0, 455, 471, 80.6, 99.4), "ember", 0, 1, "flat", z=16, tone=.5)
        for k in range(9):
            c.add(bar(pol(0, 0, 454, 82 + 2 * k), pol(0, 0, 472, 82 + 2 * k), 3), "gunmetal", 3, 1.5, z=18)
    kit["cell"] = c.save(out, "cell", True, hull=2)

    t = Body("house")
    triple(t, 0, 0, 0, .9, 26)
    t.guns = [(q[0], q[1] - 6) for q in t.muzzles]
    for k, x in enumerate((-22, 0, 22)):
        t.part("barrel_%d" % k, rect(x * .9 - 9, 40, x * .9 + 9, 132), "house")
    for s in (-1, 1):
        t.part("cheek_" + "lr"[s > 0], [(s * 26, 34), (s * 48, 16), (s * 58, 24), (s * 34, 52)], "house", armor=4)
    kit["triple"] = t.save(out, "triple", True, hull=3)

    r = Body("strip")
    with r.at(0, -524):
        r.add([pol(0, 0, 480, 84.4), pol(0, 0, 480, 95.6), pol(0, 0, 570, 95.4), pol(0, 0, 570, 84.6)], "obsidian", 3, 2, z=20, tone=-.3)
        with r.at(0, 524):
            for y in range(-38, 40, 14):
                r.add([(0, y + 7), (-8, y), (-3, y), (0, y + 3), (3, y), (8, y)], "ember", 0, 1, "flat", solid=False)
            for s in (-1, 1):
                r.windows((s * 17, -38), (s * 17, 40), 9, "ember", .7)
                for y in (-24, 14):
                    fighter(r, s * 33, y, s * 28, .9)
    r.part("lip", rect(-14, 37, 14, 47), "strip", armor=4)
    kit["runway"] = r.save(out, "runway", True, hull=2)

    f = Body("fighter", critical=.45)
    fighter(f, 0, 0, 0, 1.1)
    f.guns = [f.pt(0, 16)]
    kit["fighter"] = f.save(out, "fighter", True)

    o = Body("frame", critical=.3)
    o.add(rect(-21, -12, 21, 12, 3), "gunmetal", 3, 3)
    o.add(rect(-17, -9, 17, 9), "obsidian", 0, 1, "flat", tone=-2)
    for x in (-8, 8):
        o.add(disc(x, 0, 6), "ember", 0, 1, "flat", z=5)
        o.add(disc(x, 0, 4), "crimson", 4, 3, "dome", z=6, tone=0)
        o.part("missile_" + "lr"[x > 0], disc(x, 0, 6), "frame", explosive=24)
    for s in (-1, 1):
        o.add(rect(s * 23 - 3, -12, s * 23 + 3, 12, 1), "steel", 8, 2.5, z=14)
        o.part("door_" + "lr"[s > 0], rect(s * 23 - 4, -13, s * 23 + 4, 13), "frame", armor=3)
    kit["silo"] = o.save(out, "silo", True, hull=4)
    kit["stone"] = cut_stone(34, 50, 78).save(out, "stone", True, hull=2)

    def built(n):
        them = []
        for k in (-1, 0, 1):
            a = k * 45
            them.append((kit["city"], *pol(0, -420, CITY_R, 90 + a), a))
        for k in (-1, 0, 1):
            for j in (-1, 0, 1):
                a = k * 45 + j * 15
                them.append((kit["deck_1" if j == 0 else "deck_0"], *pol(0, -420, DECK_R, 90 + a), a, j > 0))
        put = lambda name, r, a: them.append((kit[name], *pol(0, -420, r, 90 + a), a))
        if n == 0:
            [put("triple", 516, a) for a in (-10.5, 10.5)]
        elif n == 1:
            [put("runway", 524, a) for a in (-14, 0, 14)]
        elif n == 2:
            [put("silo", r, a) for a in (-15, 0, 15) for r in SILO_R]
        else:
            [put("stone", 516, a) for a in (-16, -5.5, 5.5, 16)]
        if n == 2:
            put("cell", 462, 0)
        return assembled(900, 460, them)
    return kit, [built(n) for n in range(4)] + [assembled(300, 300, [(kit["heart"], 0, 0)])]


def assembled(w, h, bodies):
    """The bodies put together, each (body, dx, dy, turned by so many degrees, mirrored)."""
    im = Image.new("RGBA", (w, h))
    for b, dx, dy, *more in bodies:
        turn, flip = (more + [0, False])[:2] if len(more) < 2 else more
        d = 2 * max(b.shot.size)
        full = Image.new("RGBA", (2 * d, 2 * d))
        full.paste(b.shot, (d - b.pivot[0], d - b.pivot[1]))
        if flip:
            full = full.transpose(Image.FLIP_LEFT_RIGHT)
        full = full.rotate(-turn, Image.NEAREST)
        im.alpha_composite(full.crop((d - w // 2 - int(dx), d - h // 2 - int(dy), d + w // 2 - int(dx), d + h // 2 - int(dy))))
    return im


SHIPS = {"cyclone": cyclone, "vertigo": vertigo, "solstice": solstice, "amethyst": amethyst, "nightfall": nightfall, "gordian": gordian, "phalanx": phalanx, "zenith": zenith}

if __name__ == "__main__":
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        k = args.index("--preview")
        preview = args[k + 1]
        del args[k:k + 2]
    for name in args or SHIPS:
        kit, built = SHIPS[name]()
        if preview:
            wide = max(2 * sum(im.width for im in built), 1600)
            tall = 2 * max(im.height for im in built)
            sheet = Image.new("RGBA", (wide, tall + 1000), (40, 24, 34, 255))
            x = 0
            for im in built:
                sheet.alpha_composite(im.resize((im.width * 2, im.height * 2), Image.NEAREST), (x, 0))
                x += im.width * 2
            x, y, row = 0, tall + 6, 0
            for im in (q for b in kit.values() for q in (b.shot, b.tints)):
                if x + im.width > wide:
                    x, y, row = 0, y + row + 6, 0
                sheet.alpha_composite(im, (x, y))
                x, row = x + im.width + 6, max(row, im.height)
            sheet.crop((0, 0, wide, y + row)).convert("RGB").save(preview)
