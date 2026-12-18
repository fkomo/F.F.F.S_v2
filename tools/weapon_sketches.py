"""Weapon concept sheets: every weapon (old and proposed) at its 3 tiers, drawn over the real ship
sprites and a crop of the real ground, with the game's bitmap fonts (parsed from pixui.gd).
run: python tools/weapon_sketches.py -> docs/sketches/weapons/weapon_<name>.png + crates_<n>.png
Design notes: docs/weapon-arsenal.md. Sketches only: nothing here is used by the game."""
import math
import os
import random
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(REPO, "docs", "sketches", "weapons")
SRC = open(os.path.join(REPO, "pixui.gd"), encoding="utf-8").read()
GLYPHS = dict(re.findall(r'"(.)": "([01]{35})"', SRC))
BIG = {k: re.findall(r'"([.#]+)"', v) for k, v in re.findall(r'"(.)": \[((?:"[.#]+",? ?){9})\]', SRC)}
ICONS = dict(re.findall(r'"(\w+)": "([01]{49})"', SRC))
ICONS.update({  # proposed 7x7 HUD icons for the new weapons
    "rail": "0001000000100000010000011100001110001111100010100",
    "arc": "0000110000110000110000111110000110000110000110000",
    "flame": "0001000001100001101001011010111011111111110111110",
    "flak": "1001001010101000000011101110000000101010110010010",
    "saw": "0101010111111011000111101111110001101111110101010",
    "hook": "0011100000100000010000001001100100110010001111100",
    "grav": "0111110100000110111011010101101110110000010111110",
    "mod": "0011100011111011101111101111111011101111100011100",
})


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


INK, SLATE, STEEL, MIST, WHITE = map(hexc, ("1a1c2c", "333c57", "566c86", "94b0c2", "f4f4f4"))
YELLOW, ORANGE, RED, GREEN, CYAN, BLUE = map(hexc, ("ffcd75", "ef7d57", "b13e53", "a7f070", "73eff7", "41a6f6"))
PURPLE, BLACK = hexc("b55cff"), (0, 0, 0, 255)
PW, PH = 300, 230  # one sketch panel, base viewport px (the game renders at 960x540)
CAP = 46  # caption under a panel
NOSE = (150, 178)
WINGS = ((136, 196), (164, 196))


def a(c, alpha):
    return c[:3] + (max(0, min(255, int(alpha))),)


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)


def heading(ang):
    """ang 0 = straight up the screen, positive = to the right."""
    return math.sin(ang), -math.cos(ang)


# --- text ----------------------------------------------------------------------------------------
def bits(d, x, y, rows, c, s=1):
    for r, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in "1#":
                d.rectangle((x + i * s, y + r * s, x + i * s + s - 1, y + r * s + s - 1), fill=c)


def text(d, x, y, t, c, s=1):
    for ox, col in ((s, BLACK), (0, c)):
        xx = x + ox
        for ch in t.upper():
            g = GLYPHS.get(ch)
            if g:
                bits(d, xx, y + ox, [g[i:i + 5] for i in range(0, 35, 5)], col, s)
            xx += 6 * s


def big(d, x, y, t, c, s=1, c2=None):
    for ox, col in ((s, BLACK), (0, None)):
        xx = x + ox
        for ch in t.upper():
            g = BIG.get(ch, BIG[" "])
            for r, row in enumerate(g):
                bits(d, xx, y + ox + r * s, [row], col or (c2 if c2 and r >= 5 else c), s)
            xx += (len(g[0]) + 1) * s
    return xx - x


def icon(d, x, y, name, c, s=1):
    g = ICONS[name]
    rows = [g[i:i + 7] for i in range(0, 49, 7)]
    bits(d, x + s, y + s, rows, BLACK, s)
    bits(d, x, y, rows, c, s)


# --- scene ---------------------------------------------------------------------------------------
_GROUND = Image.open(os.path.join(REPO, "docs", "screens", "gameplay.png")).convert("RGB")


def ground(seed):
    """Crop of the real terrain (no ships or HUD in it), darkened so the effects read."""
    x0, y0 = ((1080, 380), (1100, 400), (1060, 360))[seed % 3]
    im = _GROUND.crop((x0, y0, x0 + PW * 2, y0 + PH * 2)).resize((PW, PH), Image.BOX)
    if seed % 2:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return Image.eval(im, lambda v: int(v * 0.62)).convert("RGBA")


class Ship:
    def __init__(self, name, pos, scale=0.6, rot=0.0, shield=False, player=False):
        folder = os.path.join(REPO, "player" if player else os.path.join("enemies", name))
        spr = Image.open(os.path.join(folder, "sprite.png")).convert("RGBA")
        prt = Image.open(os.path.join(folder, "parts.png")).convert("RGBA")
        size = (max(1, round(spr.width * scale)), max(1, round(spr.height * scale)))
        self.img, self.parts = spr.resize(size, Image.NEAREST), prt.resize(size, Image.NEAREST)
        if rot:
            self.img = self.img.rotate(rot, Image.NEAREST, expand=True)
            self.parts = self.parts.rotate(rot, Image.NEAREST, expand=True)
        self.pos, self.shield = pos, shield
        self.ox = round(pos[0] - self.img.width / 2)
        self.oy = round(pos[1] - self.img.height / 2)
        self.px = self.img.load()

    def solid(self, p):
        x, y = int(p[0]) - self.ox, int(p[1]) - self.oy
        return 0 <= x < self.img.width and 0 <= y < self.img.height and self.px[x, y][3] > 0

    def hole(self, p, r, rng, char=True):
        """Ragged crater with a charred rim, like destructible._damage + _scorch."""
        cx, cy = p[0] - self.ox, p[1] - self.oy
        R = int(r) + 3
        for y in range(int(cy) - R, int(cy) + R + 1):
            for x in range(int(cx) - R, int(cx) + R + 1):
                if not (0 <= x < self.img.width and 0 <= y < self.img.height):
                    continue
                d = math.hypot(x - cx, y - cy)
                c = self.px[x, y]
                if c[3] == 0:
                    continue
                if d <= r * rng.uniform(0.75, 1.15) and (d < r - 0.5 or rng.random() < 0.6) or d < 0.8:
                    self.px[x, y] = (0, 0, 0, 0)
                elif char and d <= r + 3:
                    k = 0.35 + 0.15 * (d - r)
                    self.px[x, y] = (int(c[0] * k), int(c[1] * k * 0.9), int(c[2] * k * 0.8), 255)

    def near_solid(self, p, reach=30):
        for rr in range(reach):
            for k in range(max(1, rr * 6)):
                ang = k / max(1, rr * 6) * math.tau
                q = (p[0] + math.cos(ang) * rr, p[1] + math.sin(ang) * rr)
                if self.solid(q):
                    return (int(q[0]), int(q[1]))
        return p

    def solid_points(self, rng, n, box=None):
        """n random solid pixels (world coords), optionally inside box (x0, y0, x1, y1)."""
        pts = [(x + self.ox, y + self.oy) for y in range(self.img.height) for x in range(self.img.width)
               if self.px[x, y][3] and (box is None or box[0] <= x + self.ox <= box[2] and box[1] <= y + self.oy <= box[3])]
        return rng.sample(pts, min(n, len(pts)))

    def detach(self, p):
        """Cut out the part (parts.png colour) under p and return it as a loose piece."""
        x, y = int(p[0]) - self.ox, int(p[1]) - self.oy
        key = self.parts.getpixel((x, y))
        piece = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        pp, qp = piece.load(), self.parts.load()
        for yy in range(self.img.height):
            for xx in range(self.img.width):
                if qp[xx, yy] == key and self.px[xx, yy][3]:
                    pp[xx, yy] = self.px[xx, yy]
                    self.px[xx, yy] = (0, 0, 0, 0)
        return piece

    def draw(self, sc):
        sh = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        sh.putalpha(self.img.getchannel("A").point(lambda v: 95 if v else 0))
        sc.base.alpha_composite(sh, (self.ox + 9, self.oy + 13))
        sc.base.alpha_composite(self.img, (self.ox, self.oy))
        if self.shield:
            w, h = self.img.width / 2 + 7, self.img.height / 2 + 7
            sc.fd.ellipse((self.pos[0] - w, self.pos[1] - h, self.pos[0] + w, self.pos[1] + h),
                          outline=a(CYAN, 110), width=1)


class Scene:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.base = ground(seed)
        self.mid = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))  # smoke, debris, solid things
        self.fx = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))  # additive glow layer
        self.md, self.fd = ImageDraw.Draw(self.mid), ImageDraw.Draw(self.fx)
        self.ships = []
        self.player = None
        self.pieces = []

    def ship(self, name, pos, scale=0.6, **k):
        s = Ship(name, pos, scale, **k)
        self.ships.append(s)
        return s

    def add_player(self, shield=False):
        self.player = Ship("player", (150, 200), 0.75, player=True)
        self.player.shield = shield

    def hit_ship(self, p):
        for s in self.ships:
            if s.solid(p):
                return s

    # ---- shots
    def shoot(self, a0, ang, energy, crater, col, rng_len=400, dash=(7, 9), width=1, head=True):
        """March 1 px, chew `energy` pixels through any ship in the way, draw tracers behind."""
        dx, dy = heading(ang)
        x, y = a0
        path = []
        hits = 0
        for i in range(rng_len):
            x, y = x + dx, y + dy
            if not (-20 < x < PW + 20 and -20 < y < PH + 20):
                break
            path.append((x, y))
            s = self.hit_ship((x, y))
            if s:
                s.hole((x, y), crater, self.rng)
                hits += 1
                if hits == 1:
                    self.sparks((x, y), 5, YELLOW, (ang + math.pi, 0.9))
                if hits >= energy:
                    break
        on, off = dash
        k = 0
        seg = []
        for i, p in enumerate(path):
            if self.hit_ship(p) is None and (i % (on + off)) < on:
                seg.append(p)
            elif seg:
                self.glow_line(seg[0], seg[-1], col, width, 200)
                seg = []
        if seg:
            self.glow_line(seg[0], seg[-1], col, width, 200)
        if head and path:
            self.dot(path[-1], 1.5, WHITE)
        return path[-1] if path else a0

    def glow_line(self, p, q, col, w=1, alpha=255):
        self.fd.line([p, q], fill=a(col, alpha), width=w)

    def dot(self, p, r, col, alpha=255, layer=None):
        d = layer or self.fd
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=a(col, alpha))

    def ring(self, p, r, col, alpha=200, w=1):
        self.fd.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=a(col, alpha), width=w)

    def sparks(self, p, n, col, cone=None):
        for _ in range(n):
            ang = self.rng.uniform(0, math.tau) if cone is None else cone[0] + self.rng.uniform(-cone[1], cone[1])
            L = self.rng.uniform(3, 9)
            q = (p[0] + math.sin(ang) * L, p[1] - math.cos(ang) * L)
            self.fd.line([p, q], fill=a(col, 230), width=1)

    def fireball(self, p, r):
        for k, col in ((1.0, a(RED, 70)), (0.75, a(ORANGE, 110)), (0.45, a(YELLOW, 150)), (0.18, a(WHITE, 200))):
            self.dot(p, r * k, col)
        self.ring(p, r * 1.3, YELLOW, 90)
        self.sparks(p, 10, YELLOW)

    def smoke(self, p, r, alpha=110):
        g = self.rng.randint(70, 110)
        self.dot(p, r, (g, g, g + 5), alpha, self.md)

    def muzzle(self, p, col, r=3):
        self.dot(p, r, col, 200)
        self.dot(p, r * 0.5, WHITE)

    def bolt(self, p, q, col, jag=5, w=1):
        """Jagged lightning between p and q, a bright core over a wider dim stroke."""
        n = max(3, int(math.dist(p, q) / 7))
        pts = [p]
        for i in range(1, n):
            t = i / n
            nx, ny = -(q[1] - p[1]), q[0] - p[0]
            L = math.hypot(nx, ny) or 1
            o = self.rng.uniform(-jag, jag)
            pts.append((p[0] + (q[0] - p[0]) * t + nx / L * o, p[1] + (q[1] - p[1]) * t + ny / L * o))
        pts.append(q)
        self.fd.line(pts, fill=a(col, 120), width=w + 2)
        self.fd.line(pts, fill=a(WHITE, 255), width=w)

    def enemy_shots(self, n):
        for _ in range(n):
            p = (self.rng.uniform(20, PW - 20), self.rng.uniform(80, 170))
            self.glow_line(p, (p[0] - 2, p[1] - 6), RED, 1, 180)
            self.dot(p, 1.2, hexc("ff4d6d"))

    def render(self):
        for s in self.ships:
            s.draw(self)
        if self.player:
            self.player.draw(self)
            if self.player.shield:
                self.ring(self.player.pos, 30, CYAN, 90)
        out = self.base
        out.alpha_composite(self.mid)
        for piece, at in self.pieces:
            out.alpha_composite(piece, at)
        # additive glow: blurred and sharp fx added onto the frame
        black = Image.new("RGBA", (PW, PH), BLACK)
        pre = Image.alpha_composite(black, self.fx).convert("RGB")
        glow = pre.filter(ImageFilter.GaussianBlur(3))
        rgb = ImageChops.add(ImageChops.add(out.convert("RGB"), glow), pre)
        return rgb.convert("RGBA")


# --- weapons: one function per weapon, tier t in 1..3 --------------------------------------------
def gun(sc, t):
    sc.ship("hammer", (150, 58), 0.75)
    sc.ship("warden", (52, 70))
    sc.add_player()
    if t == 1:
        sc.muzzle(NOSE, YELLOW)
        sc.shoot(NOSE, 0.0, 12, 1, YELLOW)
    elif t == 2:
        for g in WINGS:
            sc.muzzle(g, YELLOW)
            sc.shoot(g, 0.0, 12, 1, YELLOW)
    else:
        sc.muzzle(NOSE, YELLOW, 4)
        for k in range(5):
            sc.shoot(NOSE, (k - 2) * 0.14, 10, 1, YELLOW)


def rocket(sc, t):
    tg = [sc.ship("hammer", (150, 58)), sc.ship("strider", (60, 90)), sc.ship("kite", (240, 80))]
    sc.add_player()

    def fly(path, boom=True, r=25):
        for i in range(len(path) - 1):
            sc.smoke(path[i], 2 + i * 0.25, 70)
        end = path[-1]
        if boom:
            s = sc.hit_ship(end) or min(sc.ships, key=lambda s: math.dist(s.pos, end))
            s.hole(end, r, sc.rng)
            sc.fireball(end, r * 0.55)
        else:  # still flying
            p, q = path[-2], path[-1]
            sc.glow_line(p, q, hexc("dfe6e9"), 2)
            sc.dot(p, 2, ORANGE)

    def line(p, q, n=14):
        return [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]

    def curve(p, c, q, n=16):
        return [((1 - u) ** 2 * p[0] + 2 * (1 - u) * u * c[0] + u * u * q[0],
                 (1 - u) ** 2 * p[1] + 2 * (1 - u) * u * c[1] + u * u * q[1]) for u in (i / n for i in range(n + 1))]
    if t == 1:
        fly(line(NOSE, (150, 66)))
    elif t == 2:
        fly(line(WINGS[0], (136, 70)))
        fly(line(WINGS[1], (164, 110), 8), boom=False)
    else:  # swarm of 4 mini rockets, weak homing, small blasts
        for g, c, q in ((WINGS[0], (40, 170), (62, 92)), (WINGS[0], (110, 120), (140, 62)),
                        (WINGS[1], (200, 130), (160, 66)), (WINGS[1], (270, 160), (238, 84))):
            fly(curve(g, c, q), r=13)


def laser(sc, t):
    e = sc.ship("warden", (150, 66))
    sc.ship("kite", (60, 70))
    sc.ship("kite", (240, 70))
    sc.add_player()
    w = (1, 3, 1)[t - 1]
    end = sc.shoot(NOSE, 0.0, (24, 12, 12)[t - 1], (1, 2, 1)[t - 1], CYAN, dash=(400, 0), width=w, head=False)
    sc.glow_line(NOSE, end, WHITE, max(1, w - 2))
    sc.dot(end, 3 + w, CYAN)
    sc.dot(end, 1.5 + w * 0.5, WHITE)
    sc.muzzle(NOSE, CYAN, 3 + w)
    if t == 3:  # prism: the beam splits at its first hit into three short cutters
        for ang in (-0.9, 0.0, 0.9):
            q = sc.shoot(end, ang, 14, 1, CYAN, rng_len=60, dash=(400, 0), head=False)
            sc.glow_line(end, q, WHITE)
        sc.ring(end, 6, CYAN)


def railgun(sc, t):
    sc.ship("warden", (150, 96))
    sc.ship("hammer", (150, 30), scale=0.5)
    sc.ship("strider", (55, 70))
    sc.add_player()
    # charge glow at the nose
    for r, al in ((9, 60), (6, 120), (3, 255)):
        sc.dot(NOSE, r, BLUE if r > 3 else WHITE, al)
    angs = [0.0] if t < 3 else [-0.12, 0.0, 0.12]
    for ang in angs:
        end = sc.shoot(NOSE, ang, 400, 1, WHITE, dash=(400, 0), head=False)
        sc.glow_line(NOSE, end, BLUE, 3, 70)
        if t == 2:  # shock trail: pocks beside the path through anything solid
            dx, dy = heading(ang)
            for i in range(0, 220, 5):
                for side in (-4, 4):
                    p = (NOSE[0] + dx * i - dy * side * sc.rng.uniform(0.6, 1.2), NOSE[1] + dy * i + dx * side)
                    s = sc.hit_ship(p)
                    if s:
                        s.hole(p, 1.5, sc.rng)
            for i in range(0, 220, 14):
                p = (NOSE[0] + dx * i, NOSE[1] + dy * i)
                sc.ring(p, 3, BLUE, 80)


def arc(sc, t):
    tg = [sc.ship("war_halo", (150, 70), shield=True), sc.ship("kite", (60, 104), shield=True),
          sc.ship("kite", (244, 96), shield=True), sc.ship("war_halo", (70, 28), scale=0.45, shield=True),
          sc.ship("kite", (230, 26), scale=0.5, shield=True)]
    sc.add_player()
    chain = [tg[0], tg[1], tg[3], tg[2], tg[4]][:(1, 3, 5)[t - 1]]
    p = NOSE
    sc.muzzle(NOSE, CYAN, 4)
    for s in chain:
        q = (s.pos[0] + sc.rng.uniform(-6, 6), s.pos[1] + s.img.height / 2 - 6)
        sc.bolt(p, q, CYAN)
        w, h = s.img.width / 2 + 7, s.img.height / 2 + 7  # shield lights up and cracks
        sc.fd.ellipse((s.pos[0] - w, s.pos[1] - h, s.pos[0] + w, s.pos[1] + h), outline=a(CYAN, 230), width=2)
        for _ in range(4):  # surface scorch only
            s.hole((q[0] + sc.rng.uniform(-8, 8), q[1] + sc.rng.uniform(-10, 2)), 1, sc.rng)
        sc.sparks(q, 8, CYAN)
        p = q
    if t == 3:  # arcs leap through loose debris too
        for d in ((110, 50), (190, 46)):
            sc.dot(d, 2, STEEL, 255, sc.md)
            sc.bolt(tg[0].pos, d, BLUE, 3)


def flamer(sc, t):
    e = sc.ship("hammer", (150, 66), 0.75)
    sc.ship("kite", (62, 112))
    sc.add_player()
    L, sp = ((80, 0.18), (105, 0.32), (95, 0.22))[t - 1]
    for i in range(240):
        u = sc.rng.random() ** 0.8
        ang = sc.rng.gauss(0, sp * (0.4 + u))
        dx, dy = heading(ang)
        p = (NOSE[0] + dx * u * L, NOSE[1] + dy * u * L)
        col = mix(WHITE, YELLOW, min(1, u * 3)) if u < 0.33 else mix(YELLOW, ORANGE, (u - 0.33) * 3) if u < 0.66 else mix(ORANGE, RED, (u - 0.66) * 3)
        sc.dot(p, 1 + u * 3.5, col, 150 * (1.1 - u))
        if u > 0.75:
            sc.smoke(p, 2 + u * 3, 50)
    box = (150 - 14 - 20 * t, 100 - 16 * t, 150 + 14 + 20 * t, 120)
    for p in e.solid_points(sc.rng, (7, 14, 5)[t - 1], box):  # burning patches eat into the hull
        if e.solid(p):
            e.hole(p, sc.rng.uniform(1, 2.5), sc.rng)
            sc.dot(p, 3, ORANGE, 160)
            sc.dot(p, 1.2, YELLOW)
            sc.smoke((p[0] + 3, p[1] + 6), 3, 60)
    if t == 3:  # napalm blobs lobbed further, stuck to the hull, still burning
        for p in e.solid_points(sc.rng, 5, (110, 30, 190, 90)):
            e.hole(p, 3, sc.rng)
            sc.dot(p, 5, ORANGE, 170)
            sc.dot(p, 2.5, YELLOW)
            for k in range(3):
                sc.smoke((p[0] + 4 + k * 3, p[1] + 6 + k * 6), 3 + k, 70)


def flak(sc, t):
    tg = [sc.ship("kite", (80, 56), 0.45), sc.ship("kite", (150, 40), 0.45), sc.ship("kite", (220, 58), 0.45),
          sc.ship("kite", (115, 100), 0.45), sc.ship("kite", (190, 104), 0.45)]
    sc.add_player()
    bursts = [[(150, 76)], [(150, 76)], [(98, 78), (150, 64), (205, 80)]][t - 1]
    n, L = ((12, 34), (18, 52), (10, 30))[t - 1]
    for b in bursts:
        sc.glow_line(NOSE if t < 3 else (150, 120), b, MIST, 1, 120)
        for i in range(n):
            ang = i / n * math.tau + sc.rng.uniform(-0.1, 0.1)
            sc.shoot(b, ang, 3, 1, ORANGE, rng_len=int(L * sc.rng.uniform(0.7, 1.0)), dash=(3, 3))
        sc.dot(b, 6, ORANGE, 160)
        sc.dot(b, 3, WHITE)
        sc.ring(b, L * 0.9, YELLOW, 70)
    if t == 3:  # the carrier shell that split
        sc.dot((150, 120), 3, YELLOW)
        for b in bursts:
            sc.glow_line((150, 120), b, YELLOW, 1, 90)


def saw(sc, t):
    e = sc.ship("strider", (120, 72))
    sc.ship("hammer", (236, 70))
    sc.add_player()

    def disc(p, r=6):
        sc.dot(p, r + 2, MIST, 25)
        sc.md.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=hexc("8a8f98"), outline=hexc("dfe6e9"))
        for k in range(8):
            ang = k / 8 * math.tau + 0.3
            sc.md.line([(p[0] + math.cos(ang) * r, p[1] + math.sin(ang) * r),
                        (p[0] + math.cos(ang + 0.3) * (r + 2.5), p[1] + math.sin(ang + 0.3) * (r + 2.5))], fill=WHITE)
        sc.dot(p, 1.5, INK, 255, sc.md)
        sc.sparks(p, 3, YELLOW)

    def path(pts, cut=True):
        for (p, q) in zip(pts, pts[1:]):
            n = int(math.dist(p, q))
            for i in range(0, n, 2):
                x = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
                s = sc.hit_ship(x)
                if cut and s:
                    s.hole(x, 3.5, sc.rng)
                elif i % 8 < 4:
                    sc.dot(x, 0.8, MIST, 140)
    if t in (1, 2):
        pts = [NOSE, (100, 40), (60, -4)] if t == 1 else [NOSE, (100, 40), (72, 0)]
        path(pts)
        disc(pts[1])
        if t == 2:
            p2 = [NOSE, (230, 64), (299, 20)]
            path(p2)
            disc((272, 37))
    else:  # orbit around the player first, then fling
        c = sc.player.pos
        for k in range(36):
            ang = k / 36 * math.tau
            if k % 2:
                sc.dot((c[0] + math.cos(ang) * 34, c[1] + math.sin(ang) * 30), 0.8, MIST, 150)
        disc((c[0] - 34, c[1]))
        disc((c[0] + 24, c[1] - 21))
        path([(c[0] + 24, c[1] - 21), (110, 70), (90, 20)])
        disc((106, 60))
        sc.enemy_shots(0)
        for p in ((c[0] - 30, c[1] - 14), (c[0] - 36, c[1] + 10)):  # orbiting disc eats enemy shots
            sc.sparks(p, 5, RED)


def harpoon(sc, t):
    e = sc.ship("strider", (150, 64), 0.7)
    sc.add_player()

    def tear(s, hook, pull):
        piece = s.detach(hook)
        sc.pieces.append((piece, (s.ox + pull[0], s.oy + pull[1])))
        sc.sparks(hook, 12, YELLOW)
        sc.sparks((hook[0] + pull[0], hook[1] + pull[1]), 4, ORANGE)
        return (hook[0] + pull[0], hook[1] + pull[1])

    def cable(p, q):
        sc.md.line([p, q], fill=hexc("2b2b2b"), width=2)
        sc.md.line([p, q], fill=hexc("a0a6ad"), width=1)
        sc.dot(q, 2.5, hexc("dfe6e9"), 255, sc.md)

    if t == 1:
        h = tear(e, e.near_solid((116, 34)), (-34, 44))
        cable(NOSE, h)
    elif t == 2:  # two hooks, the cable yanks the ships into each other
        e2 = sc.ship("kite", (236, 66), 0.6)
        h1 = e.near_solid((e.pos[0] + 30, e.pos[1]))
        h2 = e2.near_solid((e2.pos[0] - 20, e2.pos[1]))
        cable(NOSE, (h1[0], h1[1]))
        cable(h1, h2)
        for k in range(4):
            sc.glow_line((h2[0] + 6 + k * 5, h2[1] - 6 + k * 4), (h2[0] + 16 + k * 5, h2[1] - 6 + k * 4), MIST, 1, 120)
        mid = ((h1[0] + h2[0]) / 2, h1[1] + 2)
        sc.sparks(mid, 10, YELLOW)
        e.hole(h1, 4, sc.rng)
    else:  # chain hook: one shot pins every ship along the line
        sc.ships.clear()
        hs = [sc.ship("kite", (150, 120), 0.45), sc.ship("strider", (150, 64), 0.55), sc.ship("hammer", (150, 18), 0.45)]
        prev = NOSE
        for s, dx in zip(hs, (-10, 12, -6)):
            h = (s.pos[0] + dx, s.pos[1] + 6)
            cable(prev, h)
            s.hole(h, 2, sc.rng)
            sc.sparks(h, 6, YELLOW)
            prev = h
        sc.ring(NOSE, 6, YELLOW, 160)


def gravity(sc, t):
    c = (150, 76)
    if t == 1:
        sc.ship("kite", (70, 70), rot=-15)
        sc.ship("hammer", (240, 60), rot=12)
    elif t == 2:  # two ships dragged into each other and grinding
        a1, a2 = sc.ship("kite", (128, 76), rot=-20), sc.ship("strider", (176, 76), rot=18)
        for p in ((150, 66), (150, 80), (148, 92)):
            a1.hole(p, 5, sc.rng)
            a2.hole(p, 5, sc.rng)
            sc.sparks(p, 8, YELLOW)
    else:
        sc.ship("hammer", (60, 40), rot=-10)
        sc.ship("kite", (250, 50), rot=14)
    sc.add_player()
    R = (26, 40, 34)[t - 1]
    for k in range(4):  # swirl
        r = R * (1 - k * 0.2)
        a0 = k * 40 + 20
        sc.fd.arc((c[0] - r, c[1] - r, c[0] + r, c[1] + r), a0, a0 + 200, fill=a(PURPLE, 160 - k * 20), width=1)
    sc.dot(c, R * 0.35, PURPLE, 120)
    sc.dot(c, R * 0.18, INK, 255, sc.md)
    sc.ring(c, R * 0.2, WHITE, 200)
    for _ in range(14):  # debris spiralling in
        ang = sc.rng.uniform(0, math.tau)
        r = sc.rng.uniform(R * 0.6, R * 1.5)
        p = (c[0] + math.cos(ang) * r, c[1] + math.sin(ang) * r)
        sc.dot(p, 1.2, STEEL, 255, sc.md)
        sc.glow_line(p, (c[0] + math.cos(ang + 0.4) * r * 0.85, c[1] + math.sin(ang + 0.4) * r * 0.85), PURPLE, 1, 90)
    if t == 3:  # enemy bullets sucked in, spat back out at enemies
        for k in range(6):
            ang = k / 6 * math.tau
            p = (c[0] + math.cos(ang) * R * 0.9, c[1] + math.sin(ang) * R * 0.9)
            sc.dot(p, 1.3, hexc("ff4d6d"))
        for q in ((60, 40), (250, 50), (150, 10)):
            sc.glow_line(c, q, PURPLE, 1, 200)
            sc.dot(q, 2, PURPLE)


# name, icon, colour, slot, role, counter + throttle, adjusters, tiers: (title, 2 caption lines)
WEAPONS = [
    ("GUN", "gun", YELLOW, "PRIMARY", gun, "PRECISE LINES, SLICES JOINTS AND GUNS",
     "PLATES STOP IT  /  THROTTLE: NONE", "HEAVY  AP  RICOCHET  INCENDIARY  ION  VELOCITY",
     [("T1 SINGLE", "ONE STREAM FROM THE NOSE GUN.", "16 /S, ENERGY 12, CRATER 1."),
      ("T2 DOUBLE", "TWO PARALLEL STREAMS FROM THE WING GUNS.", "LOSE A WING, LOSE A STREAM."),
      ("T3 ARC", "FIVE STREAMS FANNED OVER 0.56 RAD.", "ENERGY 10: WIDER, SHALLOWER CUTS.")]),
    ("ROCKET", "rocket", MIST, "SECONDARY", rocket, "DELETES CHUNKS: TANKS, CORES, JOINTS",
     "SHIELDS POP IT  /  THROTTLE: AMMO", "MAGAZINE  SEEKER  HEAVY  CLUSTER",
     [("T1 DUMBFIRE", "ONE ROCKET, BLAST 42.", "ACCELERATES, SMOKE TRAIL."),
      ("T2 SALVO", "TWO ROCKETS PER PULL, ONE AMMO.", "LEFT AND RIGHT WING GUNS."),
      ("T3 SWARM", "4 MINI ROCKETS, WEAK HOMING, BLAST 22.", "SPREADS OVER THE WHOLE FORMATION.")]),
    ("LASER", "laser", CYAN, "SECONDARY", laser, "SUSTAINED CUTTER, BURNS THROUGH PLATES",
     "MUST BE HELD ON TARGET  /  THROTTLE: HEAT", "OVERCHARGE  COOLANT  ION  FOCUS",
     [("T1 BEAM", "1 PX BEAM, 400 PX/S.", "OVERHEATS AFTER 2.5 S."),
      ("T2 LANCE", "3 PX BEAM, CRATER 2.", "CUTS A SLOT, HEATS 1.5X FASTER."),
      ("T3 PRISM", "SPLITS ON ITS FIRST HIT INTO 3", "SHORT CUTTERS: GUTS ONE SHIP.")]),
    ("RAILGUN", "rail", BLUE, "SECONDARY", railgun, "PIERCES A LINE OF SHIPS, CORE SNIPER",
     "PLATES COST 5 ENERGY  /  THROTTLE: CHARGE 0.8 S", "OVERCHARGE  AP  ION  QUICK CHARGE",
     [("T1 SLUG", "HOLD TO CHARGE, RELEASE: ONE SLUG,", "ENERGY 200, GOES THROUGH EVERYTHING."),
      ("T2 SHOCK TRAIL", "THE SLUG'S WAKE POCKS THE HULL", "4 PX EITHER SIDE OF ITS PATH."),
      ("T3 TRIDENT", "FULL CHARGE SPLITS INTO 3 SLUGS.", "HALF CHARGE STILL FIRES ONE.")]),
    ("ARC", "arc", CYAN, "SECONDARY", arc, "SHIELD BREAKER, CHAINS THROUGH CROWDS",
     "WEAK ON HULL  /  THROTTLE: HEAT, RANGE 120", "OVERCHARGE  COOLANT  JUMP+  EMP",
     [("T1 ZAP", "BOLT TO THE NEAREST SHIP: 120 SHIELD/S,", "SCORCHES THE HULL, SILENCES GUNS 1 S."),
      ("T2 CHAIN", "JUMPS TO 2 MORE SHIPS IN 60 PX.", "EACH JUMP DOES 70 % OF THE LAST."),
      ("T3 STORM", "5 JUMPS, ALSO THROUGH DEBRIS,", "SO WRECKS CARRY IT FURTHER.")]),
    ("FLAMER", "flame", ORANGE, "PRIMARY", flamer, "SETS HULL ON FIRE, FIRE SPREADS AND COOKS TANKS",
     "PLATES DON'T BURN, RANGE 90  /  THROTTLE: FUEL", "INCENDIARY+  RANGE  NAPALM  COOLANT",
     [("T1 TORCH", "NARROW CONE, RANGE 80.", "HIT PIXELS BURN FOR 2 S."),
      ("T2 BLOWTORCH", "WIDER AND LONGER CONE.", "FIRE SPREADS TO NEIGHBOUR PIXELS."),
      ("T3 NAPALM", "LOBS STICKY BLOBS: BURN 5 S,", "DRIP SMOKE, FIND THE TANKS.")]),
    ("FLAK", "flak", ORANGE, "SECONDARY", flak, "ANTI-SWARM: SHELL BURSTS INTO SHRAPNEL",
     "WEAK VS ONE ARMORED SHIP  /  THROTTLE: AMMO", "MAGAZINE  HEAVY  PROXIMITY  INCENDIARY",
     [("T1 BURST", "SHELL BURSTS AT THE CURSOR RANGE", "INTO 12 FRAGMENTS (ENERGY 3)."),
      ("T2 BIG BURST", "18 FRAGMENTS, RING 50 PX.", "USES THE TANK SHRAPNEL CODE."),
      ("T3 CLUSTER", "SHELL SPLITS INTO 3 BURSTS", "THAT BLANKET A WHOLE WAVE.")]),
    ("SAW", "saw", MIST, "SECONDARY", saw, "GRINDS GROOVES, CUTS PARTS OFF",
     "SLOW, PLATES BOUNCE IT  /  THROTTLE: DISCS OUT", "HEAVY  RICOCHET+  SEEKER  RETURN",
     [("T1 DISC", "SLOW DISC GRINDS A 7 PX GROOVE,", "BOUNCES OFF SCREEN EDGES, 1 OUT."),
      ("T2 TWIN", "TWO DISCS OUT AT ONCE.", "EACH LIVES 4 S OR 3 BOUNCES."),
      ("T3 ORBIT", "DISCS CIRCLE THE SHIP FIRST (EAT", "BULLETS), RMB FLINGS THEM.")]),
    ("HARPOON", "hook", MIST, "SECONDARY", harpoon, "TEARS PARTS OFF, YANKS SHIPS TOGETHER",
     "ONE TARGET, SLOW  /  THROTTLE: RELOAD 1.5 S", "HEAVY  BARBED  MAGNET  REEL",
     [("T1 HOOK", "HOOK STICKS IN A PART, REELS IN", "UNTIL ITS JOINT BREAKS: PART TORN OFF."),
      ("T2 TETHER", "SECOND SHOT HOOKS ANOTHER SHIP,", "THE CABLE YANKS THEM INTO A RAM."),
      ("T3 CHAIN", "ONE HOOK PINS EVERY SHIP ON", "ITS LINE AND DRAGS THEM TOGETHER.")]),
    ("GRAVITY", "grav", PURPLE, "SECONDARY", gravity, "PULLS SHIPS AND DEBRIS INTO EACH OTHER",
     "SLOW SETUP  /  THROTTLE: RARE AMMO", "MAGAZINE  WIDE  LONG  IMPLODE",
     [("T1 WELL", "ORB STOPS, PULLS FOR 2 S, THEN", "A SMALL BLAST. SHIPS RAM EACH OTHER."),
      ("T2 MAW", "RADIUS 40, 3 S: GRINDS THE SHIPS", "IT CATCHES INTO ONE WRECK."),
      ("T3 MIRROR", "ALSO SWALLOWS ENEMY BULLETS AND", "SPITS THEM BACK AT THE ENEMY.")]),
]


def caption(d, x, y, title, l1, l2, col):
    big(d, x + 2, y + 4, title, col)
    text(d, x + 2, y + 18, l1, MIST)
    text(d, x + 2, y + 28, l2, MIST)


def weapon_sheet(i, w):
    name, ic, col, slot, fn, role, counter, adj, tiers = w
    M, HEAD = 6, 52
    sheet = Image.new("RGBA", (M + 3 * (PW + M), HEAD + PH + CAP + M), INK)
    d = ImageDraw.Draw(sheet)
    icon(d, M, M + 2, ic, col, 3)
    x = big(d, M + 30, M, name, col, 2) + M + 40
    text(d, x, M + 2, slot, YELLOW)
    text(d, x, M + 12, role, WHITE)
    text(d, M + 30, M + 24, "COUNTER: " + counter, MIST)
    text(d, M + 30, M + 34, "ADJUSTERS: " + adj, GREEN)
    for t in (1, 2, 3):
        sc = Scene(i * 10 + t)
        fn(sc, t)
        px = M + (t - 1) * (PW + M)
        sheet.alpha_composite(sc.render(), (px, HEAD))
        d.rectangle((px - 1, HEAD - 1, px + PW, HEAD + PH), outline=SLATE)
        caption(d, px, HEAD + PH, *tiers[t - 1], col)
    return sheet


# --- 13x13 icons ---------------------------------------------------------------------------------
# One letter per pixel (Sweetie 16 plus a few in-between shades), '.' = clear. The same strings can
# move to pixui.gd as they are once a weapon is built.
PAL = {"k": INK, "n": hexc("29366f"), "s": SLATE, "t": STEEL, "m": MIST, "w": WHITE, "y": YELLOW,
       "o": ORANGE, "r": RED, "g": GREEN, "G": hexc("38b764"), "c": CYAN, "b": BLUE, "B": hexc("3b5dc9"),
       "p": hexc("5d275d"), "P": hexc("b55cff"), "v": hexc("e0b0ff"), "e": hexc("4a5a3a"), "h": hexc("6b7d52"),
       "d": hexc("33402a"), "u": hexc("b8742a"), "X": None, "x": None}  # X / x: slot colour light / dark
ICON13 = {
    "gun": ["......k......", ".....kok.....", "....kwork....", "....kwork....", "....kwork....",
            "...kkkkkkk...", "...kwyyyok...", "...kwyyyok...", "...kwyyyok...", "...kwyyuok...",
            "...kkkkkkk...", "...kuoooukk..", "...kkkkkkk..."],
    "flamer": ["......k......", ".....krk.....", ".....kok.....", "....korok....", "...kroyork...",
               "..kroyyyork..", "..kroywyork..", ".kroyywyyork.", ".kroywwwyork.", ".kroywwwyork.",
               "..kroywyork..", "...krooork...", "....kkkkk...."],
    "rocket": ["......k......", ".....krk.....", ".....krk.....", "....krrrk....", "....kwmtk....",
               "....kwbtk....", "....kwmtk....", "...kkwmtkk...", "..krkwmtkrk..", ".krrkwmtkrrk.",
               ".kkkkkkkkkkk.", ".....yoy.....", "......o......"],
    "laser": ["..c...w...c..", "...c.cwc.c...", ".....cwc.....", ".....cwc.....", ".....cwc.....",
              ".....cwc.....", "....kcwck....", "...kkmwmkk...", "..ktmcwcmtk..", "..ktbcccbtk..",
              "..ktmbbbmtk..", "..ktttttttk..", "...kkkkkkk..."],
    "railgun": ["......w......", ".....bwb.....", "..kk.bwb.kk..", "..km..b..mk..", "..km.c.c.mk..",
                "..kmc.b.cmk..", "..km.c.c.mk..", "..kmc.b.cmk..", "..km.c.c.mk..", "..kmt.b.tmk..",
                "..kmtkkktmk..", "..ktttttttk..", "...kkkkkkk..."],
    "arc": ["......kkkk...", ".c...kwcck...", "....kwcck....", "...kwcck.....", "..kwcckkkk...",
            "..kwwwwcck...", "...kkkwcck...", ".....kwck....", "....kwck.....", "...kwck......",
            "..kwck...c...", "..kck........", "..kk........."],
    "flak": ["o.....y.....o", ".o....y....o.", "..y...o...y..", "....kkkkk....", "...krooork...",
             "..kroyyyork..", "yo.koywyok.oy", "..kroyyyork..", "...krooork...", "....kkkkk....",
             "..y...o...y..", ".o....y....o.", "o.....y.....o"],
    "harpoon": ["......k......", ".....kwk.....", "....kwmtk....", "...kwmmmtk...", "..kmtkmkttk..",
                ".kmk.kmk.ktk.", ".kk..kmk..kk.", ".....kmk.....", ".....kok.....", ".....kuk.....",
                ".....kmk.....", "......o......", "....oo......."],
    "tier": ["......k......", ".....kXk.....", "....kXwXk....", "...kXXwXXk...", "..kXXkkkXXk..",
             ".kXxk...kxXk.", ".kkk.kXk.kkk.", "....kXwXk....", "...kXXwXXk...", "..kXXkkkXXk..",
             ".kXxk...kxXk.", ".kkk.....kkk.", "............."],
    "ammo": ["..k...k...k..", ".kok.kok.kok.", ".kyk.kyk.kyk.", ".kyk.kyk.kyk.", "kkkkkkkkkkkkk",
             "kheeeeeeeeehk", "kehyeeeeeyhek", "keeekkkkkeeek", "keeekyyykeeek", "keeekkkkkeeek",
             "keeeeeeeeeeek", "kdddddddddddk", "kkkkkkkkkkkkk"],
}


def _procedural(fn):
    """Fill a 13x13 grid from fn(dx, dy, d, ang) -> letter, then outline it in ink."""
    g = [[fn(x - 6, y - 6, math.hypot(x - 6, y - 6), math.atan2(y - 6, x - 6)) for x in range(13)] for y in range(13)]
    out = [row[:] for row in g]
    for y in range(13):
        for x in range(13):
            if g[y][x] == "." and any(0 <= x + i < 13 and 0 <= y + j < 13 and g[y + j][x + i] not in ".k"
                                       for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = "k"
    return ["".join(r) for r in out]


def _saw(dx, dy, d, ang):
    f = (ang * 8 / math.tau) % 1.0  # 8 raked teeth: each tapers off as it leaves the rim
    if d < 1.3:
        return "k"
    if d < 2.0:
        return "y"
    if d < 3.0:
        return "t"
    if d < 4.7:
        return "w" if dx + dy < -3 else "m" if dx + dy < 2 else "t"
    if d < 6.6 and f < 1 - (d - 4.7) / 1.9:
        return "w" if dy < -2 else "m"
    return "."


def _grav(dx, dy, d, ang):
    if d < 1.8:
        return "k"
    if d > 6.2:
        return "."
    swirl = math.sin(ang * 2 - d * 1.1)  # two spiral arms
    if d < 2.6:
        return "w"
    return ("v" if d < 4 else "P") if swirl > 0.35 else "p" if swirl > -0.5 else "."


ICON13["saw"] = _procedural(_saw)
ICON13["gravity"] = _procedural(_grav)
for _k, _v in ICON13.items():
    assert len(_v) == 13 and all(len(r) == 13 for r in _v), _k
SLOT = {"primary": (YELLOW, hexc("b8742a")), "secondary": (CYAN, hexc("257179"))}
WCOL = {"gun": YELLOW, "flamer": ORANGE, "rocket": MIST, "laser": CYAN, "railgun": BLUE, "arc": CYAN,
        "flak": ORANGE, "saw": MIST, "harpoon": MIST, "gravity": PURPLE}


def icon13(d, x, y, name, s=1, slot="primary", shadow=True):
    hi, lo = SLOT[slot]
    for yy, row in enumerate(ICON13[name]):
        for xx, ch in enumerate(row):
            if ch == ".":
                continue
            c = hi if ch == "X" else lo if ch == "x" else PAL[ch]
            if shadow:
                d.rectangle((x + (xx + 1) * s, y + (yy + 1) * s, x + (xx + 2) * s - 1, y + (yy + 2) * s - 1), fill=hexc("0d0f1a"))  # solid: draw calls replace pixels, they don't blend
    for yy, row in enumerate(ICON13[name]):
        for xx, ch in enumerate(row):
            if ch != ".":
                c = hi if ch == "X" else lo if ch == "x" else PAL[ch]
                d.rectangle((x + xx * s, y + yy * s, x + xx * s + s - 1, y + yy * s + s - 1), fill=c)


def icons_sheet():
    names = ["gun", "flamer", "rocket", "laser", "railgun", "arc", "flak", "saw", "harpoon", "gravity"]
    cells = [(n, "primary") for n in names] + [("tier", "primary"), ("tier", "secondary"), ("ammo", "primary")]
    CW, CH, M = 120, 136, 6
    cols = 7
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGBA", (M + cols * (CW + M), 34 + rows * (CH + M)), INK)
    d = ImageDraw.Draw(sheet)
    big(d, M, M, "ICONS 13X13", YELLOW, 2)
    text(d, 210, M + 6, "8X  /  1X ON THE HUD GLASS  /  1X ON GROUND", MIST)
    gnd = ground(3)
    for i, (n, slot) in enumerate(cells):
        x, y = M + (i % cols) * (CW + M), 34 + (i // cols) * (CH + M)
        d.rectangle((x, y, x + CW - 1, y + CH - 1), fill=hexc("20242f"), outline=SLATE)
        icon13(d, x + 8, y + 6, n, 8, slot, shadow=False)
        d.rectangle((x + 8, y + 114, x + 26, y + 130), fill=hexc("10121e"))  # HUD glass
        icon13(d, x + 11, y + 116, n, 1, slot)
        sheet.alpha_composite(gnd.crop((x % 200, y % 150, x % 200 + 19, y % 150 + 17)), (x + 32, y + 114))
        icon13(d, x + 35, y + 116, n, 1, slot)
        lab = {"tier": "TIER " + slot[0].upper(), "ammo": "AMMO"}.get(n, n.upper())
        text(d, x + 56, y + 120, lab, WHITE)
    return sheet


# --- crates --------------------------------------------------------------------------------------
# kinds: ("weapon", <weapon>), ("tier", "primary" | "secondary"), ("ammo", None)
def _band(kind, arg):
    if kind == "weapon":
        return WCOL[arg]
    if kind == "tier":
        return SLOT[arg][0]
    return hexc("6b7d52")


def _ico(d, x, y, kind, arg, s):
    icon13(d, x, y, arg if kind == "weapon" else kind, s, arg if kind == "tier" else "primary")


def crate_case(d, p, kind, arg, s=1, k=0.0):
    """A: armored case, 21x23: riveted steel, colour bands top and bottom, icon in a dark window."""
    x, y = p[0] - 10 * s, p[1] - 11 * s
    col = _band(kind, arg)
    R = lambda x0, y0, x1, y1, c: d.rectangle((x + x0 * s, y + y0 * s, x + x1 * s + s - 1, y + y1 * s + s - 1), fill=c)
    body, edge = (hexc("4a5a3a"), hexc("2e3824")) if kind == "ammo" else (hexc("4d5866"), hexc("2a2f3a"))
    R(0, 1, 20, 21, INK)
    R(1, 0, 19, 22, INK)
    R(1, 1, 19, 21, body)
    R(1, 20, 19, 21, edge)
    R(1, 1, 19, 3, col)
    R(1, 18, 19, 19, col)
    R(1, 4, 19, 4, edge)
    R(3, 5, 17, 17, hexc("10121e"))
    for rx, ry in ((2, 2), (18, 2), (2, 19), (18, 19)):
        R(rx, ry, rx, ry, INK)
    if kind == "ammo":  # stencil stripes instead of a colour band
        for i in range(1, 19, 4):
            R(i, 1, i + 1, 3, YELLOW)
    _ico(d, x + 4 * s, y + 5 * s, kind, arg, s)
    if k > 0.5:  # blink frame
        d.rectangle((x - s, y - s, x + 21 * s, y + 23 * s), outline=col, width=s)


def crate_pod(d, p, kind, arg, s=1, k=0.0):
    """B: drop pod, round 23 px capsule, glowing colour ring, icon behind a porthole, two fins."""
    cx, cy = p
    col = _band(kind, arg)
    E = lambda r, c, w=0: d.ellipse((cx - r * s, cy - r * s, cx + r * s, cy + r * s), fill=c if not w else None,
                                    outline=c if w else None, width=w * s)
    for fx in (-1, 1):  # fins
        d.polygon([(cx + fx * 9 * s, cy + 2 * s), (cx + fx * 13 * s, cy + 9 * s), (cx + fx * 7 * s, cy + 8 * s)], fill=SLATE, outline=INK)
    E(11.5, INK)
    E(10.5, hexc("4a5a3a") if kind == "ammo" else STEEL)
    E(10.5, col, 2 if k < 0.5 else 1)
    E(8, hexc("10121e"))
    d.arc((cx - 8 * s, cy - 8 * s, cx + 8 * s, cy + 8 * s), 200, 260, fill=MIST, width=s)
    _ico(d, cx - 6 * s, cy - 6 * s, kind, arg, s)


def crate_canister(d, p, kind, arg, s=1, k=0.0):
    """C: hex canister with hazard chevrons on the shoulders; the icon is the label."""
    cx, cy = p
    col = _band(kind, arg)
    hexa = lambda r: [(cx + math.cos(i / 6 * math.tau + math.pi / 6) * r * s, cy + math.sin(i / 6 * math.tau + math.pi / 6) * r * s) for i in range(6)]
    d.polygon(hexa(13), fill=INK)
    d.polygon(hexa(12), fill=hexc("4a5a3a") if kind == "ammo" else SLATE)
    for i in range(6):  # hazard shoulders in the band colour
        if i % 2 == 0:
            p0, p1 = hexa(12)[i], hexa(12)[(i + 1) % 6]
            d.line([p0, p1], fill=col, width=2 * s)
    d.polygon(hexa(9), fill=hexc("10121e"), outline=col if k < 0.5 else STEEL)
    _ico(d, cx - 6 * s, cy - 6 * s, kind, arg, s)


STYLES = [("A  ARMORED CASE", crate_case, "STEEL CASE, COLOUR BANDS. READS AS", "LOOT, CLOSEST TO TODAY'S CRATE."),
          ("B  DROP POD", crate_pod, "ROUND POD, GLOWING RING, FINS. READS", "AS FALLING, NOT LYING ON THE GROUND."),
          ("C  HEX CANISTER", crate_canister, "HEX CANISTER, HAZARD SHOULDERS.", "MOST SCI-FI, ICON IS THE LABEL.")]
KINDS = [("weapon", w) for w in ("gun", "flamer", "rocket", "laser", "railgun", "arc", "flak", "saw", "harpoon", "gravity")] + \
        [("tier", "primary"), ("tier", "secondary"), ("ammo", None)]


def crates_designs():
    """One sheet per style: every crate at 4x, then the set at in-game size on the ground."""
    sheets = []
    for title, fn, l1, l2 in STYLES:
        W_, H_ = 940, 420
        sheet = Image.new("RGBA", (W_, H_), INK)
        d = ImageDraw.Draw(sheet)
        big(d, 8, 6, "CRATES " + title, YELLOW, 2)
        text(d, 8, 30, l1 + " " + l2, MIST)
        for i, (kind, arg) in enumerate(KINDS):
            cx, cy = 60 + (i % 7) * 130, 110 + (i // 7) * 130
            fn(d, (cx, cy), kind, arg, 4)
            lab = arg.upper() if kind == "weapon" else ("TIER UP " + arg[0].upper()) if kind == "tier" else "AMMO"
            text(d, cx - len(lab) * 3, cy + 54, lab, WHITE)
        # in-game size, on real ground, blink frames alternating
        strip = Image.new("RGBA", (W_ - 16, 70), INK)
        for gx in range(0, W_, PW):
            strip.alpha_composite(ground(5 + gx // PW).crop((0, 80, PW, 150)), (gx, 0))
        ov = Image.new("RGBA", strip.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for i, (kind, arg) in enumerate(KINDS):
            p = (22 + i * 70, 38)
            od.ellipse((p[0] - 15, p[1] - 15, p[0] + 15, p[1] + 15), fill=a(YELLOW, 40))  # pickup glow
        strip.alpha_composite(ov)
        sd = ImageDraw.Draw(strip)
        for i, (kind, arg) in enumerate(KINDS):
            fn(sd, (22 + i * 70, 38), kind, arg, 1, k=i % 2)
        text(sd, 4, 2, "IN GAME 1X", WHITE)
        sheet.alpha_composite(strip, (8, 340))
        sheets.append(sheet)
    return sheets


def crate_scene(t):
    sc = Scene(300 + t)
    md = ImageDraw.Draw(sc.mid)
    if t == 1:  # a kill: ammo (common) and a weapon case (rare) pop out
        e = sc.ship("hammer", (120, 54), 0.75)
        for p in ((110, 50), (130, 60)):
            e.hole(p, 12, sc.rng)
        sc.fireball((120, 56), 14)
        sc.ship("kite", (240, 50))
        sc.add_player()
        for cp, kind, arg in (((96, 104), "ammo", None), ((156, 112), "weapon", "railgun")):
            sc.fd.polygon([(cp[0] - 3, 0), (cp[0] + 3, 0), (cp[0] + 9, cp[1]), (cp[0] - 9, cp[1])], fill=a(_band(kind, arg), 22))
            sc.ring(cp, 16, _band(kind, arg), 90)
            crate_case(md, cp, kind, arg)
        sc.enemy_shots(3)
        return sc, ("DROP", "50 % OF KILLS: AMMO BOX. RARE: WEAPON CASE", "OR TIER CASE. LIGHT BEAM, DRIFTS 45 PX/S.")
    if t == 2:  # swap: flak picked up, the railgun it replaced drops behind, blinking with a timer ring
        sc.add_player(shield=True)
        old = (150, 226 - 14)
        crate_case(md, (196, 214), "weapon", "railgun", k=1)
        sc.fd.arc((196 - 15, 214 - 15, 196 + 15, 214 + 15), -90, 150, fill=a(BLUE, 200), width=2)
        text(md, 176, 192, "4 S", BLUE)
        md.rectangle((92, 120, 208, 152), fill=a(INK, 220), outline=ORANGE)
        icon13(md, 98, 124, "flak", 1)
        big(md, 116, 126, "FLAK T1", ORANGE)
        text(md, 98, 141, "RAILGUN DROPPED", BLUE)
        sc.ship("hammer", (70, 50))
        return sc, ("SWAP", "A NEW WEAPON REPLACES THE ONE IN ITS SLOT.", "THE OLD ONE FALLS BEHIND YOU FOR 4 S.")
    # t == 3: tier cases: one per slot colour, and the toast
    sc.add_player()
    crate_case(md, (90, 70), "tier", "primary")
    crate_case(md, (210, 60), "tier", "secondary")
    for p, s in (((90, 70), "primary"), ((210, 60), "secondary")):
        sc.ring(p, 16, SLOT[s][0], 100)
    md.rectangle((96, 120, 222, 152), fill=a(INK, 220), outline=YELLOW)
    icon13(md, 106, 124, "gun", 1)
    big(md, 124, 126, "GUN T2", YELLOW)
    text(md, 106, 140, "LASER T1 > T2: RMB", CYAN)
    return sc, ("TIER CASES", "YELLOW UPGRADES THE PRIMARY, CYAN THE", "SECONDARY. AT T3 IT GIVES NOTHING.")


def crates_flow():
    M = 6
    sheet = Image.new("RGBA", (M + 3 * (PW + M), 30 + PH + CAP + M), INK)
    d = ImageDraw.Draw(sheet)
    big(d, M, M, "CRATES IN GAME (STYLE A)", YELLOW, 2)
    for i in range(3):
        sc, cap = crate_scene(i + 1)
        px = M + i * (PW + M)
        sheet.alpha_composite(sc.render(), (px, 30))
        d.rectangle((px - 1, 29, px + PW, 30 + PH), outline=SLATE)
        caption(d, px, 30 + PH, *cap, YELLOW)
    return sheet


def save2x(im, name):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(OUT, name))


def main():
    """args: any of weapons / crates / icons (default: all)."""
    import sys
    what = sys.argv[1:] or ["weapons", "crates", "icons"]
    os.makedirs(OUT, exist_ok=True)
    if "weapons" in what:
        for i, w in enumerate(WEAPONS):
            save2x(weapon_sheet(i, w), "weapon_%s.png" % w[0].lower())
    if "crates" in what:
        for n, im in enumerate(crates_designs(), 1):
            save2x(im, "crates_style_%s.png" % "abc"[n - 1])
        save2x(crates_flow(), "crates_in_game.png")
    if "icons" in what:
        save2x(icons_sheet(), "icons_13.png")
    print("wrote", OUT, what)


if __name__ == "__main__":
    main()
