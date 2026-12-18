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


def spread(sc, t):
    sc.ship("kite", (110, 92))
    sc.ship("kite", (196, 84))
    sc.add_player()
    n, sp = ((5, 0.45), (7, 0.6), (7, 0.6))[t - 1]
    sc.muzzle(NOSE, ORANGE, 5)
    for k in range(n):
        sc.shoot(NOSE, (k / (n - 1) - 0.5) * sp, 6, 1, ORANGE, rng_len=150, dash=(4, 6))
    if t == 3:  # second volley, offset half a gap and further out
        for k in range(n - 1):
            ang = ((k + 0.5) / (n - 1) - 0.5) * sp
            dx, dy = heading(ang)
            sc.shoot((NOSE[0] + dx * 40, NOSE[1] + dy * 40), ang, 6, 1, YELLOW, rng_len=120, dash=(4, 6))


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
    ("SPREAD", "spread", ORANGE, "PRIMARY", spread, "CLOSE SHOTGUN, STRIPS SURFACE PIXELS",
     "PLATES, DISTANCE  /  THROTTLE: RANGE 150", "HEAVY  RICOCHET  INCENDIARY  ION",
     [("T1 FIVE", "5 PELLETS OVER 0.45 RAD.", "SHORT RANGE, ENERGY 6 EACH."),
      ("T2 SEVEN", "7 PELLETS OVER 0.6 RAD (TODAY'S SPREAD).", "A WALL AT POINT BLANK."),
      ("T3 DOUBLE TAP", "A SECOND VOLLEY FILLS THE GAPS", "OF THE FIRST, A BEAT LATER.")]),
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


# --- crates and drops ----------------------------------------------------------------------------
WCOL = {"gun": YELLOW, "spread": ORANGE, "rocket": MIST, "laser": CYAN, "rail": BLUE, "arc": CYAN,
        "flame": ORANGE, "flak": ORANGE, "saw": MIST, "hook": MIST, "grav": PURPLE}


def crate(d, p, kind, ic, k=0.0, s=1):
    """In-game size crates (16 px). kind: weapon / ammo / mod. k: blink phase 0..1."""
    x, y = p
    col = WCOL.get(ic, GREEN)
    if kind == "weapon":  # tall armored case, weapon colour band, icon, tier pips
        d.rectangle((x - 8 * s, y - 9 * s, x + 7 * s, y + 8 * s), fill=hexc("2a2f3a"))
        d.rectangle((x - 7 * s, y - 8 * s, x + 6 * s, y + 7 * s), fill=hexc("4d5866"))
        d.rectangle((x - 7 * s, y - 8 * s, x + 6 * s, y - 6 * s), fill=col)
        d.rectangle((x - 7 * s, y + 5 * s, x + 6 * s, y + 7 * s), fill=col)
        icon(d, x - 4 * s, y - 4 * s, ic, WHITE if k < 0.5 else col, s)
        d.rectangle((x - 9 * s, y - 10 * s, x + 8 * s, y + 9 * s), outline=a(col, 255 if k < 0.5 else 120))
    elif kind == "ammo":  # squat olive box (today's rocket crate), stencil stripes
        d.rectangle((x - 8 * s, y - 6 * s, x + 7 * s, y + 6 * s), fill=hexc("4a5a3a"))
        for i in range(-8, 8, 4):
            d.rectangle((x + i * s, y - 6 * s, x + (i + 1) * s, y - 5 * s), fill=YELLOW)
        icon(d, x - 4 * s, y - 3 * s, ic, col, s)
        d.rectangle((x - 9 * s, y - 7 * s, x + 8 * s, y + 7 * s), outline=YELLOW if k < 0.5 else hexc("a08a3a"))
    else:  # mod chip: small hex, green circuit glow
        pts = [(x + math.cos(i / 6 * math.tau) * 7 * s, y + math.sin(i / 6 * math.tau) * 7 * s) for i in range(6)]
        d.polygon(pts, fill=hexc("1f3a2a"), outline=GREEN)
        icon(d, x - 3 * s, y - 3 * s, "mod", a(GREEN, 255 if k < 0.5 else 150), max(1, s - (s > 2)))


def crates_designs():
    """Sheet 1: the three crate kinds at 4x, every colour, plus their in-game size."""
    S = 4
    W_, H_ = 3 * (PW + 6) + 6, 300
    sheet = Image.new("RGBA", (W_, H_), INK)
    d = ImageDraw.Draw(sheet)
    big(d, 8, 6, "CRATES: THREE KINDS", YELLOW, 2)
    cols = [("WEAPON CASE", "weapon", ["rail", "arc", "flame", "flak", "saw", "hook"],
             ["NEW WEAPON AT T1, OR +1 TIER IF HELD.", "COLOUR BAND IS THE WEAPON. RARE: ELITES,", "TANK KILLS, BOSSES."]),
            ("AMMO BOX", "ammo", ["rocket", "flak", "grav", "hook", "flame", "saw"],
             ["REFILLS THE SECONDARY IT SHOWS.", "ALWAYS ONE OF THE WEAPONS YOU CARRY.", "COMMON: 50 % OF KILLS (AS TODAY)."]),
            ("MOD CHIP", "mod", ["gun"] * 6,
             ["ONE ADJUSTER FOR THE WEAPON IN HAND,", "SLOTS: ONE PER TIER. A FULL WEAPON ASKS", "WHICH MOD TO SWAP OUT."])]
    for c, (title, kind, ics, lines) in enumerate(cols):
        x0 = 6 + c * (PW + 6)
        d.rectangle((x0, 40, x0 + PW - 1, 250), fill=hexc("20242f"), outline=SLATE)
        big(d, x0 + 6, 46, title, YELLOW)
        for i, ic in enumerate(ics):
            cx, cy = x0 + 50 + (i % 3) * 100, 100 + (i // 3) * 80
            crate(d, (cx, cy), kind, ic, 0.0, S)
        for i, ic in enumerate(ics[:6]):  # real size, with blink phase
            crate(d, (x0 + 20 + i * 26, 232), kind, ic, i % 2 * 0.6, 1)
        for j, l in enumerate(lines):
            text(d, x0 + 4, 258 + j * 11, l, MIST)
    return sheet


def drop_scene(t):
    sc = Scene(200 + t)
    d = sc.fd
    if t == 1:  # a kill pops a crate: flash, spin-out arc, light beam so it reads over busy ground
        e = sc.ship("warden", (110, 60))
        for p in ((96, 60), (120, 52), (112, 74)):
            e.hole(p, 12, sc.rng)
        sc.fireball((110, 62), 18)
        for k in range(10):
            sc.dot((110 + k * 5, 68 + k * k * 0.5), 1, YELLOW, 150)
        cp = (165, 115)
        sc.fd.polygon([(cp[0] - 4, 0), (cp[0] + 4, 0), (cp[0] + 10, cp[1]), (cp[0] - 10, cp[1])], fill=a(YELLOW, 25))
        sc.ring(cp, 14, YELLOW, 90)
        crate(sc.md, cp, "weapon", "rail")
        sc.ship("kite", (240, 50))
        sc.add_player()
        sc.enemy_shots(4)
        return sc, ("DROP", "A KILL POPS THE CRATE OUT WITH A FLASH", "AND A LIGHT BEAM. IT DRIFTS DOWN 45 PX/S.")
    if t == 2:  # magnet ring and pickup toast
        sc.add_player(shield=True)
        cp = (178, 172)
        for r in (26, 22):
            sc.ring(sc.player.pos, r, YELLOW, 60)
        crate(sc.md, cp, "weapon", "rail")
        for k in range(4):
            sc.glow_line((cp[0] - 4 - k * 3, cp[1] + k), (cp[0] - 8 - k * 3, cp[1] + k + 1), YELLOW, 1, 150)
        f = ImageDraw.Draw(sc.mid)
        f.rectangle((96, 112, 204, 134), fill=a(INK, 220), outline=BLUE)
        icon(f, 102, 118, "rail", BLUE, 1)
        big(f, 114, 117, "RAILGUN T2", BLUE)
        text(f, 112, 140, "+1 MOD SLOT", GREEN)
        sc.ship("hammer", (70, 50))
        return sc, ("PICKUP", "26 PX MAGNET PULLS IT IN. A TOAST NAMES", "WEAPON + NEW TIER OVER THE SHIP FOR 1.5 S.")
    if t == 3:  # cycling case: the icon flips every 0.8 s, shoot it to flip it faster
        sc.add_player()
        for i, ic in enumerate(("rail", "arc", "flak")):
            x = 70 + i * 80
            crate(sc.md, (x, 70), "weapon", ic, 0.0, 2)
            text(sc.md, x - 18, 40, ("NOW", "+0.8 S", "+1.6 S")[i], MIST)
        for i in range(3):
            sc.glow_line((150, 160), (148 + i * 2, 92), YELLOW, 1, 160)
        sc.sparks((150, 90), 8, YELLOW)
        return sc, ("CYCLING CASE", "CONTENTS FLIP RAIL > ARC > FLAK. SHOOTING", "IT FLIPS IT: GRAB WHAT YOUR BUILD NEEDS.")
    if t == 4:  # supply drone crossing the screen, shoot the tether to drop the case
        sc.add_player()
        dp = (90, 40)
        sc.md.rectangle((dp[0] - 14, dp[1] - 4, dp[0] + 14, dp[1] + 4), fill=hexc("566c86"), outline=hexc("94b0c2"))
        for ox in (-14, 14):
            sc.ring((dp[0] + ox, dp[1]), 6, MIST, 120)
        sc.md.line([(dp[0], dp[1] + 4), (dp[0], dp[1] + 28)], fill=MIST)
        crate(sc.md, (dp[0], dp[1] + 36), "weapon", "grav")
        for k in range(5):
            sc.dot((dp[0] + 20 + k * 30, dp[1] + 2), 1, MIST, 100)
        sc.shoot(NOSE, -0.46, 2, 1, YELLOW, rng_len=136)
        sc.sparks((dp[0], dp[1] + 16), 5, YELLOW)
        text(sc.md, 128, 30, "> 60 PX/S", MIST)
        return sc, ("SUPPLY DRONE", "NEUTRAL DRONE CROSSES EVERY 90 S. CUT THE", "CABLE: THE CASE FALLS. MISS IT, IT LEAVES.")
    if t == 5:  # boss reward: three pods, fly through one
        sc.add_player()
        for i, (k, ic, lab) in enumerate((("weapon", "rail", "RAIL T2"), ("mod", "gun", "AP ROUNDS"), ("ammo", "rocket", "ROCKETS X12"))):
            x = 60 + i * 90
            sc.ring((x, 70), 20, (YELLOW, GREEN, MIST)[i], 150)
            sc.dot((x, 70), 18, (YELLOW, GREEN, MIST)[i], 30)
            crate(sc.md, (x, 70), k, ic, 0.0, 2)
            text(sc.md, x - len(lab) * 3, 98, lab, WHITE)
        sc.glow_line(NOSE, (150, 96), YELLOW, 1, 60)
        return sc, ("BOSS REWARD", "THREE PODS, FLY THROUGH ONE: THE OTHER", "TWO BURST. ALWAYS A TIER, A MOD, AN AMMO.")
    # t == 6: crates are pixel bodies too: overshooting an ammo box cooks it off
    sc.add_player()
    cp = (150, 80)
    crate(sc.md, cp, "ammo", "rocket", 0.0, 2)
    sc.shoot(NOSE, 0.0, 1, 1, YELLOW, rng_len=78)
    sc.fireball((168, 70), 10)
    for k in range(5):
        ang = -0.6 + k * 0.3
        sc.glow_line((168, 70), (168 + math.sin(ang) * 40, 70 - math.cos(ang) * 40), MIST, 1, 120)
    sc.ship("kite", (230, 34), 0.5)
    return sc, ("FRAGILE AMMO", "AMMO BOXES HAVE 12 HP: SHOOT ONE AND ITS", "ROCKETS COOK OFF INTO NEARBY ENEMIES.")


def crates_flow():
    M = 6
    sheets = []
    for g in ((1, 2, 3), (4, 5, 6)):
        sheet = Image.new("RGBA", (M + 3 * (PW + M), 30 + PH + CAP + M), INK)
        d = ImageDraw.Draw(sheet)
        big(d, M, M, "DROPS: " + ("HOW A CRATE REACHES YOU" if g[0] == 1 else "SPECIAL SOURCES"), YELLOW, 2)
        for i, t in enumerate(g):
            sc, cap = drop_scene(t)
            px = M + i * (PW + M)
            sheet.alpha_composite(sc.render(), (px, 30))
            d.rectangle((px - 1, 29, px + PW, 30 + PH), outline=SLATE)
            caption(d, px, 30 + PH, *cap, YELLOW)
        sheets.append(sheet)
    return sheets


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, w in enumerate(WEAPONS):
        im = weapon_sheet(i, w)
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(OUT, "weapon_%s.png" % w[0].lower()))
    for n, im in enumerate([crates_designs()] + crates_flow(), 1):
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(OUT, "crates_%d.png" % n))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
