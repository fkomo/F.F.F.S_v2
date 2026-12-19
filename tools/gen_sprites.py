"""Generates shaded pixel-art sprites + part masks + skeleton json (format: enemies/README.md).

Shapes are drawn nose-up as polygons per part; shading is computed per pixel:
distance to the part's edge -> rounded height -> normal -> light from top-left ->
5-step colour ramp with ordered dithering, dark outline, panel lines and rivets.

Run:  python tools/gen_sprites.py   (then open the project in the Godot editor once to import)
"""
import json
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

# material -> 5 colours, dark to light
RAMPS = {
    "olive": ["#161a12", "#2c3424", "#465236", "#66744a", "#8f9a68"],
    "red": ["#2a0a0c", "#5c1418", "#932024", "#c83a30", "#ee7a52"],
    "glass": ["#081424", "#103256", "#1c6296", "#44a2d6", "#c4f4ff"],
    "metal": ["#121318", "#262830", "#40434e", "#62677a", "#9aa0b4"],
    "dark": ["#060608", "#0c0c10", "#14141a", "#1c1c24", "#26262e"],
    "hazard": ["#2a1e04", "#6a4c08", "#b88a14", "#e6be36", "#fff1a0"],
    "fire": ["#3a1204", "#8a2c06", "#e05a0a", "#ffa02a", "#fff0a0"],
    "white": ["#1c2438", "#3e4c6e", "#7486ad", "#b4c4e2", "#f2f7ff"],
    "blue": ["#0a1838", "#14327a", "#2058c4", "#4a8cff", "#a6d2ff"],
    "plasma": ["#04203a", "#0a4a7a", "#1290c8", "#4ad8ff", "#e0ffff"],
    "violet": ["#120a1e", "#2a1a44", "#47306e", "#6c4f9c", "#a58fd0"],
    "teal": ["#061614", "#0e302c", "#1a4f48", "#2e7a6c", "#6cb8a4"],
    "chrome": ["#14161c", "#2e323e", "#525a6c", "#8a93a8", "#dbe2f0"],
    "acid": ["#0c2a04", "#1e6a0a", "#3cb818", "#8cf03c", "#eaffc0"],
    "magenta": ["#2a0424", "#6a0a5c", "#c018a8", "#f05ae0", "#ffd0f8"],
}
GLOW = {"fire", "plasma", "acid", "magenta"}  # emissive: bright in the middle, ignores light
MASK_COLORS = ["#ffffff", "#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ff00ff", "#00ffff",
               "#ff8000", "#8000ff", "#0080ff", "#80ff00", "#ff0080"]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
LIGHT = (-0.55, -0.75, 1.0)
DARK_LINE, LIGHT_LINE, RIVET = 1, 2, 3


class Sheet:
    def __init__(self, w, h, base_mat):
        self.w, self.h = w, h
        self.part = Image.new("L", (w, h), 0)  # part index + 1
        self.mat = Image.new("L", (w, h), 0)  # material index
        self.det = Image.new("L", (w, h), 0)  # detail marks
        self.mats = [base_mat]
        self.parts = []
        self.bevel = []
        self.guns = []
        self.tail = None

    def add_part(self, name, parent=None, bevel=4, **props):
        d = {"name": name, "color": MASK_COLORS[len(self.parts)]}
        if parent:
            d["parent"] = parent
        d.update(props)
        self.parts.append(d)
        self.bevel.append(bevel)
        return len(self.parts) - 1

    def _m(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _mirror(self, kind, g):
        if kind == "poly":
            return [(self.w - 1 - x, y) for x, y in g]
        if kind == "line":
            return [(self.w - 1 - x, y) for x, y in g]
        x0, y0, x1, y1 = g  # ellipse / rect bbox
        return (self.w - 1 - x1, y0, self.w - 1 - x0, y1)

    def _draw(self, img, kind, g, val, width=1):
        dr = ImageDraw.Draw(img)
        if kind == "poly":
            dr.polygon(g, fill=val)
        elif kind == "ellipse":
            dr.ellipse(g, fill=val)
        elif kind == "rect":
            dr.rectangle(g, fill=val)
        elif kind == "line":
            dr.line(g, fill=val, width=width)
        elif kind == "ring":  # ellipse outline
            dr.ellipse(g, outline=val, width=width)

    def shape(self, part, mat, kind, g, mirror_part=None):
        """Adds solid pixels to a part (and its mirror twin on the other side)."""
        for p, geom in [(part, g)] + ([(mirror_part, self._mirror(kind, g))] if mirror_part is not None else []):
            self._draw(self.part, kind, geom, p + 1)
            self._draw(self.mat, kind, geom, self._m(mat))

    def paint(self, mat, kind, g, mirror=False):
        """Recolours existing pixels only (never adds solid pixels)."""
        layer = Image.new("L", (self.w, self.h), 0)
        self._draw(layer, kind, g, 1)
        if mirror:
            self._draw(layer, kind, self._mirror(kind, g), 1)
        m = self._m(mat)
        px, pp, mp = layer.load(), self.part.load(), self.mat.load()
        for y in range(self.h):
            for x in range(self.w):
                if px[x, y] and pp[x, y]:
                    mp[x, y] = m

    def detail(self, val, kind, g, mirror=False, width=1, clip=None):
        """Marks panel lines / rivets; clip=part keeps them on that part only."""
        layer = Image.new("L", (self.w, self.h), 0)
        self._draw(layer, kind, g, val, width)
        if mirror:
            self._draw(layer, kind, self._mirror(kind, g), val, width)
        lp, dp, pp = layer.load(), self.det.load(), self.part.load()
        for y in range(self.h):
            for x in range(self.w):
                if lp[x, y] and (clip is None or pp[x, y] == clip + 1):
                    dp[x, y] = lp[x, y]

    def rivets(self, a, b, step=4, mirror=False):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n + 1):
            x = a[0] + (b[0] - a[0]) * i / n
            y = a[1] + (b[1] - a[1]) * i / n
            self.detail(RIVET, "rect", (x, y, x, y), mirror)

    def gun(self, x, y, mirror=False):
        self.guns.append([x, y])
        if mirror:
            self.guns.append([self.w - 1 - x, y])

    def save(self, folder, name, flip=False):
        os.makedirs(folder, exist_ok=True)
        if flip:  # nose down for enemies
            for layer in ("part", "mat", "det"):
                setattr(self, layer, getattr(self, layer).transpose(Image.FLIP_TOP_BOTTOM))
            self.guns = [[x, self.h - 1 - y] for x, y in self.guns]
        self._shade().save(os.path.join(folder, "sprite.png"))
        mask = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        mp, pp = mask.load(), self.part.load()
        for y in range(self.h):
            for x in range(self.w):
                if pp[x, y]:
                    mp[x, y] = hex_rgba(self.parts[pp[x, y] - 1]["color"])
        mask.save(os.path.join(folder, "parts.png"))
        with open(os.path.join(folder, name + ".json"), "w") as f:
            json.dump({"sprite": "sprite.png", "mask": "parts.png", "guns": self.guns, **({"tail": self.tail} if self.tail else {}),
                       "parts": self.parts}, f, indent="\t")

    def _shade(self):
        w, h = self.w, self.h
        P = [[self.part.getpixel((x, y)) for x in range(w)] for y in range(h)]
        M = self.mat.load()
        D = self.det.load()

        # chamfer distance to the nearest pixel of a different part (incl. empty)
        INF = 1e9
        dist = [[0.0 if P[y][x] == 0 else INF for x in range(w)] for y in range(h)]

        def relax(x, y, nx, ny, wgt):
            if not (0 <= nx < w and 0 <= ny < h):
                cand = 0.5 * wgt
            elif P[ny][nx] != P[y][x]:
                cand = 0.5 * wgt
            else:
                cand = dist[ny][nx] + wgt
            if cand < dist[y][x]:
                dist[y][x] = cand

        fwd = [(-1, 0, 1), (0, -1, 1), (-1, -1, 1.414), (1, -1, 1.414)]
        for _ in range(2):
            for y in range(h):
                for x in range(w):
                    if P[y][x]:
                        for dx, dy, wgt in fwd:
                            relax(x, y, x + dx, y + dy, wgt)
            for y in reversed(range(h)):
                for x in reversed(range(w)):
                    if P[y][x]:
                        for dx, dy, wgt in fwd:
                            relax(x, y, x - dx, y - dy, wgt)

        height = [[0.0] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if P[y][x]:
                    r = self.bevel[P[y][x] - 1]
                    t = min(dist[y][x], r) / r
                    height[y][x] = r * math.sqrt(1 - (1 - t) ** 2)

        def H(x, y):
            return height[y][x] if 0 <= x < w and 0 <= y < h else 0.0

        ln = math.sqrt(sum(c * c for c in LIGHT))
        L = [c / ln for c in LIGHT]
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        op = out.load()
        for y in range(h):
            for x in range(w):
                if not P[y][x]:
                    continue
                mat = self.mats[M[x, y]]
                if mat in GLOW:
                    v = 1.0 + min(dist[y][x], 3.0)
                else:
                    gx = (H(x + 1, y) - H(x - 1, y)) * 0.5
                    gy = (H(x, y + 1) - H(x, y - 1)) * 0.5
                    n = (-gx, -gy, 1.0)
                    nl = math.sqrt(n[0] ** 2 + n[1] ** 2 + 1.0)
                    diff = max(0.0, (n[0] * L[0] + n[1] * L[1] + n[2] * L[2]) / nl)
                    # flat surfaces land on ramp step 3; dither only shows on curved edges
                    v = 0.2 + diff * 3.85 + (BAYER[y % 4][x % 4] / 16 - 0.5) * 0.5
                idx = max(1, min(4, round(v)))
                d = D[x, y]
                if d == DARK_LINE:
                    idx = max(1, idx - 1)
                elif d == LIGHT_LINE:
                    idx = min(4, idx + 1)
                elif d == RIVET:
                    idx = max(0, idx - 2)
                # outline: dark on the shadow side, softer on the lit side
                empty = lambda nx, ny: not (0 <= nx < w and 0 <= ny < h) or P[ny][nx] == 0
                if empty(x + 1, y) or empty(x, y + 1):
                    idx = 0
                elif empty(x - 1, y) or empty(x, y - 1):
                    idx = min(idx, 1) if mat not in GLOW else idx
                op[x, y] = hex_rgba(RAMPS[mat][idx])
        return out


def hex_rgba(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def sym(w, left):
    """Closed symmetric polygon from its left half (top to bottom)."""
    return left + [(w - 1 - x, y) for x, y in reversed(left)]


def enemy_fighter():
    W = 120
    s = Sheet(W, W, "olive")
    body = s.add_part("fuselage", bevel=8)
    wl = s.add_part("wing_l", "fuselage", bevel=3, lift=0.5)
    wr = s.add_part("wing_r", "fuselage", bevel=3, lift=0.5)
    tl = s.add_part("tail_l", "fuselage", bevel=3)
    tr = s.add_part("tail_r", "fuselage", bevel=3)
    el = s.add_part("engine_l", "wing_l", bevel=6, thrust=0.5)
    er = s.add_part("engine_r", "wing_r", bevel=6, thrust=0.5)
    tank = s.add_part("fuel_tank", "fuselage", bevel=5, explosive=18)

    # wings + guns (barrels belong to the wing: lose the wing, lose the gun)
    s.shape(wl, "olive", "poly", [(53, 44), (40, 52), (20, 64), (6, 74), (5, 80), (9, 82), (24, 80), (40, 78), (53, 76)], wr)
    s.shape(wl, "metal", "rect", (43, 31, 45, 50), wr)
    s.gun(44, 33, mirror=True)
    s.paint("red", "poly", [(0, 60), (12, 60), (12, 90), (0, 90)], mirror=True)
    s.paint("red", "ellipse", (18, 69, 26, 77), mirror=True)
    s.paint("dark", "ellipse", (20, 71, 24, 75), mirror=True)
    s.detail(DARK_LINE, "line", [(52, 72), (12, 79)], mirror=True)
    s.detail(DARK_LINE, "line", [(28, 76), (28, 80)], mirror=True)
    s.rivets((50, 48), (14, 70), mirror=True)

    # tailplanes
    s.shape(tl, "olive", "poly", [(53, 96), (42, 102), (34, 108), (33, 113), (53, 113)], tr)
    s.paint("red", "poly", [(30, 104), (38, 104), (38, 116), (30, 116)], mirror=True)
    s.detail(DARK_LINE, "line", [(52, 109), (37, 110)], mirror=True)

    # fuselage
    s.shape(body, "olive", "poly", sym(W, [(59.5, 2), (57, 6), (55, 12), (53.5, 22), (52.5, 36), (52, 60),
                                          (52.5, 84), (53.5, 100), (55, 112), (57, 116)]))
    s.paint("red", "poly", [(50, 0), (69, 0), (69, 11), (50, 11)])
    s.paint("glass", "ellipse", (55.5, 18, 63.5, 40))
    s.detail(DARK_LINE, "line", [(55, 29), (64, 29)])
    s.paint("metal", "poly", [(50, 108), (69, 108), (69, 119), (50, 119)])
    for y in (46, 88, 104):
        s.detail(DARK_LINE, "line", [(52, y), (67, y)])
        s.rivets((53, y + 2), (66, y + 2), step=3)
    s.detail(LIGHT_LINE, "line", [(59, 82), (59, 100)])

    # engine nacelles with intake + exhaust glow
    s.shape(el, "metal", "ellipse", (26, 44, 38, 94), er)
    s.paint("dark", "ellipse", (28, 44, 36, 51), mirror=True)
    s.paint("fire", "ellipse", (28, 87, 36, 94), mirror=True)
    s.detail(DARK_LINE, "line", [(27, 62), (37, 62)], mirror=True)
    s.detail(DARK_LINE, "line", [(27, 78), (37, 78)], mirror=True)

    # fuel tank on the spine: hazard striped, the weak spot
    s.shape(tank, "hazard", "ellipse", (54, 54, 65, 80))
    for k in range(-6, 30, 5):
        s.detail(RIVET, "line", [(52, 54 + k), (67, 66 + k)], width=2, clip=tank)
    s.paint("metal", "ellipse", (57, 64, 62, 70))

    s.save(os.path.join(ROOT, "enemies", "plane"), "plane", flip=True)


def player_ship():
    W = 64
    s = Sheet(W, W, "white")
    hull = s.add_part("hull", bevel=6)
    wl = s.add_part("wing_l", "hull", bevel=3, lift=0.5)
    wr = s.add_part("wing_r", "hull", bevel=3, lift=0.5)
    el = s.add_part("engine_l", "hull", bevel=4, thrust=0.5)
    er = s.add_part("engine_r", "hull", bevel=4, thrust=0.5)
    cockpit = s.add_part("cockpit", "hull", bevel=3, critical=0.5)  # pilot: shot up -> ship lost
    reactor = s.add_part("reactor", "hull", bevel=2, explosive=8)  # weak spot behind the cockpit
    s.gun(31, 1)  # nose gun first: the laser fires from here
    s.tail = [31, 61]  # rear weapons: tailgun, mines, wire

    s.shape(wl, "white", "poly", [(27, 24), (16, 36), (4, 48), (3, 53), (7, 55), (18, 52), (27, 50)], wr)
    s.shape(wl, "metal", "rect", (5, 37, 6, 48), wr)
    s.gun(5, 37, mirror=True)
    s.paint("blue", "poly", [(0, 40), (10, 40), (10, 60), (0, 60)], mirror=True)
    s.paint("blue", "poly", [(27, 25), (5, 47), (5, 49), (27, 29)], mirror=True)
    s.detail(DARK_LINE, "line", [(26, 47), (9, 52)], mirror=True)

    s.shape(el, "metal", "ellipse", (18, 36, 26, 62), er)
    s.paint("dark", "ellipse", (19, 36, 25, 40), mirror=True)
    s.paint("plasma", "ellipse", (19, 56, 25, 62), mirror=True)
    s.detail(DARK_LINE, "line", [(19, 48), (25, 48)], mirror=True)

    s.shape(hull, "white", "poly", sym(W, [(31.5, 0), (30, 4), (28.5, 10), (27.5, 20), (27, 32), (26.5, 46),
                                          (27, 54), (28.5, 60), (30, 63)]))
    s.paint("blue", "poly", [(25, 0), (38, 0), (38, 7), (25, 7)])
    s.shape(cockpit, "glass", "ellipse", (29, 12, 34, 28))
    s.shape(reactor, "plasma", "ellipse", (29.5, 34, 33.5, 46))
    s.detail(DARK_LINE, "line", [(27, 30), (36, 30)])
    s.detail(DARK_LINE, "line", [(27, 54), (36, 54)])
    s.rivets((28, 40), (28, 52), step=3, mirror=True)

    s.save(os.path.join(ROOT, "player"), "player")


if __name__ == "__main__":
    enemy_fighter()
    player_ship()
    print("sprites written")
