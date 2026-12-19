"""Concept sheets for the planned weapons: each at its 3 tiers, drawn over the real ship sprites and a crop of
the real ground, with the game's bitmap fonts (parsed from pixui.gd).
run: python tools/weapon_sketches.py -> docs/sketches/weapons/idea_<name>.png
Design notes: docs/todo/weapon-arsenal.md. Sketches only: nothing here is used by the game."""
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
ICONS.update({  # 7x7 sheet icons
    "broadside": "0001000010101011111110001000111111101010100001000",
    "tailgun": "0001000001110001111100011100000100000010000010100",
    "mines": "0001000010101000111001111111001110001010100001000",
    "wire": "1100011110001100100000001000000010011000111100011",
    "drones": "0000000100000111101110001000000100011101111000001",
    "ricochet": "1000001010000100100010001010000010010001000100000",
    "nova": "0011100010001010010011011101100100101000100011100",
})


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


INK, SLATE, STEEL, MIST, WHITE = map(hexc, ("1a1c2c", "333c57", "566c86", "94b0c2", "f4f4f4"))
YELLOW, ORANGE, RED, GREEN, CYAN, BLUE = map(hexc, ("ffcd75", "ef7d57", "b13e53", "a7f070", "73eff7", "41a6f6"))
PURPLE, BLACK = hexc("b55cff"), (0, 0, 0, 255)
PW, PH = 300, 230  # one sketch panel, base viewport px (the game renders at 960x540)
CAP = 46  # caption under a panel


def a(c, alpha):
    return c[:3] + (max(0, min(255, int(alpha))),)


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
    x0, y0 = ((0, 400), (110, 480), (60, 440))[seed % 3]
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

    def ship(self, name, pos, scale=0.6, **k):
        s = Ship(name, pos, scale, **k)
        self.ships.append(s)
        return s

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

    def render(self):
        for s in self.ships:
            s.draw(self)
        if self.player:
            self.player.draw(self)
            if self.player.shield:
                self.ring(self.player.pos, 30, CYAN, 90)
        out = self.base
        out.alpha_composite(self.mid)
        # additive glow: blurred and sharp fx added onto the frame
        black = Image.new("RGBA", (PW, PH), BLACK)
        pre = Image.alpha_composite(black, self.fx).convert("RGB")
        glow = pre.filter(ImageFilter.GaussianBlur(3))
        rgb = ImageChops.add(ImageChops.add(out.convert("RGB"), glow), pre)
        return rgb.convert("RGBA")


# --- weapons: one function per weapon, tier t in 1..3 --------------------------------------------
BACK, RIGHT = math.pi, math.pi / 2


def player(sc, pos, shield=False):
    sc.player = Ship("player", pos, 0.75, player=True)
    sc.player.shield = shield
    return pos


def off(p, x, y):
    return p[0] + x, p[1] + y


def toward(p, q):
    """Angle for shoot() from p to q."""
    return math.atan2(q[0] - p[0], p[1] - q[1])


def broadside(sc, t):
    sc.ship("hammer", (58, 112), 0.7)
    sc.ship("strider", (246, 106), 0.7)
    sc.ship("kite", (150, 34), 0.5)
    p = player(sc, (150, 112))
    for side in (-1, 1):
        for k in ((0,), (-1, 0, 1), (-2, -1, 0, 1, 2))[t - 1]:
            g = off(p, side * 15, 4 + k * 5)
            sc.muzzle(g, ORANGE, 4 if t == 1 else 3)
            sc.smoke(off(g, side * 7, 0), 4, 70)
            fan = k * 0.17 if t == 3 else 0.0
            sc.shoot(g, side * (RIGHT + fan), 16 if t == 1 else 12, 3 if t == 1 else 2, ORANGE, width=2)


def tailgun(sc, t):
    prey = [sc.ship("kite", (150, 186), 0.6), sc.ship("hammer", (66, 170), 0.6), sc.ship("strider", (238, 164), 0.6)]
    p = player(sc, (150, 74))
    tail = off(p, 0, 22)
    for side in (-1, 1):  # arc the turret can reach
        ang = BACK + side * (0.12, 1.05, 1.75)[t - 1]
        dx, dy = heading(ang)
        sc.glow_line(tail, off(tail, dx * 46, dy * 46), YELLOW, 1, 70)
    if t == 1:
        sc.shoot(tail, BACK, 12, 1, YELLOW)
    elif t == 2:
        for k in range(3):
            sc.shoot(tail, toward(tail, prey[1].pos) + (k - 1) * 0.05, 10, 1, YELLOW)
    else:
        for x, s in ((-5, prey[1]), (5, prey[2])):
            for k in range(3):
                sc.shoot(off(tail, x, 0), toward(tail, s.pos) + (k - 1) * 0.05, 10, 1, YELLOW)
    sc.muzzle(tail, YELLOW, 4)


def mines(sc, t):
    def mine(p, lit=True):
        sc.dot(p, 4, INK, 255, sc.md)
        sc.dot(p, 3, STEEL, 255, sc.md)
        for k in range(4):
            ang = k / 4 * math.tau + math.pi / 4
            sc.md.line([p, off(p, math.cos(ang) * 6, math.sin(ang) * 6)], fill=MIST)
        sc.dot(p, 1.5, RED)
        sc.ring(p, 14, RED, 110 if lit else 50)

    def blow(s, p, r):
        s.hole(p, r, sc.rng)
        sc.fireball(p, r * 0.7)

    if t == 1:
        e = sc.ship("hammer", (110, 168), 0.7)
        player(sc, (190, 60))
        blow(e, (122, 154), 17)
        mine((190, 108))
    elif t == 2:
        e = sc.ship("strider", (70, 168), 0.65)
        sc.ship("kite", (232, 180), 0.6)
        player(sc, (228, 52))
        blow(e, (84, 152), 15)
        for q in ((124, 136), (164, 116), (200, 92)):
            mine(q)
    else:
        e = sc.ship("hammer", (80, 164), 0.7)
        k = sc.ship("kite", (222, 160), 0.65)
        player(sc, (150, 54))
        for q in ((66, 152), (92, 170), (80, 138)):  # latched on the hull, about to go off together
            mine(q)
        for q, s in (((160, 124), k), ((186, 112), k)):  # drawn in by the magnet
            mine(q)
            end = off(s.pos, -8, -6)
            for i in range(5):
                u, v = i / 5 + 0.1, i / 5 + 0.2
                sc.glow_line((q[0] + (end[0] - q[0]) * u, q[1] + (end[1] - q[1]) * u),
                             (q[0] + (end[0] - q[0]) * v, q[1] + (end[1] - q[1]) * v), RED, 1, 170)


def wire(sc, t):
    def post(p):
        sc.dot(p, 4, INK, 255, sc.md)
        sc.dot(p, 3, MIST, 255, sc.md)
        sc.dot(p, 1.5, GREEN)

    def strand(p, q):
        """Cuts a 3 px slot through every ship it crosses."""
        n = int(math.dist(p, q))
        for i in range(n):
            x = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
            s = sc.hit_ship(x)
            if s:
                s.hole(x, 1.5, sc.rng)
                if i % 9 == 0:
                    sc.sparks(x, 3, YELLOW)
        sc.glow_line(p, q, GREEN, 3, 70)
        sc.glow_line(p, q, WHITE, 1, 230)

    if t == 1:
        sc.ship("hammer", (140, 130), 0.75)
        p = player(sc, (238, 92))
        strand(off(p, 0, 20), (58, 148))
        post((58, 148))
    elif t == 2:
        sc.ship("strider", (104, 132), 0.65)
        sc.ship("kite", (196, 136), 0.65)
        player(sc, (262, 64))
        strand((44, 126), (256, 138))
        post((44, 126))
        post((256, 138))
    else:
        sc.ship("hammer", (150, 136), 0.75)
        sc.ship("kite", (44, 74), 0.5)
        player(sc, (258, 64))
        tri = [(150, 74), (92, 172), (214, 168)]
        for i in range(3):
            strand(tri[i], tri[(i + 1) % 3])
        for q in tri:
            post(q)


def drones(sc, t):
    tg = [sc.ship("kite", (48, 116), 0.6), sc.ship("strider", (254, 128), 0.6), sc.ship("hammer", (150, 34), 0.55)]
    p = player(sc, (150, 138))

    def drone(q, target):
        ang = toward(q, target.pos)
        for k in range(2):
            sc.shoot(q, ang + (k - 0.5) * 0.08, 7, 1, CYAN, dash=(5, 6))
        sc.md.polygon([off(q, 0, -6), off(q, 6, 4), off(q, 0, 2), off(q, -6, 4)], fill=MIST, outline=INK)
        sc.dot(q, 1.5, CYAN)

    if t < 3:
        for side, s in ((-1, tg[0]), (1, tg[1]))[:t]:
            drone(off(p, side * 38, 0), s)
    else:  # sent out: each one circles its own ship
        for s, q in ((tg[0], (84, 78)), (tg[1], (214, 172)), (tg[2], (196, 70))):
            sc.glow_line(p, q, CYAN, 1, 45)
            drone(q, s)
    sc.ring(p, 38, CYAN, 40)


def ricochet(sc, t):
    """Bolts bounce off the screen edge, plates and shields. Paths are laid by hand."""
    tg = [sc.ship("warden", (150, 92), 0.75), sc.ship("kite", (222, 46), 0.55), sc.ship("strider", (76, 44), 0.55)]
    nose = off(player(sc, (150, 200)), 0, -22)
    sc.muzzle(nose, GREEN)

    def bounce(pts, last):
        for p, q in zip(pts, pts[1:]):
            sc.glow_line(p, q, GREEN, 2, 210)
            sc.sparks(q, 5, WHITE)
            sc.ring(q, 5, GREEN, 150)
        sc.shoot(pts[-1], toward(pts[-1], last.pos), 14, 2, GREEN, width=2)

    if t == 1:
        bounce([nose, (298, 104)], tg[1])
    elif t == 2:
        bounce([nose, (298, 104)], tg[1])
        bounce([nose, (2, 104)], tg[2])
    else:  # every bounce splits the bolt in two
        for edge, s in (((298, 104), tg[1]), ((2, 104), tg[2])):
            bounce([nose, edge], s)
            bounce([edge], tg[0])


def nova(sc, t):
    for q, n in (((56, 62), "kite"), ((246, 70), "hammer"), ((62, 182), "strider"), ((240, 184), "kite")):
        s = sc.ship(n, q, 0.6)
        r0 = (64, 84, 84)[t - 1]
        ang = math.atan2(q[1] - 120, q[0] - 150)
        for k in range(-9, 10):  # the ring strips the side that faces the player
            x = (150 + math.cos(ang + k * 0.06) * r0, 120 + math.sin(ang + k * 0.06) * r0)
            if s.solid(x):
                s.hole(x, 2.5, sc.rng)
                sc.sparks(x, 1, YELLOW)
        if t > 1:  # thrown outward
            dx, dy = math.cos(ang), math.sin(ang)
            for k in (-8, 0, 8):
                b = (q[0] + dx * 28 - dy * k, q[1] + dy * 28 + dx * k)
                sc.glow_line(b, off(b, dx * 12, dy * 12), MIST, 1, 170)
    p = player(sc, (150, 120))
    R = (64, 84, 84)[t - 1]
    for r, al, w in ((R, 230, 2), (R - 5, 110, 2), (R - 12, 50, 3)):
        sc.ring(p, r, CYAN, al, w)
    if t == 3:
        sc.ring(p, 46, PURPLE, 220, 2)
        for k in range(10):  # enemy shots caught by the ring fly back out
            ang = k / 10 * math.tau + 0.2
            q = off(p, math.cos(ang) * 58, math.sin(ang) * 58)
            sc.glow_line(q, off(q, math.cos(ang) * 10, math.sin(ang) * 10), PURPLE, 1, 220)
            sc.dot(q, 1.5, hexc("ff4d6d"))
    sc.dot(p, 26, BLUE, 40)


# name, icon, colour, slot, role, counter + throttle, tiers: (title, 2 caption lines)
IDEAS = [
    ("BROADSIDE", "broadside", ORANGE, "SECONDARY", broadside, "CANNONS ON BOTH FLANKS: FLY BETWEEN TWO SHIPS",
     "NOTHING FIRES AHEAD, PLATES STOP IT  /  THROTTLE: SLOW RELOAD",
     [("T1 CANNON", "ONE HEAVY SHELL LEFT AND ONE RIGHT.", "ENERGY 16, CRATER 3."),
      ("T2 BATTERY", "THREE SHELLS PER SIDE, SIDE BY SIDE:", "SAWS A WING OFF AT THE ROOT."),
      ("T3 FULL SALVO", "FIVE PER SIDE, FANNED OVER 0.7 RAD.", "COVERS BOTH FLANKS.")]),
    ("TAILGUN", "tailgun", YELLOW, "SECONDARY", tailgun, "SHOOTS BACK AT SHIPS THAT SLIPPED PAST",
     "BLIND AHEAD, PLATES STOP IT  /  THROTTLE: HEAT",
     [("T1 FIXED", "ONE STREAM STRAIGHT BACK.", "ENGINES AND TANKS SIT THERE."),
      ("T2 TURRET", "AIMS ITSELF AT THE NEAREST SHIP", "WITHIN 60 DEGREES OF THE TAIL."),
      ("T3 TWIN TURRET", "TWO BARRELS, TWO TARGETS,", "100 DEGREES TO EITHER SIDE.")]),
    ("MINES", "mines", RED, "SECONDARY", mines, "DROPPED BEHIND, BLOWS UP WHATEVER FOLLOWS",
     "SITS STILL, SHIELDS EAT THE BLAST  /  THROTTLE: AMMO",
     [("T1 MINE", "ONE MINE OUT OF THE TAIL, ARMS IN 0.5 S,", "BLAST 30 WHEN A SHIP IS NEAR."),
      ("T2 STRING", "FOUR MINES IN A ROW FOR ONE AMMO:", "DRAW A WALL WITH YOUR PATH."),
      ("T3 LIMPET", "MAGNETIC: FLY TO THE HULL, LATCH ON,", "THEN ALL GO OFF TOGETHER.")]),
    ("WIRE", "wire", GREEN, "SECONDARY", wire, "A CUTTING WIRE THAT SHIPS FLY INTO",
     "YOU PLACE IT AHEAD OF TIME, SHIELDS SNAP IT  /  THROTTLE: 1 OUT",
     [("T1 TRAIL", "DROP A POST, THE WIRE RUNS TO YOUR TAIL.", "SWEEP IT THROUGH SHIPS, 3 S."),
      ("T2 TRIPWIRE", "SECOND PULL DROPS A SECOND POST:", "THE WIRE STAYS FOR 5 S WITHOUT YOU."),
      ("T3 FENCE", "THREE POSTS CLOSE INTO A TRIANGLE.", "SHIPS CROSSING IT COME OUT IN PIECES.")]),
    ("DRONES", "drones", CYAN, "SECONDARY", drones, "SMALL WINGMEN THAT COVER YOUR FLANKS",
     "ENEMY FIRE KILLS THEM, WEAK GUNS  /  THROTTLE: REBUILD 6 S",
     [("T1 WINGMAN", "ONE DRONE AT YOUR WING, SHOOTS AT THE", "NEAREST SHIP, ANY DIRECTION."),
      ("T2 PAIR", "ONE ON EACH SIDE. ALSO BLOCKS SHOTS", "WITH ITS BODY."),
      ("T3 HUNTERS", "THREE. RMB SENDS THEM OUT: EACH", "CIRCLES ITS OWN SHIP.")]),
    ("RICOCHET", "ricochet", GREEN, "PRIMARY", ricochet, "BOUNCES OFF EDGES AND PLATES, HITS FROM THE SIDE",
     "HARD TO AIM, WEAK HEAD ON  /  THROTTLE: LOW RATE, 5 /S",
     [("T1 BOUNCE", "ONE BOLT, 2 BOUNCES OFF SCREEN EDGES,", "PLATES OR SHIELDS."),
      ("T2 MIRRORED", "TWO BOLTS IN A V, ONE OFF EACH EDGE.", "AROUND ARMOR, INTO THE SIDES."),
      ("T3 SPLIT", "EACH BOUNCE SPLITS A BOLT IN TWO.", "CROSSFIRE OVER THE WHOLE SCREEN.")]),
    ("NOVA", "nova", CYAN, "SECONDARY", nova, "A RING IN ALL DIRECTIONS WHEN SURROUNDED",
     "SHORT RANGE, SHALLOW CUTS  /  THROTTLE: COSTS 40 OF YOUR OWN SHIELD",
     [("T1 RING", "RADIUS 85, STRIPS THE HULL FACING YOU.", "DRAINS SHIELDS BY 40."),
      ("T2 SHOCKWAVE", "RADIUS 110, THROWS SHIPS OUTWARD:", "THEY RAM EACH OTHER."),
      ("T3 REFLECT", "THE RING ALSO THROWS ENEMY SHOTS", "BACK WHERE THEY CAME FROM.")]),
]


def caption(d, x, y, title, l1, l2, col):
    big(d, x + 2, y + 4, title, col)
    text(d, x + 2, y + 18, l1, MIST)
    text(d, x + 2, y + 28, l2, MIST)


def weapon_sheet(i, w):
    name, ic, col, slot, fn, role, counter, tiers = w
    M, HEAD = 6, 52
    sheet = Image.new("RGBA", (M + 3 * (PW + M), HEAD + PH + CAP + M), INK)
    d = ImageDraw.Draw(sheet)
    icon(d, M, M + 2, ic, col, 3)
    x = big(d, M + 30, M, name, col, 2) + M + 40
    text(d, x, M + 2, slot, YELLOW)
    text(d, x, M + 12, role, WHITE)
    text(d, M + 30, M + 24, "COUNTER: " + counter, MIST)
    for t in (1, 2, 3):
        sc = Scene(i * 10 + t)
        fn(sc, t)
        px = M + (t - 1) * (PW + M)
        sheet.alpha_composite(sc.render(), (px, HEAD))
        d.rectangle((px - 1, HEAD - 1, px + PW, HEAD + PH), outline=SLATE)
        caption(d, px, HEAD + PH, *tiers[t - 1], col)
    return sheet


def save2x(im, name):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(OUT, name))


if __name__ == "__main__":
    for n, w in enumerate(IDEAS, 20):
        save2x(weapon_sheet(n, w), "idea_%s.png" % w[0].lower())
