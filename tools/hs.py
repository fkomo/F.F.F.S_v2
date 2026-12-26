"""Hard-surface pixel sprite renderer (used by the ship generators and tools/gen_icons.py).
Shapes build a height map in layers (raised plates, engraved grooves, recessed trenches, bolts);
lighting = normals from the height map + cast shadows + ambient occlusion + specular,
quantised to hue-shifted ramps with ordered dithering. Emissive materials glow and spill light."""
import math

from PIL import Image, ImageDraw

RAMPS = {  # dark -> light, hue-shifted (cool shadows, warm highlights)
    "gunmetal": ["#0b0d15", "#181c29", "#262d3d", "#3a4356", "#556178", "#7a879d", "#aeb9ca", "#e4eaf2"],
    "ivory": ["#16110d", "#30261e", "#504235", "#77654f", "#9d8a6d", "#c3b391", "#e3d8ba", "#fbf6e6"],
    "crimson": ["#16050b", "#330b15", "#571321", "#811d2e", "#ab2d3b", "#d24e4f", "#ee8a74", "#ffd0b4"],
    "violet": ["#0d0918", "#1c1433", "#2e2152", "#433173", "#5d4795", "#8169b7", "#ad9bd8", "#e2d8f6"],
    "teal": ["#051211", "#0b2523", "#133d3a", "#1d5a54", "#2c7b70", "#4aa292", "#86cbb6", "#cdf0e2"],
    "gold": ["#170f05", "#35230a", "#5c3e12", "#8a5d1b", "#b8832b", "#dcae48", "#f4d77c", "#fff6cc"],
    "chitin": ["#0a0b08", "#171b12", "#262e1b", "#384427", "#4f5f35", "#6e7f49", "#9aa86c", "#d4dcaa"],
    "steel": ["#0e1119", "#1d2332", "#2f3849", "#465267", "#64728a", "#8d9bb1", "#c1cbda", "#f0f4fa"],
    "glass": ["#030c18", "#08192e", "#0f2c4c", "#184670", "#24689a", "#3c90c0", "#78c4e6", "#dcf6ff"],
    "redglass": ["#14040a", "#2c0914", "#4a1020", "#721a2a", "#9e2a34", "#c84a44", "#ec8a6a", "#ffe0c8"],
    "obsidian": ["#060509", "#0e0c14", "#18151f", "#24202e", "#332e40", "#4a4359", "#6e6680", "#a8a0b8"],
    # paint of the player's planes (tools/planes.py)
    "white": ["#141826", "#2b3348", "#4d5a76", "#7686a4", "#a3b2cc", "#c9d5e6", "#e6eef8", "#ffffff"],
    "scarlet": ["#1c0508", "#470c10", "#7a1518", "#ad2220", "#d83a2c", "#f0603f", "#ff9468", "#ffd6b8"],
    "canary": ["#1c1204", "#4a2f08", "#85560c", "#bf8412", "#eab022", "#ffd044", "#ffe788", "#fffbdc"],
    "azure": ["#060d20", "#0d1f48", "#143878", "#1c57ac", "#2c7cd8", "#54a4f2", "#96ccff", "#e0f2ff"],
    "olive": ["#0c0f08", "#1c2412", "#30391c", "#475228", "#626d38", "#818b4e", "#aab076", "#dcdfb4"],
}
GLOWS = {
    "plasma": ["#0a3a5a", "#1278b0", "#2ab8f0", "#7ae4ff", "#e8fcff"],
    "acid": ["#1a4a08", "#3a9a12", "#6cd828", "#b4ff6a", "#f4ffd8"],
    "magenta": ["#4a0840", "#9a1488", "#e030c8", "#ff7ae8", "#ffe0fa"],
    "ember": ["#5a1404", "#b03a08", "#f07418", "#ffb860", "#fff4d0"],
    "red": ["#4a0408", "#a00c14", "#e82a24", "#ff7a5a", "#ffe0d0"],
}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
L = (-0.45, -0.62, 0.64)
_ln = math.sqrt(sum(v * v for v in L))
L = tuple(v / _ln for v in L)
HV = (L[0], L[1], L[2] + 1.0)
_hn = math.sqrt(sum(v * v for v in HV))
HV = tuple(v / _hn for v in HV)


def hexc(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self, w=120, h=120, zoom=1.0):
        """zoom: shrinks every shape around the centre; line widths, bevels and grain stay as they are."""
        self.w, self.h, self.zoom = w, h, zoom
        self.S = [[False] * w for _ in range(h)]
        self.H = [[0.0] * w for _ in range(h)]
        self.M = [[None] * w for _ in range(h)]
        self.P = [[0] * w for _ in range(h)]
        self.parts = []

    def part(self, name, **props):
        self.parts.append(dict(name=name, **props))
        return len(self.parts)

    # --- rasterising -----------------------------------------------------------------------------
    def _mask(self, kind, g, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        dr = ImageDraw.Draw(im)
        if self.zoom != 1.0:
            g = self.zoomed(g)
        if kind == "poly":
            dr.polygon(g, fill=255)
        elif kind == "ellipse":
            dr.ellipse(g, fill=255)
        elif kind == "rect":
            dr.rectangle(g, fill=255)
        elif kind == "line":
            dr.line(g, fill=255, width=width)
        elif kind == "ring":
            dr.ellipse(g, outline=255, width=width)
        px = im.load()
        return [[px[x, y] > 0 for x in range(self.w)] for y in range(self.h)]

    def zoomed(self, g):
        """A shape (points, or a flat box) as zoom draws it."""
        mid = (self.w - 1) / 2, (self.h - 1) / 2
        if not isinstance(g[0], (tuple, list)):
            return tuple(mid[i % 2] + (v - mid[i % 2]) * self.zoom for i, v in enumerate(g))
        return [self.zoomed(q) for q in g]

    def _dist(self, m):
        """Chamfer distance to the mask edge, inside the mask."""
        w, h = self.w, self.h
        INF = 1e9
        d = [[INF if m[y][x] else 0.0 for x in range(w)] for y in range(h)]
        nb = [(-1, 0, 1.0), (0, -1, 1.0), (-1, -1, 1.414), (1, -1, 1.414)]
        for y in range(h):
            for x in range(w):
                if m[y][x]:
                    for dx, dy, c in nb:
                        nx, ny = x + dx, y + dy
                        v = (d[ny][nx] if 0 <= nx < w and 0 <= ny < h else 0.0) + c
                        if v < d[y][x]:
                            d[y][x] = v
        for y in reversed(range(h)):
            for x in reversed(range(w)):
                if m[y][x]:
                    for dx, dy, c in nb:
                        nx, ny = x - dx, y - dy
                        v = (d[ny][nx] if 0 <= nx < w and 0 <= ny < h else 0.0) + c
                        if v < d[y][x]:
                            d[y][x] = v
        return d

    # --- operations --------------------------------------------------------------------------------
    def add(self, kind, g, mat=None, h=2.0, bevel=2.0, profile="bevel", solid=True, part=None, width=1, mirror=False):
        """Raise (h > 0) or sink (h < 0) an area. solid: adds pixels; else only affects existing ones."""
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            m = self._mask(kind, geom, width)
            d = self._dist(m)
            for y in range(self.h):
                for x in range(self.w):
                    if not m[y][x] or (not solid and not self.S[y][x]):
                        continue
                    t = d[y][x]
                    if profile == "bevel":
                        p = min(t, bevel) / bevel
                    elif profile == "dome":
                        u = min(t / bevel, 1.0)
                        p = math.sqrt(1 - (1 - u) ** 2)
                    elif profile == "ridge":  # sharp facets
                        p = t / bevel
                    else:
                        p = 1.0
                    self.H[y][x] += h * p
                    self.S[y][x] = True
                    if mat:
                        self.M[y][x] = mat
                    if part:
                        self.P[y][x] = part

    def paint(self, kind, g, mat, mirror=False, width=1):
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            m = self._mask(kind, geom, width)
            for y in range(self.h):
                for x in range(self.w):
                    if m[y][x] and self.S[y][x]:
                        self.M[y][x] = mat

    def groove(self, pts, depth=1.2, width=1, mirror=False):
        self.add("line", pts, None, -depth, 1, "flat", solid=False, width=width, mirror=mirror)

    def bolt(self, x, y, mirror=False):
        for gx in [x] + ([self.w - 1 - x] if mirror else []):
            xi, yi = int(round(gx)), int(round(y))
            if 0 <= xi < self.w and 0 <= yi < self.h and self.S[yi][xi]:
                self.H[yi][xi] += 0.9

    def erase(self, kind, g, mirror=False):
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            m = self._mask(kind, geom)
            for y in range(self.h):
                for x in range(self.w):
                    if m[y][x]:
                        self.S[y][x] = False
                        self.H[y][x] = 0.0
                        self.M[y][x] = None
                        self.P[y][x] = 0

    def _mirror(self, kind, g):
        if kind in ("poly", "line"):
            return [(self.w - 1 - x, y) for x, y in g]
        x0, y0, x1, y1 = g
        return (self.w - 1 - x1, y0, self.w - 1 - x0, y1)

    # --- rendering ---------------------------------------------------------------------------------
    def render(self):
        w, h = self.w, self.h
        S, H, M = self.S, self.H, self.M

        def hh(x, y):
            return H[y][x] if 0 <= x < w and 0 <= y < h and S[y][x] else -3.0

        # emissive distance field for light spill
        glow_px = [(x, y, M[y][x]) for y in range(h) for x in range(w) if S[y][x] and M[y][x] in GLOWS]
        spill = [[None] * w for _ in range(h)]
        for gx, gy, gm in glow_px:
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = gx + dx, gy + dy
                    if 0 <= x < w and 0 <= y < h and S[y][x] and M[y][x] not in GLOWS:
                        k = max(0.0, 1 - math.hypot(dx, dy) / 4.5)
                        if spill[y][x] is None or k > spill[y][x][0]:
                            spill[y][x] = (k, gm)

        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        op = out.load()
        for y in range(h):
            for x in range(w):
                if not S[y][x]:
                    continue
                mat = M[y][x] or "gunmetal"
                edge = not (hh(x + 1, y) > -3 and hh(x, y + 1) > -3 and hh(x - 1, y) > -3 and hh(x, y - 1) > -3)
                if mat in GLOWS:
                    ramp = GLOWS[mat]
                    inner = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if hh(x + dx, y + dy) > -3 and M[min(h - 1, max(0, y + dy))][min(w - 1, max(0, x + dx))] == mat)
                    idx = 1 + min(3, inner // 3) + (1 if inner == 9 else 0)
                    op[x, y] = hexc(ramp[min(4, idx)]) + (255,)
                    continue
                nx = -(hh(x + 1, y) - hh(x - 1, y)) * 0.5
                ny = -(hh(x, y + 1) - hh(x, y - 1)) * 0.5
                nl = math.sqrt(nx * nx + ny * ny + 1)
                n = (nx / nl, ny / nl, 1 / nl)
                diff = max(0.0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2])
                spec = max(0.0, n[0] * HV[0] + n[1] * HV[1] + n[2] * HV[2]) ** 28
                # cast shadow: walk toward the light, blocked if terrain rises above the ray
                shadow = 1.0
                for t in range(1, 8):
                    sx, sy = int(round(x + (-L[0] / 0.77) * t)), int(round(y + (-L[1] / 0.77) * t))
                    if hh(sx, sy) > H[y][x] + t * 0.55:
                        shadow = 0.6
                        break
                # ambient occlusion: crevices darker
                tot, cnt = 0.0, 0
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        v = hh(x + dx, y + dy)
                        if v > -3:
                            tot += max(0.0, v - H[y][x])
                            cnt += 1
                ao = min(0.35, tot / max(cnt, 1) * 0.22)
                v = (0.28 + 0.72 * diff) * shadow - ao + spec * 0.55
                ramp = RAMPS[mat]
                n_r = len(ramp)
                f = v * (n_r - 1.6) + (BAYER[y % 4][x % 4] / 16 - 0.5) * 0.55
                idx = max(1, min(n_r - 1, int(round(f))))
                if edge:
                    idx = 0 if (hh(x + 1, y) <= -3 or hh(x, y + 1) <= -3) else max(1, idx - 2)
                elif hh(x - 2, y) <= -3 or hh(x, y - 2) <= -3 or hh(x - 1, y - 1) <= -3:
                    idx = min(n_r - 1, idx + 1)  # rim light on the lit edge
                r, g, b = hexc(ramp[idx])
                sp = spill[y][x]
                if sp and not edge:
                    gr, gg, gb = hexc(GLOWS[sp[1]][3])
                    k = sp[0] * 0.45
                    r, g, b = int(r + (gr - r) * k), int(g + (gg - g) * k), int(b + (gb - b) * k)
                op[x, y] = (r, g, b, 255)
        return out

    # --- game export -------------------------------------------------------------------------------
    def assign(self, kind, g, part, mirror=False, width=1):
        """Hands the solid pixels inside a shape to a part (1-based index from part())."""
        for geom in [g] + ([self._mirror(kind, g)] if mirror else []):
            m = self._mask(kind, geom, width)
            for y in range(self.h):
                for x in range(self.w):
                    if m[y][x] and self.S[y][x]:
                        self.P[y][x] = part

    def save(self, folder, name, guns, own=False, over=None, **props):
        """Writes sprite.png, parts.png and <name>.json (format: enemies/README.md). own: a second body in a ship's
        folder (a jaw, a link): <name>.png and <name>_parts.png instead. over(image): paints on the rendered sprite.
        Pixels never assigned belong to the first part (the core). props: keys for the whole ship."""
        import colorsys
        import json
        import os
        os.makedirs(folder, exist_ok=True)
        sprite, parts_png = (name + ".png", name + "_parts.png") if own else ("sprite.png", "parts.png")
        im = self.render()
        if over:
            over(im)
        im.save(os.path.join(folder, sprite))
        cols = []
        for i in range(len(self.parts)):  # distinct, exact mask colours
            if i == 0:
                cols.append((255, 255, 255))
                continue
            r, g, b = colorsys.hsv_to_rgb(((i * 0.381966) % 1.0), 1.0 if i % 2 else 0.7, 1.0)
            cols.append((int(r * 255), int(g * 255), int(b * 255)))
        assert len(set(cols)) == len(cols)
        mask = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        mp = mask.load()
        for y in range(self.h):
            for x in range(self.w):
                if self.S[y][x]:
                    mp[x, y] = cols[max(self.P[y][x], 1) - 1] + (255,)
        mask.save(os.path.join(folder, parts_png))
        parts = []
        for i, p in enumerate(self.parts):
            d = dict(p)
            d["color"] = "#%02x%02x%02x" % cols[i]
            parts.append(d)
        snapped = []
        for gx, gy in guns:  # a gun point must sit on a solid pixel: take the nearest one
            best = min(((x - gx) ** 2 + (y - gy) ** 2, x, y) for y in range(self.h) for x in range(self.w) if self.S[y][x])
            snapped.append((best[1], best[2]))
        guns = snapped
        with open(os.path.join(folder, name + ".json"), "w") as f:
            json.dump({"sprite": sprite, "mask": parts_png, "guns": [[round(x), round(y)] for x, y in guns],
                       **props, "parts": parts}, f, indent="\t")
