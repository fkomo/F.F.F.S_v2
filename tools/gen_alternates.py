"""Generates the alternate bosses of the stages (docs/enemy-design.md section 11): enemies/<name>/, one set of files per body.
run: python tools/gen_alternates.py [name ...] -> all of them, or only those; then reimport in Godot.

They are the drawings of tools/stage_boss_sketches.py, taken apart: a drawing is run once for every body, with only the shapes of
that body's parts, so what lies under another body is whole too. All bodies of a boss share one pivot, the middle of the ship.
The Crescent, the alternate boss of the alien wastes, comes from tools/gen_boss.py."""
import math
import os
import sys
from multiprocessing import Pool

import numpy as np

import stage_boss_sketches as art
from gen_ships import arc_poly, box, pol
from gen_warships import MID, Body
from weapon_sketches import REPO

Cv = art.Cv


class Only(Cv):
    """Draws only the shapes that belong to the parts in `want`. A detail without a part goes to the body of the shape before it."""
    want = None  # names; None: everything
    first = []  # one function that draws something more under the rest, once the parts are there

    def __init__(self, *size):
        super().__init__(*size)
        self.on = True

    def _mine(self, part):
        if self.want is None:
            return True
        return self.parts[part - 1]["name"] in self.want

    def add(self, kind, g, mat=None, h=2.0, bevel=2.0, profile="bevel", solid=True, part=None, width=1, mirror=False):
        if self.first:
            extra, self.first = self.first, []
            extra[0](self)
        geoms = [g] + ([self._mirror(kind, g)] if mirror else [])
        if part or solid:
            owners = part if isinstance(part, list) else [part or 1] * len(geoms)
            owners = [self._mine(owners[k]) for k in range(len(geoms))]
            self.on = any(owners)
        else:
            owners = [self.on] * len(geoms)
        for k, geom in enumerate(geoms):
            if owners[k]:
                super().add(kind, geom, mat, h, bevel, profile, solid, part[k] if isinstance(part, list) else part, width)

    def paint(self, kind, g, mat, mirror=False, width=1):
        if self.on:
            super().paint(kind, g, mat, mirror, width)


class Piece(Body):
    """One body of a drawing, for Body.tidy and Body.save."""

    def __init__(self, c, middle, names, props, regions, guns):
        super().__init__()
        self.s = np.zeros(self.s.shape, bool)
        self.p = np.zeros(self.s.shape, np.uint8)
        self.colour = np.zeros(self.s.shape + (3,), np.float32)
        ox, oy = MID[0] - round(middle[0]), MID[1] - round(middle[1])
        at = np.s_[oy:oy + c.h, ox:ox + c.w]
        rgba = np.array(c.render())
        self.s[at] = rgba[..., 3] > 0
        self.colour[at] = rgba[..., :3]
        whole = [q["name"] for q in c.parts]
        index = np.array(c.P)
        index[index == 0] = 1  # what no part claims is the core's
        part = np.zeros(index.shape, np.uint8)
        self.parts = []
        for i, name in enumerate(names):
            q = {k: v for k, v in (c.parts[whole.index(name)] if name in whole else {"name": name}).items()}
            q.update(props.get(name, {}))
            if i == 0:
                q.pop("parent", None)
                q.pop("explosive", None)
                q.pop("glass", None)
            elif q.get("parent") not in names:
                q["parent"] = names[0]
            self.parts.append(q)
            if name in whole:
                part[index == whole.index(name) + 1] = i
        self.p[at] = part
        for name, test in regions:  # hands what a test(x, y) picks, from the middle, to a part
            ys, xs = np.nonzero(self.s)
            for y, x in zip(ys, xs):
                if test(x - MID[0], y - MID[1]):
                    self.p[y, x] = names.index(name)
        self.guns = [(x + ox, y + oy) for x, y in guns]

    def lit(self):
        return self.colour, self.s, None


def split(name, draw, middle, bodies, hull=2, more=None):
    """bodies: {file: names of its parts, the core first}, or a dict with parts, and if it likes props (of parts), regions, first (extra
    shapes), hull, guns (parts whose guns come first; the others follow, those of `mute` go)."""
    out = os.path.join(REPO, "enemies", name)
    Only.want, Only.first = None, []
    art.Cv = Only
    whole = draw()
    names = [q["name"] for q in whole.parts]
    solid = [(x, y) for y in range(whole.h) for x in range(whole.w) if whole.S[y][x]]
    owner = []
    for g in whole.guns:
        x, y = min(solid, key=lambda q: math.dist(q, g))
        owner.append((g, names[max(whole.P[y][x], 1) - 1]))
    for k, (file, b) in enumerate(bodies.items()):
        b = b if isinstance(b, dict) else {"parts": b}
        Only.want = b.get("from", b["parts"])
        done = Only.done
        if "first" in b:
            Only.first = [b["first"]]
        c = draw()
        Only.first = []
        lead = b.get("guns", [])
        guns = [g for p in lead for g, q in owner if q == p] + [g for g, q in owner if q in b["parts"] and q not in lead and q not in b.get("mute", ())]
        Piece(c, middle, b["parts"], b.get("props", {}), b.get("regions", ()), guns).save(out, file, file != name, hull=b.get("hull", hull))
    art.Cv = Cv


def sides(*names):
    """The same body on the left and on the right."""
    return {"%s_%s" % (names[0], s): ["%s_%s" % (n, s) for n in names] for s in "lr"}


def trident():
    split("trident", art.trident, (279.5, 146), {
        "trident": {"parts": ["keel", "bridge", "foil_l", "foil_r", "aft_foil_l", "aft_foil_r", "keel_tank_l", "keel_tank_r", "prow", "bow_gun", "stern_gun"],
                    "guns": ["bow_gun"]},
        **{k: {"parts": v, "guns": [v[0]]} for k, v in sides("hull", "fin", "tank", "bow", "deck_gun").items()}}, 2)

    def lid():
        c = art.Cv(560, 292)
        C = c.c
        c.part("lid")
        rim = c.part("rim", parent="lid", armor=4)
        c.add("poly", [(C, 204), (C - 28, 172), (C - 23, 126), (C + 23, 126), (C + 28, 172)], "steel", 8, 7)
        c.add("poly", [(C, 204), (C - 28, 172), (C - 27, 162), (C, 192), (C + 27, 162), (C + 28, 172)], "ivory", 3, 4, "ridge", True, rim)
        for k in range(4):
            c.groove([(C - 20, 134 + k * 9), (C + 20, 134 + k * 9)], 1.6, 2)
        c.groove([(C, 128), (C, 186)], 2, 2)
        return c.done()
    split("trident", lid, (279.5, 146), {"lid": ["lid", "rim"]}, 3)


def sunder():
    def braces(side):  # they hold the plate in front of the wing
        def draw(c):
            for x, y in ((80, 106), (112, 106), (146, 108), (184, 124)):
                for q in ([(c.c - x, y), (c.c - x - 3, y + 24)],):
                    c.add("line", q if side == "l" else c._mirror("line", q), "obsidian", 3, 2, "bevel", True, 3 if side == "l" else 4, 7)
        return draw
    split("sunder", art.sunder, (269.5, 150), {
        "sunder": {"parts": ["breech", "chamber", "capacitor_l", "capacitor_r"], "props": {"chamber": {"critical": .2}}},
        **{k: {"parts": v, "first": braces(k[-1])} for k, v in sides("wing", "pod", "wing_cell", "wing_plate", "pod_gun", "flak").items()},
        **{"rail_" + s: {"parts": ["rail_" + s, "muzzle_" + s, "jacket_" + s], "mute": ["muzzle_" + s]} for s in "lr"}}, 3)


def thunderhead():
    def mast(c):  # holds the gondola, behind the middle cell
        c.add("rect", (c.c - 9, 30, c.c + 9, 172), "gunmetal", 5, 4)
        for y in range(48, 160, 14):
            c.groove([(c.c - 8, y), (c.c + 8, y + 6)], 1.4, 2)
    split("thunderhead", art.thunderhead, (279.5, 130), {
        "thunderhead": {"parts": ["keel", "gondola", "turret_l", "turret_r", "bumper"], "first": mast,
                        "props": {"gondola": {"critical": .2}, "bumper": {"name": "bumper", "parent": "gondola", "armor": 6}},
                        "regions": [("bumper", lambda x, y: y > 84 + abs(x) * .1 and abs(x) < 30)]},
        **{n: {"parts": [n, "gas"], "from": [n], "props": {n: {"lift": 0}, "gas": {"name": "gas", "parent": n, "explosive": r}},
               "regions": [("gas", lambda x, y, at=at, a=a, b=b: ((x - at) / a) ** 2 + ((y - h) / b) ** 2 < 1 if (h := {0: -36, 134: -30, 230: -18}[abs(at)]) else False)]}
           for n, at, a, b, r in (("cell_mid", 0, 19, 30, 26), ("cell_in_l", -134, 13, 24, 22), ("cell_in_r", 134, 13, 24, 22),
                                  ("cell_out_l", -230, 10, 18, 18), ("cell_out_r", 230, 10, 18, 18))},
        "coil_in_l": ["coil_in_l"], "coil_in_r": ["coil_in_r"], "coil_out_l": ["coil_out_l"], "coil_out_r": ["coil_out_r"]}, 3)


def helios():
    split("helios", art.helios, (279.5, 92), {
        "helios": {"parts": ["hub", "lens", "tank_l", "tank_r", "jaw_l", "jaw_r"], "props": {"lens": {"critical": .55}}, "hull": 3},
        **{"sail_%d_%s" % (k, s): {"parts": ["strut", "sail_%d_%s" % (k, s), "tip_%d_%s" % (k, s)], "from": ["sail_%d_%s" % (k, s), "tip_%d_%s" % (k, s)],
                                   "regions": [("strut", lambda x, y: math.hypot(x, y) < 84)]} for k in range(3) for s in "lr"}}, 2)


def orrery():
    split("orrery", art.orrery, (164.5, 164.5), {
        "orrery": {"parts": ["heart", "eye", "cell_0", "cell_1", "cell_2"], "props": {"eye": {"critical": .25}}, "hull": 3},
        "inner_0": ["inner_0"], "inner_1": ["inner_1"],
        **{"outer_%d" % k: ["outer_%d" % k, "moon_%d" % k] for k in range(3)}}, 2)


def splinter():
    split("splinter", art.splinter, (284.5, 144), {
        "splinter": {"parts": ["core", "eye", "cell_0", "cell_1", "cell_2", "cell_3"] + ["guard_%d" % k for k in range(3)], "hull": 3,
                     "props": {"eye": {"critical": .12}, **{"guard_%d" % k: {"name": "guard_%d" % k, "parent": "core", "armor": 6} for k in range(3)}},
                     "regions": [("guard_%d" % k, lambda x, y, k=k: 39 < math.hypot(x, y) < 52 and abs((math.degrees(math.atan2(y, x)) - k * 90 + 180) % 360 - 180) < 45)
                                 for k in range(3)]},
        **{"blade_%d" % k: ["blade_%d" % k] for k in range(14)}}, 3)


def black_sun():
    """The shell is cut into its sectors, the rim of the cage with them, from the whole drawing. Under it lie the heart on six spokes and,
    as a picture only, the fire."""
    out = os.path.join(REPO, "enemies", "black_sun")
    c = art.blacksun()
    mid = 209.5, 158
    names = [q["name"] for q in c.parts]
    P = np.array(c.P)
    ys, xs = np.mgrid[0:c.h, 0:c.w]
    sector = (np.degrees(np.arctan2(ys - mid[1], xs - mid[0])) % 360 // 30).astype(int)
    rim = P <= 1

    def piece(file, parts, take, hull, props=None):
        """take: {part: mask}"""
        q = art.Cv(c.w, c.h)
        q.parts = [dict(next(p for p in c.parts if p["name"] == n)) for n in parts]
        q.S = [[False] * c.w for _ in range(c.h)]
        for i, n in enumerate(parts):
            for y, x in np.argwhere(take[n] & np.array(c.S)):
                q.S[y][x], q.P[y][x] = True, i + 1
        img = whole.copy()
        a = np.array(img)
        a[~np.array(q.S)] = 0
        q.render = lambda: a
        guns = [g for g in c.guns if parts[0].startswith("flare") and c.guns.index(g) == int(parts[0][6:])]
        Piece(q, mid, parts, props or {}, (), guns).save(out, file, True, hull=hull)

    whole = c.render()
    for k in range(12):
        me = P == names.index("shell_%d" % k) + 1
        parts, take = ["shell_%d" % k], {"shell_%d" % k: me | rim & (sector == k)}
        if k % 3 == 0:
            parts.append("cell_%d" % (k // 3))
            take[parts[1]] = P == names.index(parts[1]) + 1
        piece("shell_%d" % k, parts, take, 3)
    for k in range(6):
        piece("cap_%d" % k, ["cap_%d" % k], {"cap_%d" % k: P == names.index("cap_%d" % k) + 1}, 3)
    far = np.hypot(xs - mid[0], ys - mid[1])
    for k in range(8):
        hood = P == names.index("hood_%d" % k) + 1
        piece("flare_%d" % k, ["flare_%d" % k, "hood_%d" % k], {"flare_%d" % k: (P == names.index("flare_%d" % k) + 1) | hood & (far < 119), "hood_%d" % k: hood & (far >= 119)}, 2)

    h = art.Cv(c.w, c.h)
    C, cy = mid
    h.part("heart", critical=.55)
    h.part("spokes", parent="heart")
    for k in range(6):
        h.add("line", [pol(C, cy, 18, k * 60), pol(C, cy, 109, k * 60)], "obsidian", 4, 2, "bevel", True, 2, 5)
    h.add("ellipse", box(C, cy, 25), "crimson", 6, 5, "bevel", True, 1)
    h.add("ellipse", box(C, cy, 18), "obsidian", -2, 2, "bevel", False)
    h.glow("ellipse", box(C, cy, 12), "ember")
    Piece(h.done(), mid, ["heart", "spokes"], {}, (), []).save(out, "black_sun", hull=3)
    c.under.crop((round(C) - 112, round(cy) - 112, round(C) + 112, round(cy) + 112)).save(os.path.join(out, "fire.png"))


SHIPS = {"trident": trident, "sunder": sunder, "thunderhead": thunderhead, "helios": helios, "orrery": orrery, "splinter": splinter, "black_sun": black_sun}


def make(name):
    SHIPS[name]()


if __name__ == "__main__":
    with Pool() as pool:
        pool.map(make, sys.argv[1:] or SHIPS, 1)
