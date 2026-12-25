"""Generates the bosses of docs/todo/bosses-max.md that are built: enemies/<name>/, one set of files per body.
run: python tools/gen_warships.py [name ...] [--preview out.png] -> all of them, or only those; then reimport in Godot.
--preview draws the assembled ships enlarged, as they stand shut and open, and beside each its parts.

They are drawn with Hull and the metals of tools/boss_max_sketches.py (needs NumPy), at the size of the sketches, with
(0, 0) in the middle of the ship and the front at the bottom. A Body adds the part mask and the json (enemies/README.md)."""
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image

from boss_max_sketches import Hull, bar, bearing, disc, mix, ngon, pol, rect, shrink, wedge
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
        im = Image.new("RGBA", (440, 440))
        def put(body, turn=0, dx=0, flip=False):
            full = Image.new("RGBA", (440, 440))
            full.paste(body.shot, (220 - body.pivot[0], 220 - body.pivot[1]))
            if flip:
                full = full.transpose(Image.FLIP_LEFT_RIGHT)
            full = full.rotate(-turn, Image.NEAREST)
            im.alpha_composite(full.transform(full.size, Image.AFFINE, (1, 0, -dx, 0, 1, 0)))
        for k in range(3):
            put(kit["rear"], rear + k * 120, 0, True)
        for k in range(3):
            put(kit["blade"], front + k * 120)
        put(kit["eye"])
        put(kit["shutter"], 0, 0 if shut else -28)
        put(kit["shutter"], 0, 0 if shut else 28, True)
        put(kit["hub"])
        return im
    return kit, built


SHIPS = {"cyclone": cyclone}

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
            sheet = Image.new("RGBA", (440 * 4, 440 * 2 + 420), (40, 24, 34, 255))
            for i, im in enumerate((built(True, -8, 70), built(False, 20, 100))):
                sheet.alpha_composite(im.resize((880, 880), Image.NEAREST), (i * 880, 0))
            x = 0
            for b in kit.values():
                for im in (b.shot, b.tints):
                    sheet.alpha_composite(im, (x, 890))
                    x += im.width + 6
            sheet.convert("RGB").save(preview)
