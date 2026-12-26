"""One simple picture per game mechanic: two panels that explain it, drawn with the real ship sprites.
run: python tools/mechanic_sketches.py [name ...] -> docs/mechanics/<name>.png (no name: all of them)
The rule behind them: docs/game-design.md section 1. Sketches only: nothing here is used by the game."""
import copy
import json
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter

import gen_icons
from boss_max_sketches import BAND
from weapon_sketches import (BACK, BLUE, CYAN, GREEN, INK, MIST, ORANGE, PH, PURPLE, PW, RED, REPO, SLATE, SRC, STEEL,
                             WHITE, YELLOW, Scene, Ship, a, big, caption, heading, hexc, icon, off, toward)

OUT = os.path.join(REPO, "docs", "mechanics")
VIOLET = hexc("ff7ae8")  # the Amethyst's light
SHOT = hexc("ff4d6d")  # enemy fire


# --- helpers -------------------------------------------------------------------------------------
def scene(seed):
    sc = Scene(seed)
    sc.base.paste(hexc("22344a"), (0, 0, PW, PH))  # plain backdrop: the mechanic is the picture
    return sc


def me(sc, pos, scale=1.0, rot=0.0):
    s = Ship("player", pos, scale, rot, player=True)
    sc.ships.append(s)
    return s


def colours(name, parts):
    path = os.path.join(REPO, "player", "player.json") if name == "player" else \
        os.path.join(REPO, "enemies", name, name + ".json")
    defs = json.load(open(path, encoding="utf-8"))["parts"]
    out = {hexc(p["color"]) for p in defs if p["name"] in parts}
    assert len(out) == len(parts), (name, parts)
    return out


def cells(s, name, *parts):
    """Scene positions of every pixel of these parts."""
    want, px = colours(name, parts), s.parts.load()
    return [(x + s.ox, y + s.oy) for y in range(s.img.height) for x in range(s.img.width) if px[x, y] in want]


def centre(s, name, *parts):
    c = cells(s, name, *parts)
    return sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c)


def tear(sc, s, name, parts, move, rot=0.0):
    """Moves these parts off the ship as one loose piece."""
    piece = copy.copy(s)
    piece.img = Image.new("RGBA", s.img.size, (0, 0, 0, 0))
    piece.px = piece.img.load()
    for x, y in cells(s, name, *parts):
        q = x - s.ox, y - s.oy
        piece.px[q] = s.px[q]
        s.px[q] = (0, 0, 0, 0)
    piece.img = piece.img.rotate(rot, Image.NEAREST)
    piece.px = piece.img.load()
    piece.ox, piece.oy = s.ox + move[0], s.oy + move[1]
    sc.ships.append(piece)
    return piece


def holes(sc, s, pts, r=5):
    for p in pts:
        s.hole(off(s.pos, *p), r, sc.rng)


def arrow(sc, p, q, col=WHITE):
    sc.fd.line([p, q], fill=a(col, 230), width=2)
    ang = toward(p, q)
    for side in (-1, 1):
        dx, dy = heading(ang + side * 2.5)
        sc.fd.line([q, off(q, dx * 8, dy * 8)], fill=a(col, 230), width=2)


def tracer(sc, p, q, col, hit=True):
    n = int(math.dist(p, q) / 12)
    for i in range(n):
        u, v = i / n, (i + 0.5) / n
        sc.glow_line((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u),
                     (p[0] + (q[0] - p[0]) * v, p[1] + (q[1] - p[1]) * v), col, 1, 220)
    if hit:
        sc.sparks(q, 8, WHITE)


def shot(sc, p, ang, col=SHOT, trail=12):
    dx, dy = heading(ang)
    sc.glow_line(p, off(p, -dx * trail, -dy * trail), col, 2, 150)
    sc.dot(p, 2.5, col)


def target(sc, p, r=9, col=YELLOW):
    sc.ring(p, r, col, 255, 2)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        sc.glow_line(off(p, dx * (r - 3), dy * (r - 3)), off(p, dx * (r + 4), dy * (r + 4)), col)


def bubble(sc, p, r, col=CYAN):
    sc.dot(p, r, col, 28)
    sc.ring(p, r, col, 220, 2)


def crate(sc, p, col=YELLOW, r=8):
    sc.md.rectangle((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=STEEL, outline=INK)
    sc.md.rectangle((p[0] - r + 3, p[1] - r + 3, p[0] + r - 3, p[1] + r - 3), fill=col, outline=INK)


def plus(d, p, r, col):
    d.rectangle((p[0] - r, p[1] - r / 3, p[0] + r, p[1] + r / 3), fill=col)
    d.rectangle((p[0] - r / 3, p[1] - r, p[0] + r / 3, p[1] + r), fill=col)


def bits(sc, p, n, reach, col=MIST):
    for _ in range(n):
        ang, d = sc.rng.uniform(0, math.tau), sc.rng.uniform(reach * 0.3, reach)
        q = off(p, math.cos(ang) * d, math.sin(ang) * d)
        sc.md.rectangle((q[0], q[1], q[0] + 2, q[1] + 2), fill=col)


def bar(sc, p, fill, col, w=70):
    sc.md.rectangle((p[0], p[1], p[0] + w, p[1] + 8), fill=INK, outline=MIST)
    sc.md.rectangle((p[0] + 2, p[1] + 2, p[0] + 2 + (w - 4) * fill, p[1] + 6), fill=col)


def ghost(sc, name, pos, scale, alpha, rot=0.0):
    g = Ship(name, pos, scale, rot, player=name == "player")
    g.img.putalpha(g.img.getchannel("A").point(lambda v: alpha if v else 0))
    sc.base.alpha_composite(g.img, (g.ox, g.oy))


MID = (150, 115)


# --- in the game ---------------------------------------------------------------------------------
def pixel_damage(sc, t):
    s = sc.ship("kite", (150, 80), 1.0)
    if t == 1:
        tracer(sc, (128, 225), (128, 96), YELLOW)
    else:
        holes(sc, s, [(-22, 8), (-20, -4), (-24, -16), (18, 0), (30, -12)], 6)


def tearing(sc, t):
    s = sc.ship("hammer", (150, 100), 1.2)
    root = [(17, y) for y in range(-18, 10, 5)]
    holes(sc, s, root, 3)
    if t == 1:
        tracer(sc, (167, 225), (167, 118), YELLOW)
        target(sc, (167, 95), 16)
    else:
        tear(sc, s, "hammer", ["wing_r", "engine_2", "engine_3", "cowl_20_r", "cowl_38_r"], (38, 34), -25)


def weak_points(sc, t):
    s = sc.ship("strider", MID, 1.1)
    p = centre(s, "strider", "cockpit")
    if t == 1:
        target(sc, p, 14)
        tracer(sc, (p[0], 225), off(p, 0, 4), YELLOW)
    else:
        for part, mv, r in (("rotor_0", (-28, -18), 20), ("rotor_1", (28, -20), -30), ("rotor_2", (-30, 20), -25),
                            ("rotor_3", (30, 18), 35)):
            tear(sc, s, "strider", [part], mv, r)
        s.hole(p, 22, sc.rng)
        sc.fireball(off(p, 0, -12), 34)
        bits(sc, MID, 40, 80)


def flight(sc, t):
    if t == 1:
        me(sc, (150, 140), 1.4)
        arrow(sc, (150, 80), (150, 25), GREEN)
    else:
        s = Ship("player", (150, 140), 1.4, player=True)
        tear(sc, s, "player", ["wing_r"], (70, 40))
        sc.ships.pop()
        s.img = s.img.rotate(-18, Image.NEAREST)
        sc.ships.append(s)
        sc.fd.arc((150, 22, 270, 142), 180, 260, fill=a(ORANGE, 230), width=2)
        arrow(sc, (196, 23), (206, 22), ORANGE)


def guns(sc, t):
    s = sc.ship("kite", (150, 75), 1.0)
    left, right = (100, 62), (199, 62)
    for g in (left, right):
        if t == 2 and g == right:
            s.hole(g, 13, sc.rng)
            sc.sparks(g, 10, YELLOW)
            sc.smoke(off(g, 8, -8), 7)
            continue
        sc.muzzle(g, SHOT, 4)
        for k in (45, 85, 125):
            shot(sc, off(g, 0, k), BACK)


def tanks(sc, t):
    s = sc.ship("hammer", (95, 100), 1.0)
    n = sc.ship("kite", (222, 100), 0.8)
    p = centre(s, "hammer", "bomb_bay")
    if t == 1:
        target(sc, p, 16)
        tracer(sc, (p[0], 225), off(p, 0, 8), YELLOW)
    else:
        s.hole(p, 24, sc.rng)
        sc.ring(p, 78, ORANGE, 170, 2)
        sc.fireball(p, 34)
        for q in ((190, 84), (194, 100), (200, 116)):
            n.hole(q, 5, sc.rng)
            tracer(sc, p, q, ORANGE)


def plates(sc, t):
    s = sc.ship("warden", (150, 75), 1.0)
    edge = (150, 124)
    for x, y in cells(s, "warden", "front_plate"):
        sc.fd.point((x, y), fill=a(BLUE, 150))
    if t == 1:
        tracer(sc, (150, 225), edge, YELLOW)
        for ang in (-2.2, 2.2, -1.8, 1.8):
            dx, dy = heading(ang)
            sc.glow_line(edge, off(edge, dx * 22, dy * 22 + 6), WHITE)
    else:
        sc.shoot((150, 225), 0, 60, 3, CYAN, dash=(400, 1), width=2, rng_len=140)


def shields(sc, t):
    s = sc.ship("strider", (150, 80), 0.9)
    if t == 1:
        bubble(sc, s.pos, 68)
        for x in (128, 150, 172):
            tracer(sc, (x, 225), (x, 80 + math.sqrt(68 ** 2 - (x - 150) ** 2)), YELLOW)
    else:
        for i in range(0, 24, 2):  # what is left of the field
            b = (82, 12, 218, 148)
            sc.fd.arc(b, i * 15, i * 15 + 9, fill=a(CYAN, 80), width=1)
        for x in (128, 150, 172):
            sc.shoot((x, 225), 0, 12, 3, YELLOW)


def ramming(sc, t):
    e = sc.ship("kite", (150, 70), 1.0)
    p = me(sc, (150, 140), 1.2)
    e.hole((150, 112), 18, sc.rng)
    if t == 1:
        bubble(sc, p.pos, 44)
    else:
        p.hole((150, 106), 13, sc.rng)
    sc.sparks((150, 104), 26, YELLOW)


def crates(sc, t):
    if t == 1:
        sc.fireball((150, 70), 30)
        bits(sc, (150, 70), 40, 60)
        crate(sc, (150, 130))
        arrow(sc, (150, 98), (150, 116), MIST)
    else:
        me(sc, (150, 140), 1.2)
        for x, c in ((115, YELLOW), (185, CYAN)):
            crate(sc, (x, 66), c, 7)
            sc.ring((x, 66), 15, c, 120)
        arrow(sc, (150, 92), (150, 52), GREEN)


# --- moves, power-ups, repair, enemies ---------------------------------------------------------------------------------------
def side_dash(sc, t):
    if t == 1:
        p = me(sc, (90, 145))
        arrow(sc, off(p.pos, 40, 0), off(p.pos, 95, 0), CYAN)
    else:
        for i in range(4):
            ghost(sc, "player", (90 + i * 30, 145), 1.0, 40 + i * 25)
        me(sc, (215, 145))
    for y in (30, 60, 90) if t == 1 else (80, 130, 180):
        shot(sc, (90, y), BACK)


def barrel_roll(sc, t):
    p = me(sc, (150, 135), 1.3)
    if t == 1:
        for x in (118, 182):
            shot(sc, (x, 142), BACK, trail=70)
            sc.sparks((x, 146), 10, YELLOW)
    else:
        w = p.img.width // 4
        p.img = p.img.resize((w, p.img.height), Image.NEAREST)
        p.ox = 150 - w // 2
        for x in (118, 182):
            shot(sc, (x, 200), BACK, trail=130)
        sc.fd.arc((122, 70, 178, 92), 20, 320, fill=a(CYAN, 220), width=2)


def ram_boost(sc, t):
    e = sc.ship("hammer", (150, 75) if t == 1 else (150, 130), 1.0)
    if t == 1:
        p = me(sc, (150, 180))
        bubble(sc, p.pos, 38)
        arrow(sc, (200, 190), (200, 130), CYAN)
    else:
        for y in range(70, 200, 4):
            e.hole((150, y), 11, sc.rng)
        for x in (136, 150, 164):
            sc.glow_line((x, 80), (x, 222), CYAN, 3, 110)
        me(sc, (150, 45))
        sc.sparks((150, 110), 24, YELLOW)
        bits(sc, (150, 130), 24, 40)


def laser_pointer(sc, t):
    e = sc.ship("kite", (222, 60), 0.8)
    p = me(sc, (110, 175), 1.0, -27)
    ang = toward(p.pos, e.pos)
    nose = off(p.pos, heading(ang)[0] * 34, heading(ang)[1] * 34)
    if t == 1:
        for k in (-0.22, 0.22):
            dx, dy = heading(ang + k)
            tracer(sc, nose, off(nose, dx * 130, dy * 130), STEEL, False)
    else:
        q = nose
        while not e.solid(q):
            q = off(q, *heading(ang))
        sc.glow_line(nose, q, RED, 1, 255)
        sc.dot(q, 3, RED)
        target(sc, q, 8, RED)


def invulnerability(sc, t):
    p = me(sc, (150, 145), 1.2)
    sc.ring(p.pos, 46, YELLOW, 255, 3)
    sc.dot(p.pos, 46, YELLOW, 50)
    if t == 1:
        for x in (125, 150, 175):
            shot(sc, (x, 92 + abs(x - 150) * 0.4), BACK, trail=50)
            sc.sparks((x, 98), 8, WHITE)
    else:
        e = sc.ship("kite", (150, 70), 1.0)
        for q in ((150, 118), (138, 100), (162, 100), (150, 88)):
            e.hole(q, 17, sc.rng)
        sc.sparks((150, 100), 26, YELLOW)
        bits(sc, (150, 80), 30, 60)


def slow_time(sc, t):
    sc.ship("kite", (150, 40), 0.7)
    for x, y in ((110, 95), (150, 110), (190, 95)):
        shot(sc, (x, y), BACK, trail=45 if t == 1 else 5)
    if t == 2:
        for i in range(4):
            ghost(sc, "player", (70 + i * 35, 180), 0.9, 35 + i * 25)
        c = (262, 34)
        sc.ring(c, 14, CYAN, 255, 2)
        sc.glow_line(c, off(c, 0, -9), WHITE, 2)
        sc.glow_line(c, off(c, 6, 3), WHITE, 2)
    me(sc, (150, 180) if t == 1 else (215, 180), 0.9)


def magnet(sc, t):
    me(sc, (150, 130), 1.0)
    for x, y, c in ((45, 50, YELLOW), (255, 60, CYAN), (60, 195, CYAN), (250, 190, YELLOW)):
        if t == 1:
            crate(sc, (x, y), c, 7)
            continue
        q = (x + (150 - x) * 0.4, y + (130 - y) * 0.4)
        sc.glow_line((x, y), q, c, 2, 130)
        crate(sc, q, c, 7)
        arrow(sc, (x + (150 - x) * 0.5, y + (130 - y) * 0.5), (x + (150 - x) * 0.66, y + (130 - y) * 0.66), WHITE)
    if t == 2:
        sc.ring((150, 130), 110, PURPLE, 110)


def reflector(sc, t):
    e = sc.ship("kite", (150, 45), 0.7)
    p = me(sc, (150, 170))
    col = CYAN if t == 1 else PURPLE
    bubble(sc, p.pos, 42, col)
    if t == 1:
        for x in (130, 150, 170):
            tracer(sc, (x, 80), (x, 170 - math.sqrt(42 ** 2 - (x - 150) ** 2)), SHOT)
    else:
        for x, q in ((130, (128, 52)), (150, (150, 72)), (170, (172, 52))):
            e.hole(q, 6, sc.rng)
            b = (x, 170 - math.sqrt(42 ** 2 - (x - 150) ** 2))
            tracer(sc, b, q, PURPLE)


HURT = [(-32, 18), (-24, 8), (30, 22), (4, 30), (20, 6)]


def repair_crate(sc, t):
    s = me(sc, (150, 135), 1.8)
    holes(sc, s, HURT, 12 if t == 1 else 6)
    if t == 1:
        crate(sc, (150, 35), WHITE, 11)
        plus(sc.md, (150, 35), 6, RED)
        arrow(sc, (150, 54), (150, 70), MIST)
    else:
        for p in HURT:
            sc.ring(off(s.pos, *p), 9, GREEN, 220, 2)
        plus(sc.fd, (240, 50), 10, GREEN)


def scrap(sc, t):
    if t == 1:
        s = sc.ship("strider", (150, 85), 0.9)
        tear(sc, s, "strider", ["rotor_3"], (30, 30), 30)
        holes(sc, s, [(10, 10), (0, -10)], 10)
        bits(sc, (170, 130), 40, 60, YELLOW)
    else:
        s = me(sc, (150, 130), 1.6)
        holes(sc, s, HURT, 7)
        for i in range(16):
            ang = i / 16 * math.tau
            q = off(s.pos, math.cos(ang) * 95, math.sin(ang) * 85)
            sc.md.rectangle((q[0], q[1], q[0] + 3, q[1] + 3), fill=YELLOW)
            sc.glow_line(q, off(q, -math.cos(ang) * 22, -math.sin(ang) * 22), YELLOW, 1, 130)
        for p in HURT:
            sc.ring(off(s.pos, *p), 9, GREEN, 200)


def repair_or_upgrade(sc, t):
    if t == 1:
        s = sc.ship("crescent", (150, 105), 0.5)
        for p, r in (((90, 90), 26), ((205, 115), 30), ((150, 80), 22)):
            s.hole(p, r * 0.7, sc.rng)
            sc.fireball(p, r)
        return
    for i, c in enumerate((GREEN, YELLOW, PURPLE)):
        x = 22 + i * 90
        sc.md.rectangle((x, 70, x + 76, 160), fill=INK, outline=c, width=2)
        m = (x + 38, 115)
        if i == 0:
            plus(sc.md, m, 20, c)
        elif i == 1:
            for k in (-14, 0, 14):
                sc.md.line([off(m, -18, k + 8), off(m, 0, k - 8), off(m, 18, k + 8)], fill=c, width=5)
        else:  # question mark
            sc.md.arc((m[0] - 14, m[1] - 26, m[0] + 14, m[1] + 2), 180, 90, fill=c, width=5)
            sc.md.rectangle((m[0] - 2, m[1], m[0] + 2, m[1] + 12), fill=c)
            sc.md.rectangle((m[0] - 2, m[1] + 18, m[0] + 2, m[1] + 22), fill=c)


def shield_carrier(sc, t):
    c = sc.ship("lantern", (150, 90), 0.7)
    for x in (70, 230):
        s = sc.ship("kite", (x, 100), 0.6)
        if t == 2:
            s.hole((x, 110), 9, sc.rng)
            tracer(sc, (x, 225), (x, 116), YELLOW)
    if t == 1:
        sc.fd.ellipse((16, 22, 284, 168), fill=a(CYAN, 28), outline=a(CYAN, 220), width=2)
        for x in (70, 150, 230):
            tracer(sc, (x, 225), (x, 168 if x == 150 else 154), YELLOW)
    else:
        e = centre(c, "lantern", "emitter")
        c.hole(e, 13, sc.rng)
        sc.fireball(e, 14)


def kamikaze(sc, t):
    e = sc.ship("kite", (80, 55) if t == 1 else (120, 100), 0.8, rot=0 if t == 1 else 35)
    holes(sc, e, [(-20, -6), (-12, 4), (14, -10)], 7)
    p = me(sc, (205, 185), 0.9)
    for i in range(7):
        sc.smoke(off(e.pos, -10 - i * 8, -22 - i * 7), 4 + i, 120 - i * 12)
    if t == 2:
        arrow(sc, off(e.pos, 24, 28), off(p.pos, -22, -26), RED)
        target(sc, p.pos, 34, RED)


def cargo_ship(sc, t):
    s = sc.ship("liner", (150, 80), 2.0)
    if t == 1:
        q = centre(s, "liner", "box_0")
        target(sc, (q[0] - 20, q[1] + 4), 9)
        tracer(sc, (q[0] - 20, 225), (q[0] - 20, q[1] + 14), YELLOW)
    else:
        for p in cells(s, "liner", "box_0", "face_0"):
            s.px[p[0] - s.ox, p[1] - s.oy] = (0, 0, 0, 0)
        crate(sc, (205, 170), YELLOW, 10)
        sc.ring((205, 170), 20, GREEN, 220, 2)
        arrow(sc, (186, 104), (200, 144), MIST)


def waves(sc, t):
    if t == 1:
        for n, p in (("kite", (60, 50)), ("warden", (215, 80)), ("kite", (130, 150)), ("liner", (250, 185))):
            sc.ship(n, p, 0.55)
        return
    for n, p, c in (("lantern", (150, 70), CYAN), ("kite", (70, 120), RED), ("kite", (230, 120), RED),
                    ("liner", (150, 160), YELLOW)):
        sc.ship(n, p, 0.55)
        sc.ring(p, 40, c, 200, 2)


ROCK = [hexc("2e2725"), hexc("4a403b"), hexc("685b52"), hexc("8a7c70")]  # rock.gd COLORS, dark to lit


def rock(sc, p, r, seed, cut=None):
    """A lumpy asteroid of about radius r at p, lit from the top-left like rock.gd's; `cut` keeps only
    the pixels on one side of a line through p (angle, side) for a broken piece."""
    import random
    rng = random.Random(seed)
    ph = [rng.uniform(0, math.tau) for _ in range(3)]
    px = sc.mid.load()
    for y in range(int(p[1] - r * 1.4), int(p[1] + r * 1.4)):
        for x in range(int(p[0] - r * 1.4), int(p[0] + r * 1.4)):
            dx, dy = x + 0.5 - p[0], y + 0.5 - p[1]
            ang = math.atan2(dy, dx)
            edge = r * (1 + 0.14 * math.sin(ang * 2 + ph[0]) + 0.09 * math.sin(ang * 3 + ph[1]) + 0.05 * math.sin(ang * 7 + ph[2]))
            d = math.hypot(dx, dy)
            if d > edge or not (0 <= x < PW and 0 <= y < PH):
                continue
            if cut and (math.cos(cut[0]) * dx + math.sin(cut[0]) * dy) * cut[1] < 0:
                continue
            lit = min(max(0.55 - (dx + dy) * 0.7 / edge * 0.55 + rng.uniform(-0.08, 0.08), 0), 0.999)
            tone = min(max(int(lit * 4 + (0.25 if (x + y) % 2 == 0 else -0.25)), 0), 3)
            if d > edge - 1:
                tone = max(tone - 1, 0)
            px[x, y] = tuple(ROCK[tone][:3]) + (255,)


def stages(sc, t):
    if t == 1:
        e = sc.ship("kite", (110, 60), 0.8)
        holes(sc, e, [(-14, -4), (10, 6)], 6)
        ghost(sc, "kite", (190, 150), 0.45, 150, 40)
        sc.dot((196, 158), 9, INK, 120, sc.md)
        arrow(sc, (130, 90), (175, 135), MIST)
        for i in range(5):
            sc.smoke(off((230, 190), i * 4, -i * 8), 5 + i * 2, 120 - i * 18)
        sc.fireball((230, 195), 12)
        return
    sc.base.paste(hexc("0b0614"), (0, 0, PW, PH))
    for i in range(70):
        q = (sc.rng.randrange(PW), sc.rng.randrange(PH))
        sc.base.putpixel(q, (200, 200, 230, 255) if i % 5 else (255, 230, 200, 255))
    e = sc.ship("kite", (150, 110), 0.8)
    for part, mv, r in (("wing_l", (-55, -10), -40), ("wing_r", (60, 15), 35)):
        tear(sc, e, "kite", [part], mv, r)
    sc.fireball((150, 110), 16)
    for ang in (-1.75, 1.6, 0.3, 3.4):
        dx, dy = heading(ang)
        arrow(sc, off((150, 110), dx * 70, dy * 60), off((150, 110), dx * 120, dy * 100), MIST)


def asteroids(sc, t):
    e = sc.ship("kite", (150, 40) if t == 1 else (230, 50), 0.7)
    me(sc, (150, 195), 0.9)
    if t == 1:
        rock(sc, (150, 115), 30, 4)
        for x, y in ((140, 82), (160, 84)):
            for k in (12, 30):
                shot(sc, (x, y - k), BACK)
            sc.sparks((x, y + 4), 8, YELLOW)
        tracer(sc, (150, 180), (150, 148), YELLOW)
        return
    for c, cut, mv in (((150, 115), (0.6, 1), (40, -30)), ((150, 115), (0.6, -1), (-30, 10))):
        rock(sc, off(c, *mv), 30, 4, cut)
    rock(sc, (205, 75), 9, 8)
    sc.sparks((215, 66), 22, YELLOW)
    e.hole((218, 64), 9, sc.rng)
    arrow(sc, (165, 92), (192, 76), MIST)
    arrow(sc, (110, 128), (84, 140), MIST)


def turned(sc, name, pos, scale, front, at, flip=False):
    """An enemy turned so its front (sprite direction, nose down = (0, 1)) points at `at`; flip: x-mirrored."""
    s = sc.ship(name, pos, scale)
    if flip:
        s.img = s.img.transpose(Image.FLIP_LEFT_RIGHT)
        s.parts = s.parts.transpose(Image.FLIP_LEFT_RIGHT)
        front = (-front[0], front[1])
    rot = math.degrees(math.atan2(at[1] - pos[1], at[0] - pos[0]) - math.atan2(front[1], front[0]))
    s.img = s.img.rotate(-rot, Image.NEAREST, expand=True)
    s.parts = s.parts.rotate(-rot, Image.NEAREST, expand=True)
    s.ox, s.oy = round(pos[0] - s.img.width / 2), round(pos[1] - s.img.height / 2)
    s.px = s.img.load()
    return s


def spin_arrow(sc, p, r, cw, col=MIST):
    """A curved arrow round p: clockwise or not."""
    a0, a1 = (200, 320) if cw else (340, 220)
    box = (p[0] - r, p[1] - r, p[0] + r, p[1] + r)
    sc.fd.arc(box, min(a0, a1), max(a0, a1), fill=a(col, 230), width=2)
    end = math.radians(a1)
    q = (p[0] + math.cos(end) * r, p[1] + math.sin(end) * r)
    tang = end + (math.pi / 2 if cw else -math.pi / 2)  # the way the arc runs at its end
    for side in (-1, 1):
        b = tang + math.pi + side * 0.6
        sc.fd.line([q, (q[0] + math.cos(b) * 8, q[1] + math.sin(b) * 8)], fill=a(col, 230), width=2)


def spinners(sc, t):
    p = me(sc, (150, 200), 0.8)
    c = (150, 80)
    turned(sc, "triskel", c, 0.7, (0, 1), off(c, 40, 30) if t == 1 else off(c, -30, 40))
    spin_arrow(sc, c, 52, t == 1)
    big(sc.md, 196 if t == 1 else 70, 22, "FAST" if t == 1 else "SLOW", MIST)
    for dx in (-30, 0, 32):  # its guns all fire at you, whatever way they point
        q = off(c, dx, 28)
        shot(sc, off(q, (p.pos[0] - q[0]) * 0.45, (p.pos[1] - q[1]) * 0.45), toward(q, p.pos))


def facing(sc, t):
    p = me(sc, (150, 200) if t == 1 else (245, 200), 0.8)
    aim = (150, 200)  # where they turned to; in panel 2 the ship has moved on and they turn slowly after it
    for name, pos, front, flip in (("rift", (70, 70), (0, 1), False), ("skew", (225, 65), (-1, 0), t == 2)):
        s = turned(sc, name, pos, 0.55, front, aim, flip)
        dx, dy = aim[0] - pos[0], aim[1] - pos[1]
        for k in (0.45, 0.75):
            shot(sc, off(pos, dx * k, dy * k), toward(pos, aim))
    if t == 2:
        sc.ring(aim, 16, MIST, 150, 1)
        arrow(sc, (172, 200), (220, 200), CYAN)


def spines(sc, t):
    p = me(sc, (150, 205), 0.8)
    s = sc.ship("urchin", (150, 75), 0.9)
    low = ["spine_%d" % i for i in (1, 0, 11)]
    if t == 1:
        for n in low:
            q = max(cells(s, "urchin", n), key=lambda c: math.dist(c, s.pos))
            sc.dot(q, 5, SHOT, 120)
            sc.dot(q, 2, WHITE)
    else:
        for n, move in zip(low, ((-28, 45), (0, 40), (28, 45))):
            tear(sc, s, "urchin", [n], move)
        target(sc, s.pos, 12)


def launcher(sc, t):
    p = me(sc, (150, 205), 0.8)
    s = sc.ship("hive", (95, 75), 1.0)
    out = cells(s, "hive", "wasp_0")
    if t == 1:
        for q in out:
            s.px[q[0] - s.ox, q[1] - s.oy] = (0, 0, 0, 0)
        for q, rot in (((190, 95), 20), ((225, 60), -10)):
            sc.ship("hive/wasp", q, 1.0, rot=rot)
        shot(sc, (180, 140), toward((190, 95), p.pos))
        arrow(sc, (138, 98), (168, 97), MIST)
    else:
        q = centre(s, "hive", "wasp_0")
        holes(sc, s, [(q[0] - s.pos[0], q[1] - s.pos[1])], 17)
        sc.dot(q, 24, ORANGE, 90)
        sc.dot(q, 11, WHITE, 230)
        bits(sc, q, 24, 46)
        tracer(sc, (p.pos[0], p.pos[1] - 30), (q[0], q[1] + 22), YELLOW)


def maw_ship(sc, pos, open_):
    s = sc.ship("maw", pos, 1.0)
    for side in (-1, 1):
        j = Ship("maw/jaw", pos, 1.0)
        rot = 28 if open_ else 0
        im = j.img if side < 0 else j.img.transpose(Image.FLIP_LEFT_RIGHT)
        hinge = (33, 16) if side < 0 else (26, 16)
        w = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
        w.paste(im, (130 - hinge[0], 130 - hinge[1]))
        j.img = w.rotate(rot * side, Image.NEAREST)
        j.px = j.img.load()
        j.ox, j.oy = pos[0] + 22 * side - 130, pos[1] - 27 - 130
        sc.ships.insert(0, j)
    return s


def jaws(sc, t):
    maw_ship(sc, (150, 65), t == 2)
    if t == 1:
        me(sc, (150, 205), 0.8)
        sc.glow_line((150, 122), (150, 178), ORANGE, 1, 255)
    else:
        me(sc, (245, 205), 0.8)
        for w, col, k in ((20, RED, 70), (12, ORANGE, 150), (5, WHITE, 255)):
            sc.fd.line([(150, 67), (150, PH)], fill=a(col, k), width=w)
        sc.dot((150, 66), 9, WHITE)
        arrow(sc, (172, 205), (208, 205), CYAN)


def chain(sc, t):
    p = me(sc, (90, 205), 0.7)
    at = [(225, 100), (228, 72), (212, 47), (184, 36), (154, 40), (126, 50), (98, 58)]
    for i in reversed(range(7)):
        kind = ["serpent", "serpent/gun", "serpent/plate", "serpent/tank", "serpent/gun", "serpent/plate", "serpent/tail"][i]
        q, ahead = at[i], at[i - 1] if i else (215, 130)
        if t == 2 and i == 3:
            continue
        if t == 2 and i > 3:
            q = [(100, 140), (118, 116), (140, 98)][i - 4]
            ahead = [p.pos, (100, 140), (118, 116)][i - 4]
        sc.ship(kind, q, 0.85, rot=90 - math.degrees(math.atan2(ahead[1] - q[1], ahead[0] - q[0])))
    if t == 1:
        target(sc, at[3], 13)
    else:
        sc.dot(at[3], 20, ORANGE, 90)
        sc.dot(at[3], 9, WHITE, 230)
        bits(sc, at[3], 22, 40)
        target(sc, p.pos, 32, RED)


def warning(sc, t):
    p = me(sc, (150, 205), 0.8)
    s = sc.ship("rift", (150, 75), 1.0)
    for x, y in json.load(open(os.path.join(REPO, "enemies", "rift", "rift.json"), encoding="utf-8"))["guns"]:
        q = (s.ox + x, s.oy + y)
        if t == 1:
            sc.dot(q, 7, SHOT, 130)
            sc.dot(q, 2.5, WHITE)
        else:
            shot(sc, off(q, 0, 45), toward(q, off(q, 0, 50)))


def drill(sc, t):
    if t == 1:
        me(sc, (90, 200), 0.8)
        sc.ship("lancer", (180, 62), 0.9)
        for x in (160, 200):
            for y in range(116, 226, 12):
                sc.glow_line((x, y), (x, y + 6), SHOT, 1, 230)
        for y in (130, 160, 190):
            sc.fd.line([(172, y), (180, y + 9), (188, y)], fill=a(SHOT, 230), width=2)
        arrow(sc, (130, 205), (112, 205), CYAN)
    else:
        me(sc, (90, 90), 0.8)
        s = sc.ship("lancer", (190, 165), 0.9)
        for k in range(5):
            sc.glow_line((178 + k * 6, 20 + k % 2 * 14), (178 + k * 6, 100 - k % 2 * 10), ORANGE, 1, 90)
        target(sc, (190, 122), 11)


def fading(sc, t):
    p = me(sc, (150, 205), 0.8)
    if t == 1:
        ghost(sc, "wraith", (85, 70), 1.0, 45)
        s = sc.ship("wraith", (215, 75), 1.0)
        arrow(sc, (130, 72), (152, 72), MIST)
        for x in (208, 222):
            shot(sc, (x - 12, 140), toward((x, 110), p.pos))
    else:
        s = sc.ship("wraith", (150, 75), 1.0)
        was = s.img.copy().load()
        holes(sc, s, [(-34, -6), (-24, 2), (30, -8), (6, 30)], 5)
        for y in range(s.img.height):
            for x in range(s.img.width):
                if s.px[x, y][3] and s.px[x, y] == was[x, y]:
                    s.px[x, y] = s.px[x, y][:3] + (45,)
        tracer(sc, (145, 175), (122, 88), YELLOW)


def bending(sc, t):
    c = (90, 80)
    for r, k in ((62, 150), (84, 90)):
        sc.ring(c, r, PURPLE, k)
    if t == 1:
        sc.ship("rift", (235, 60), 0.55)
        me(sc, (225, 205), 0.8)
        for x0 in (218, 225, 232):
            pts = [(x0 + (118 - x0) * (k / 14) ** 2.2, 175 - 85 * math.sin(k / 14 * math.pi / 2)) for k in range(15)]
            for q, r in zip(pts[::2], pts[1::2]):
                sc.glow_line(q, r, YELLOW, 1, 230)
        for y in range(96, 172, 12):
            sc.glow_line((230, y), (231, y + 5), MIST, 1, 90)
    else:
        me(sc, (90, 200), 0.8)
        arrow(sc, (130, 205), (118, 178), PURPLE)
        for w, col, k in ((7, CYAN, 90), (3, WHITE, 255)):
            sc.fd.line([(90, 172), (90, 90)], fill=a(col, k), width=w)
    sc.ship("lodestone", c, 0.9)
    if t == 2:
        sc.sparks((90, 88), 14, ORANGE)


def mirrors(sc, t):
    if t == 1:
        me(sc, (150, 205), 0.8)
        sc.ship("facet", (150, 72), 1.0)
        for p, q, r in (((128, 178), (124, 88), (24, 112)), ((172, 178), (176, 88), (276, 112))):
            tracer(sc, p, q, YELLOW)
            sc.glow_line(q, r, WHITE, 1, 230)
            arrow(sc, (q[0] + (r[0] - q[0]) * .8, q[1] + (r[1] - q[1]) * .8), r, WHITE)
    else:
        me(sc, (245, 200), 0.8)
        turned(sc, "facet", (110, 75), 1.0, (0, 1), (60, 230))
        tracer(sc, (232, 172), (132, 74), YELLOW)
        target(sc, (118, 58), 12)


def wire(sc, t):
    def spark(p, q, on=True):
        n = 16
        pts = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n + (sc.rng.uniform(-3, 3) if 0 < k < n else 0)) for k in range(n + 1)]
        for w, col, k in ((8, PURPLE, 70), (4, hexc(VIOLET), 190), (1, WHITE, 255)):
            sc.fd.line(pts, fill=a(col, k), width=w)

    def twin(pos, right=False, rot=0):
        s = sc.ship("gemini", pos, 0.9)
        if right:
            s.img = s.img.transpose(Image.FLIP_LEFT_RIGHT)
        s.img = s.img.rotate(rot, Image.NEAREST)
        s.px = s.img.load()
        return s
    if t == 1:
        me(sc, (262, 195), 0.7)
        twin((50, 85))
        twin((205, 85), True)
        spark((65, 85), (190, 85))
        for x in (90, 128, 166):
            arrow(sc, (x, 102), (x, 128), MIST)
        arrow(sc, (215, 195), (236, 195), CYAN)
    else:
        me(sc, (70, 205), 0.7)
        q = (60, 70)
        sc.dot(q, 24, ORANGE, 90)
        sc.dot(q, 11, WHITE, 230)
        bits(sc, q, 26, 42)
        twin((215, 90), True)
        spark((200, 90), (142, 132))
        target(sc, (222, 90), 13)


def pinned(sc, name, at, k, rot=0, mirror=False):
    """A body of a boss at scale k, its pivot at `at`, turned rot degrees round it."""
    s = Ship(name, (0, 0), k)
    folder, _, own = name.partition("/")
    d = json.load(open(os.path.join(REPO, "enemies", folder, (own or folder) + ".json"), encoding="utf-8"))
    w, h = (v / k for v in s.img.size)
    px, py = d.get("pivot", [w / 2, h / 2])
    im = s.img.transpose(Image.FLIP_LEFT_RIGHT) if mirror else s.img
    px = w - px if mirror else px
    r = int(math.hypot(max(abs(px), abs(w - px)), max(abs(py), abs(h - py))) * k) + 4
    big_ = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    big_.paste(im, (round(r - px * k), round(r - py * k)))
    s.img = big_.rotate(-rot, Image.NEAREST)
    s.px = s.img.load()
    s.ox, s.oy = round(at[0] - r), round(at[1] - r)
    s.pos = at
    sc.ships.append(s)
    return s


def cyclone_ship(sc, c, k, front, rear, open_, without=None):
    """The Cyclone at c, its rotors turned to front and rear (degrees); open_: its shutters aside; without: a blade that is away."""
    limb = lambda name, at, rot, mirror=False: pinned(sc, "cyclone/" + name, at, k, rot, mirror)
    for i in range(3):
        limb("rear", c, rear + 120 * i, True)
    for i in range(3):
        if i != without:
            limb("blade", c, front + 120 * i)
    limb("eye", c, 0)
    for side in (-1, 1):
        limb("shutter", off(c, side * 28 * k * open_, 0), 0, side > 0)
    sc.ship("cyclone", c, k)


def rotor(sc, t):
    c = (150, 82)
    if t == 1:
        cyclone_ship(sc, c, 0.42, 5, 60, 0)
        spin_arrow(sc, c, 80, True, CYAN)
        me(sc, (198, 205), 0.7)
        tracer(sc, (198, 180), (198, 126), YELLOW)
        big(sc.md, 222, 150, "SLOWER", YELLOW)
    else:
        cyclone_ship(sc, c, 0.42, 22, 98, 1)
        me(sc, (150, 205), 0.7)
        tracer(sc, (150, 180), (150, 92), YELLOW)
        target(sc, c, 16)


def thrown_blade(sc, t):
    c, m, r = (150, 62), (150, 118), (118, 78)
    cyclone_ship(sc, c, 0.3, 60, 10, 0, without=None if t == 1 else 1)
    for i in range(0, 60, 2):
        p, q = ((m[0] + math.cos(v / 60 * math.tau) * r[0], m[1] + math.sin(v / 60 * math.tau) * r[1]) for v in (i, i + 1))
        sc.glow_line(p, q, SHOT, 1, 220 if t == 1 else 110)
    me(sc, (150, 158), 0.6)
    if t == 2:
        s = sc.ship("cyclone/blade", (264, 112), 0.3)
        arrow(sc, (284, 95), (282, 135), SHOT)


def vertigo_ship(sc, c, k, turn, step, without=()):
    """The Vertigo at c: its lowest floor turned to turn (degrees), each next one step further. without: corners (floor, third) that are gone."""
    pinned(sc, "vertigo", c, k)
    for side in (-1, 1):
        pinned(sc, "vertigo/side", off(c, side * 246 * k, -50 * k), k, side * -25, side > 0)
    for f in range(5):
        for i in range(3):
            if (f, i) not in without:
                pinned(sc, "vertigo/floor_%d" % f, c, k, turn + step * f + 120 * i)
    pinned(sc, "vertigo/core", c, k, turn + step * 5)


def beam_line(sc, p, ang, length=400, col=CYAN):
    q = off(p, math.cos(math.radians(ang)) * length, math.sin(math.radians(ang)) * length)
    for w, a_ in ((9, 60), (5, 130)):
        sc.glow_line(p, q, col, w, a_)
    sc.glow_line(p, q, WHITE, 2, 255)


def line_up(sc, t):
    c, k = (150, 78), 0.45
    if t == 1:
        vertigo_ship(sc, c, k, 20, 12)
        for i in range(3):
            for n in range(1, 5):
                ang = math.radians(110 + 120 * i - n * 11)
                q = off(c, math.cos(ang) * (84 + n * 17), math.sin(ang) * (84 + n * 17))
                if q[1] > 10:
                    sc.dot(q, 2.5, SHOT)
        me(sc, (215, 205), 0.7)
        spin_arrow(sc, c, 92, True, CYAN)
    else:
        vertigo_ship(sc, c, k, 60, 0)
        for a_ in (30, 150):
            beam_line(sc, off(c, math.cos(math.radians(a_)) * 80, math.sin(math.radians(a_)) * 80), a_)
        me(sc, (150, 205), 0.7)
        tracer(sc, (150, 180), (150, 96), YELLOW)
        target(sc, (150, 84), 13)


def loose(sc, t):
    c, k = (150, 70), 0.45
    vertigo_ship(sc, c, k, 0, 12, () if t == 1 else ((0, 0), (1, 0)))
    me(sc, (150, 210), 0.7)
    if t == 1:
        tracer(sc, (150, 184), (150, 148), YELLOW)
        target(sc, (150, 132), 14)
    else:
        for f, at, rot in ((0, (60, 150), 50), (1, (232, 140), -60)):
            pinned(sc, "vertigo/floor_%d" % f, at, k, rot)
        bits(sc, (150, 125), 20, 34)
        spin_arrow(sc, c, 88, True, SHOT)
        big(sc.md, 116, 160, "FASTER", SHOT)


def solstice_ship(sc, c, k, turn, there=range(8), front=True, star=None):
    """The Solstice at c, its ring turned to turn (degrees). star: where its star is, if it has left."""
    pinned(sc, "solstice", c, k)
    for i in there:
        pinned(sc, "solstice/block", c, k, turn + 45 * i)
    for name in ("spear_left", "spear_right", "spear_back") + (("spear_front",) if front else ()):
        pinned(sc, "solstice/" + name, c, k)
    for r, col, a_ in ((62, ORANGE, 60), (52, ORANGE, 255), (42, YELLOW, 255), (26, WHITE, 255)):
        sc.dot(star or c, r * k, col, a_)


def shaft(sc, c, k, a0, a1):
    p = [(c[0] + math.cos(math.radians(q)) * r, c[1] + math.sin(math.radians(q)) * r) for q, r in ((a0, 90 * k), (a1, 90 * k), (a1, 400), (a0, 400))]
    sc.fd.polygon(p, fill=a(ORANGE, 90))
    for u, v in ((p[0], p[3]), (p[1], p[2])):
        sc.fd.line([u, v], fill=a(YELLOW, 200), width=1)


def shade(sc, t):
    c, k = (150, 80), 0.42
    if t == 1:
        solstice_ship(sc, c, k, 8)
        for i in range(8):
            q = 90 + 8 + 22.5 + 45 * i
            shaft(sc, c, k, q - 4.4, q + 4.4)
        me(sc, (140, 205), 0.7)
        spin_arrow(sc, c, 74, True, YELLOW)
    else:
        solstice_ship(sc, c, k, 8, (2, 3, 4, 5, 6))
        for a0, a1 in ((14, 76), (104, 162)):
            shaft(sc, c, k, a0, a1)
        me(sc, (150, 205), 0.7)
        tracer(sc, (150, 180), (150, 160), YELLOW)


def break_out(sc, t):
    c, k = (150, 72), 0.42
    if t == 1:
        solstice_ship(sc, c, k, 8, (3, 4, 5), False)
        me(sc, (170, 205), 0.7)
        tracer(sc, (170, 180), (170, 112), YELLOW)
        for q in (45, 75, 105, 135):
            sc.ring((c[0] + math.cos(math.radians(q)) * 82 * k, c[1] + math.sin(math.radians(q)) * 82 * k), 6, YELLOW, 255, 1)
    else:
        solstice_ship(sc, c, k, 8, (3, 4, 5), False, (75, 165))
        for i in range(4):
            sc.dot((132 - i * 17, 100 + i * 17), 9 - i, ORANGE, 120)
        bits(sc, (128, 104), 24, 40, ORANGE)
        me(sc, (225, 205), 0.7)


STONES_AT = ((-84, 4, 6), (-162, -10, 12), (-236, -30, 18), (-302, -56, 25))  # as in amethyst.gd


def amethyst_ship(sc, c, k, left=range(4), right=range(4)):
    pinned(sc, "amethyst", c, k)
    for i, (x, y, turn) in enumerate(STONES_AT):
        for s, there in ((1, left), (-1, right)):
            if i in there:
                pinned(sc, "amethyst/stone_%d" % i, (c[0] + s * x * k, c[1] + y * k), k, s * turn, s < 0)
    pinned(sc, "amethyst/great", (c[0], c[1] + 22 * k), k)


def feeding(sc, t):
    c, k = (150, 66), 0.4
    if t == 1:
        amethyst_ship(sc, c, k)
        for s in (-1, 1):
            for i, (x, y, turn) in enumerate(STONES_AT[:3]):
                sc.ring((c[0] + s * x * k, c[1] + (y + 20) * k), 24 - i * 4, VIOLET, 200, 1)
        sc.ring((c[0], c[1] + 44 * k), 42, VIOLET, 200, 1)
        me(sc, (28, 205), 0.7)
        tracer(sc, (28, 180), (28, 90), YELLOW)
    else:
        amethyst_ship(sc, c, k, range(3))
        x, y, turn = STONES_AT[3]
        bits(sc, (c[0] + x * k, c[1] + 50), 18, 26, VIOLET)
        me(sc, (55, 205), 0.7)
        tracer(sc, (55, 180), (55, 100), YELLOW)
        for i, (x, y, turn) in enumerate(STONES_AT[:2]):
            sc.ring((c[0] + x * k, c[1] + (y + 20) * k), 24 - i * 4, VIOLET, 200, 1)


def light_star(sc, t):
    mid, r = (150, 120), 88
    p = [(mid[0] + math.cos(math.radians(100 + 60 * i)) * r, mid[1] + math.sin(math.radians(100 + 60 * i)) * r) for i in range(6)]
    for i in range(6 if t == 1 else 2):
        u, v = p[i], p[(i + 2) % 6]
        beam_line(sc, u, math.degrees(math.atan2(v[1] - u[1], v[0] - u[0])), math.dist(u, v), VIOLET)
    for i in range(6):
        pinned(sc, "amethyst/stone_%d" % (i % 3), p[i], 0.36, 100 + 60 * i + 90)
    if t == 1:
        me(sc, mid, 0.6)
        spin_arrow(sc, mid, 104, True, YELLOW)
    else:
        me(sc, (150, 128), 0.6)
        tracer(sc, (170, 140), (222, 168), YELLOW)


SILOS_AT = ((-84, 62), (-128, 42), (-172, 22), (-216, 2), (-100, 14), (-146, -8), (-194, -28), (-240, -48))  # as in nightfall.gd


def nightfall_ship(sc, c, k, left=(), right=(), spread=0, turn=0):
    """Its silos left and right that are open; its wings that far off and turned by turn degrees."""
    for s in (-1, 1):
        at = (c[0] + s * spread, c[1] + spread * .6)
        pinned(sc, "nightfall/wing", at, k, s * turn, s > 0)
        for i in left if s < 0 else right:
            x, y = SILOS_AT[i]
            pinned(sc, "nightfall/silo", (at[0] - s * x * k, at[1] + y * k), k, -s * 24.7, s > 0)
    pinned(sc, "nightfall", c, k)


def silos(sc, t):
    c, k = (150, 72), 0.44
    if t == 1:
        nightfall_ship(sc, c, k)
        me(sc, (205, 205), 0.7)
        tracer(sc, (205, 180), (205, 94), YELLOW)
        tracer(sc, (205, 94), (245, 160), YELLOW)
    else:
        nightfall_ship(sc, c, k, (4, 5, 6, 7), (4, 5))
        me(sc, (214, 205), 0.7)
        tracer(sc, (214, 180), (214, 74), YELLOW)
        for x, y, q in ((110, 128, -20), (84, 140, -45), (60, 118, -30)):
            pinned(sc, "nightfall/missile", (x, y), 0.8, q)


def drops_wings(sc, t):
    if t == 1:
        nightfall_ship(sc, (150, 66), 0.42, spread=26, turn=14)
        for s in (-1, 1):
            for i in range(4):
                bits(sc, (150 + s * 38, 30 + i * 22), 6, 9, ORANGE)
        me(sc, (150, 210), 0.7)
    else:
        for x in (118, 182):
            for y in range(0, 230, 12):
                sc.dot((x, y), 1, SHOT, 200)
        pinned(sc, "nightfall", (150, 80), 0.6)
        for x, y in ((228, 120), (240, 160)):
            sc.ring((x, y), 16, SHOT, 220, 1)
        me(sc, (235, 205), 0.7)
        tracer(sc, (226, 182), (176, 100), YELLOW)


def gordian_ship(sc, c, k, without=(), cars=range(12)):
    for i in (*range(1, 14, 2), *range(0, 14, 2)):
        if i not in without:
            pinned(sc, "gordian/band_%d" % i, c, k)
    pinned(sc, "gordian", c, k)
    for n in cars:
        s = BAND.long * (n + .5) / 12
        if BAND.high(s) > .5:
            x, y = BAND.at(s)
            pinned(sc, "gordian/car", (c[0] + x * k, c[1] + y * k), k, math.degrees(BAND.heading(s)))


def cut_band(sc, t):
    c, k = (150, 84), 0.42
    if t == 1:
        gordian_ship(sc, c, k)
        sc.ring((c[0], c[1] + 80 * k), 30, SHOT, 220, 1)
        me(sc, (85, 208), 0.7)
        tracer(sc, (85, 184), (85, 134), YELLOW)
    else:
        gordian_ship(sc, c, k, (4,), (0, 1, 2, 5, 6, 7, 8, 9, 10, 11))
        bits(sc, (88, 122), 16, 22, ORANGE)
        for x, y, q in ((70, 158, 130), (44, 140, 200)):
            pinned(sc, "gordian/car", (x, y), k, q)
        me(sc, (150, 214), 0.7)
        tracer(sc, (150, 190), (150, 136), YELLOW)


def net_of_light(sc, t):
    c, k = (150, 62), 0.36
    gordian_ship(sc, c, k, () if t == 1 else (3, 4, 5))
    out = ((-296, 12, 141), (-106, 94, 144), (0, 148, 135), (0, 148, 45), (106, 94, 36), (296, 12, 39))
    for x, y, q in out if t == 1 else out[2:]:
        beam_line(sc, (c[0] + x * k, c[1] + y * k), q, 400, SHOT)
    me(sc, (150, 190) if t == 1 else (46, 140), 0.6)


def shield(sc, kind, at, k, rot=0.0):
    pinned(sc, "phalanx/" + kind, at, k, rot)


def shield_ring(sc, c, k, r, lost=()):
    for n in range(1, 12):
        if n not in lost:
            a = n * 30 + 100
            q = math.radians(a)
            shield(sc, "gun" if n % 3 == 0 else "wall", (c[0] + math.cos(q) * r, c[1] + math.sin(q) * r), k, a + 90)


def closing_ring(sc, t):
    c = (150, 126)
    if t == 1:
        shield_ring(sc, c, 0.62, 88)
        me(sc, c, 0.6)
        arrow(sc, (c[0] + math.cos(math.radians(100)) * 45, c[1] + 45), (c[0] + math.cos(math.radians(100)) * 100, c[1] + 100), CYAN)
    else:
        shield_ring(sc, c, 0.62, 76, (4, 5, 8))
        me(sc, c, 0.6)
        bits(sc, (c[0] - 66, c[1] - 38), 14, 22, ORANGE)
        for a in (235, 340):
            q = math.radians(a)
            arrow(sc, (c[0] + math.cos(q) * 40, c[1] + math.sin(q) * 40), (c[0] + math.cos(q) * 98, c[1] + math.sin(q) * 98), CYAN)


def locked_bomb(sc, t):
    k = 0.85
    for row, n in ((0, 5), (1, 4)):
        for i in range(n):
            at = (150 + (i - (n - 1) / 2) * 59 * k, 64 + row * 51 * k)
            mid = row == 0 and i == 2
            if t == 1 or row == 0 and i in (0, 4) or row == 1 and i in (0, 3):
                shield(sc, "bomb" if mid else "wall", at, k)
    if t == 1:
        sc.ring((150, 64), 26, SHOT, 220, 1)
        me(sc, (150, 208), 0.8)
        tracer(sc, (150, 182), (150, 134), YELLOW)
    else:
        for r, a in ((56, 60), (38, 110), (20, 220)):
            sc.dot((150, 70), r, ORANGE if r > 20 else WHITE, a)
        bits(sc, (150, 76), 40, 60, ORANGE)
        me(sc, (150, 208), 0.8)


def link(sc, p, q):
    sc.fd.line([p, q], fill=a(GREEN, 120), width=5)
    sc.fd.line([p, q], fill=a(GREEN, 230), width=1)


def steering_masts(sc, t):
    c = (150, 66)
    pinned(sc, "phalanx", c, 0.72)
    m = (c[0] - 57, c[1] + 33)
    away = ((64, 160, 40), (104, 178, -30)) if t == 2 else ((64, 146, 0), (107, 146, 0))
    if t == 1:
        for x, y, _ in away:
            link(sc, m, (x, y - 14))
    for x, y, q in away:
        shield(sc, "wall", (x, y), 0.72, q)
    for x in (193, 236):
        link(sc, (c[0] + 57, c[1] + 33), (x, 132))
        shield(sc, "wall", (x, 146), 0.72)
    if t == 1:
        sc.ring(m, 13, SHOT, 220, 1)
    else:
        sc.dot(m, 13, ORANGE, 150)
        bits(sc, m, 10, 20, ORANGE)
        for x, y, _ in away:
            arrow(sc, (x, y + 24), (x - 6, y + 48), ORANGE)


ZENITH_ARMS = {"triple": [(516, -10.5), (516, 10.5)], "runway": [(524, -14), (524, 0), (524, 14)], "stone": [(516, -16), (516, -5.5), (516, 5.5), (516, 16)]}


def zenith_disc(sc, k, turn, kinds, lost=()):
    """The front of the disc; kinds: what stands on its sides, the one at `turn` degrees first. lost: (side, weapon)."""
    c = (150, 100 - 640 * k)
    at = lambda r, q: (c[0] - math.sin(math.radians(q)) * r * k, c[1] + math.cos(math.radians(q)) * r * k)
    for n in range(len(kinds)):
        pinned(sc, "zenith/city", at(412, turn + 45 * n), k, turn + 45 * n)
    for n in range(len(kinds)):
        for j in (-1, 0, 1):
            q = turn + 45 * n + 15 * j
            pinned(sc, "zenith/deck_1" if j == 0 else "zenith/deck_0", at(545, q), k, q, j < 0)
    for n, kind in enumerate(kinds):
        for i, (r, d) in enumerate(ZENITH_ARMS[kind]):
            q = turn + 45 * n + d
            if (n, i) in lost:
                for x, y, w in ((0, 0, 40), (9, 7, 26), (-10, 4, 24), (2, -10, 24)):
                    x, y = off(at(r, q), x * k * 2, y * k * 2)
                    sc.md.ellipse((x - w * k, y - w * k * .8, x + w * k, y + w * k * .8), fill=INK)
                bits(sc, at(r, q), 6, 14, ORANGE)
            else:
                pinned(sc, "zenith/" + kind, at(r, q), k, q)
    return at


def turning_sides(sc, t):
    k = 0.5
    at = zenith_disc(sc, k, -28 if t == 1 else -45, ("stone", "triple", "runway"), ((1, 0),))
    if t == 1:
        me(sc, (150, 205), 0.7)
        for q in (16, -4):
            arrow(sc, at(690, q), at(690, q - 12), CYAN)
    else:
        x = at(516, 10.5)[0]
        me(sc, (x, 205), 0.7)
        tracer(sc, (x, 182), (x, 104), YELLOW)


def loading(sc, t):
    k = 0.8
    at = zenith_disc(sc, k, 0, ("triple",), ((0, 0),) if t == 2 else ())
    tips = [at(516 + 134, 10.5 * s) for s in ((-1,) if t == 1 else ())]
    for x, y in tips:
        for d in (-18, 0, 18):
            sc.dot((x + d, y - 2), 6, ORANGE, 150)
            sc.dot((x + d, y - 2), 3, WHITE, 230)
    if t == 1:
        me(sc, (at(516, -10.5)[0], 208), 0.7)
        tracer(sc, (at(516, -10.5)[0], 184), (at(516, -10.5)[0], 122), YELLOW)
    else:
        x, y = at(516, -10.5)
        for r, a_ in ((40, 70), (26, 120), (13, 230)):
            sc.dot((x, max(y, 14)), r, ORANGE if r > 13 else WHITE, a_)
        me(sc, (at(516, -10.5)[0], 208), 0.7)


def spirals(sc, t):
    c, k = (150, 96), 0.5
    pinned(sc, "zenith", c, k, 12)
    gone = () if t == 1 else (1, 2)
    for i in range(8):
        for n in range(5):
            q = math.radians(12 + 22.5 + 45 * i - 11 * n)
            r = 126 * k + 6 + n * 26
            p = (c[0] + math.cos(q) * r, c[1] + math.sin(q) * r)
            if i not in gone and 4 < p[0] < 296 and 4 < p[1] < 226:
                shot(sc, p, math.degrees(q), SHOT, 6)
    for i in gone:
        q = math.radians(12 + 22.5 + 45 * i)
        p = (c[0] + math.cos(q) * 52, c[1] + math.sin(q) * 52)
        sc.dot(p, 9, ORANGE, 150)
        bits(sc, p, 8, 14, ORANGE)
    me(sc, (150, 208) if t == 1 else (176, 200), 0.6)


def cells_free(sc, t):
    p = me(sc, (150, 205), 0.8)
    if t == 1:
        s = sc.ship("colony", (150, 75), 1.0)
        for d in (22, 25, 28):
            ang = math.radians(78)
            holes(sc, s, [(math.cos(ang) * d + o, math.sin(ang) * d) for o in (-4, 0, 4)], 3)
        tracer(sc, (152, 176), (155, 104), YELLOW, False)
        target(sc, (150, 75), 11, RED)
    else:
        s = sc.ship("colony", (150, 75), 1.0)
        for i, move in ((0, (52, 20)), (1, (10, 28)), (2, (-52, 24)), (3, (-62, -8)), (4, (-16, -14)), (5, (50, -12))):
            tear(sc, s, "colony", ["cell_%d" % i, "nucleus_%d" % i, "shell_%d" % i], move)
        holes(sc, s, [(0, 0)], 20)
        sc.dot((150, 75), 18, ORANGE, 90)
        sc.dot((150, 75), 8, WHITE, 230)
        bits(sc, (150, 75), 18, 34)
        for q in ((95, 140), (205, 140)):
            shot(sc, q, toward(q, p.pos))


# --- the alternate bosses -------------------------------------------------------------------------
def all_of(sc, boss, names, c, k, rot=0):
    for n in names:
        pinned(sc, boss + "/" + n if n else boss, c, k, rot)


def lane(sc, p, q, half, col=SHOT):
    """A marked lane from p to q."""
    dx, dy = heading(toward(p, q))
    s = (-dy * half, dx * half)
    ps = [(p[0] + s[0], p[1] + s[1]), (q[0] + s[0], q[1] + s[1]), (q[0] - s[0], q[1] - s[1]), (p[0] - s[0], p[1] - s[1])]
    sc.fd.polygon(ps, fill=a(col, 45))
    for u, v in ((ps[0], ps[1]), (ps[3], ps[2])):
        sc.fd.line([u, v], fill=a(col, 220), width=1)


def torpedoes(sc, t):
    c, k = (150, 62), 0.42
    all_of(sc, "trident", ("hull_l", "hull_r", "", "lid"), c, k)
    me(sc, (150, 200) if t == 1 else (238, 196), 0.7)
    runs = [[(86, 100), (70, 125), (84, 158), (108, 180)], [(214, 100), (226, 126), (214, 156), (192, 180)]]
    for r in runs:
        n = 0
        for p, q in zip(r, r[1:]):
            for i in range(9):
                f = i / 9
                x, y = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
                n += 1
                if t == 1 and n < 20 or t == 2:
                    sc.dot((x + sc.rng.uniform(-2, 2), y + sc.rng.uniform(-2, 2)), 1.6, MIST, 60 + n * 5)
        if t == 1:
            sc.dot((r[2][0], r[2][1]), 3, SHOT)
            sc.ring(r[2], 7, SHOT)
        else:
            sc.ring(r[3], 27, MIST, 230, 2)
            bits(sc, r[3], 34, 26)
            sc.dot(r[3], 11, WHITE, 150)


def loose_hull(sc, t):
    c, k = (150, 62), 0.42
    if t == 1:
        all_of(sc, "trident", ("hull_l", "hull_r", "", "lid"), c, k)
        me(sc, (108, 200), 0.7)
        tracer(sc, (108, 175), (108, 78), YELLOW)
        target(sc, (108, 66), 12)
    else:
        all_of(sc, "trident", ("hull_r", "", "lid"), (c[0] + 30, c[1]), k)
        pinned(sc, "trident/hull_l", (150, 70), k)
        lane(sc, (77, 112), (77, 215), 17)
        me(sc, (130, 196), 0.7)
        arrow(sc, (77, 124), (77, 200))


def slug(sc, t):
    c, k = (150, 34), 0.42
    if t == 1:
        all_of(sc, "sunder", ("wing_l", "wing_r", "", "rail_l", "rail_r"), c, k)
        lane(sc, (150, 98), (150, 215), 11)
        for i in range(7):
            sc.dot((150, 26 + i * 8), 2.2, SHOT)
        me(sc, (205, 188), 0.7)
        arrow(sc, (164, 188), (184, 188))
    else:
        all_of(sc, "sunder", ("wing_l", "wing_r", "", "rail_r"), c, k)
        q = (75, 215)
        for i in range(44):
            f = i / 43
            x, y = 150 + (q[0] - 150) * f, 100 + (q[1] - 100) * f
            sc.dot((x, y), sc.rng.uniform(7, 11), (24, 18, 18), 255, sc.md)
            sc.dot((x + sc.rng.uniform(-6, 6), y + sc.rng.uniform(-4, 4)), 1.5, ORANGE)
        sc.glow_line((150, 98), q, WHITE, 2, 230)
        me(sc, (165, 192), 0.7)
        target(sc, (138, 72), 12)


def lightning_gap(sc, t):
    c, k = (150, 62), 0.46
    cells = ["cell_out_l", "cell_out_r", "cell_in_l", "cell_in_r", "cell_mid"]
    coils = [("coil_out_l", -186), ("coil_in_l", -72), ("coil_in_r", 72), ("coil_out_r", 186)]
    if t == 1:
        all_of(sc, "thunderhead", [""] + cells + [n for n, _ in coils], c, k)
        for n, x in coils:
            if n != "coil_in_r":
                p = (c[0] + x * k, c[1] + 42)
                while p[1] < 215:
                    q = (c[0] + x * k + sc.rng.uniform(-7, 7), p[1] + 9)
                    sc.glow_line(p, q, CYAN, 4, 130)
                    sc.glow_line(p, q, WHITE, 1, 255)
                    p = q
        me(sc, (183, 190), 0.7)
    else:
        all_of(sc, "thunderhead", ["", "cell_out_r", "cell_in_r", "cell_mid"] + [n for n, _ in coils if n != "coil_out_l"], (150, 74), k * 0.86)
        for p in ((74, 62), (112, 58)):
            sc.fireball(p, 20)
        bits(sc, (92, 66), 26, 40)
        me(sc, (92, 196), 0.7)
        tracer(sc, (92, 170), (92, 92), YELLOW)
        arrow(sc, (250, 118), (250, 160), MIST)
        big(sc.md, 222, 166, "SINKS", MIST)


def sun_sails(sc, t):
    c, k = (150, 72), 0.42
    sails = ["sail_%d_%s" % (i, s) for i in range(3) for s in "lr"]
    if t == 1:
        all_of(sc, "helios", sails + [""], c, k)
        for w, a_ in ((26, 70), (16, 130), (8, 255)):
            sc.glow_line((150, 78), (222, 215), YELLOW if w < 20 else ORANGE, w, a_)
        me(sc, (120, 196), 0.7)
        arrow(sc, (196, 200), (160, 206), YELLOW)
    else:
        all_of(sc, "helios", [n for n in sails if n not in ("sail_0_l", "sail_1_l", "sail_2_l")] + [""], c, k)
        pinned(sc, "helios/sail_1_l", (118, 118), k, -24)
        bits(sc, (126, 74), 18, 22, ORANGE)
        for w, a_ in ((8, 70), (3, 255)):
            sc.glow_line((150, 78), (222, 215), YELLOW, w, a_)
        me(sc, (126, 200), 0.7)
        tracer(sc, (126, 175), (126, 84), YELLOW)
        target(sc, (126, 74), 9)


def flung_rocks(sc, t):
    c, k = (150, 74), 0.42
    if t == 1:
        all_of(sc, "orrery", ("", "inner_0", "inner_1", "outer_0", "outer_1", "outer_2"), c, k)
        sc.ring(c, 74, VIOLET, 90)
        for i, q in enumerate((200, 330, 20, 128)):
            rock(sc, off(c, math.cos(math.radians(q)) * 74, math.sin(math.radians(q)) * 74), 9, i)
        p = off(c, math.cos(math.radians(70)) * 74, math.sin(math.radians(70)) * 74)
        lane(sc, p, (215, 210), 9, VIOLET)
        rock(sc, p, 10, 7)
        arrow(sc, off(p, 6, 14), (203, 184))
        me(sc, (140, 200), 0.7)
        spin_arrow(sc, c, 90, True, VIOLET)
    else:
        all_of(sc, "orrery", ("", "inner_1", "outer_1", "outer_0"), c, k)
        pinned(sc, "orrery/outer_2", (192, 104), k, 25)
        me(sc, (150, 205), 0.7)
        for x in (190, 214):
            shot(sc, (x, 112), math.pi)
        tracer(sc, (150, 180), (150, 92), YELLOW)
        target(sc, c, 11)


def blades_back(sc, t):
    c, k = (150, 72), 0.42
    away = (2, 3, 4)
    all_of(sc, "splinter", ["blade_%d" % i for i in range(14) if i not in away] + [""], c, k)
    spots = ((70, 186), (150, 178), (232, 186))
    for i, p in zip((4, 3, 2), spots):
        s = c if i == 3 else (c[0] + (-14 if i == 4 else 14), c[1])
        if t == 1:  # on its lane
            end = (p[0], 215)
            s = off(s, 0, 30)
            lane(sc, s, end, 6)
            p = (s[0] + (end[0] - s[0]) * .75, s[1] + (end[1] - s[1]) * .75)
        d = json.load(open(os.path.join(REPO, "enemies/splinter/blade_%d.json" % i), encoding="utf-8"))
        g = [d["guns"][0][j] - d["pivot"][j] for j in (0, 1)]
        own = math.degrees(math.atan2(g[1], g[0]))
        way = math.degrees(math.atan2(p[1] - s[1], p[0] - s[0]))
        far = 96 * k
        u = (math.cos(math.radians(way)), math.sin(math.radians(way)))
        at = off(p, -u[0] * far, -u[1] * far)
        if t == 1 or i != 3:
            pinned(sc, "splinter/blade_%d" % i, at, k, way - own)
        if t == 2 and i != 3:
            arrow(sc, off(p, -u[0] * 50, -u[1] * 50), off(p, -u[0] * 78, -u[1] * 78), MIST)
    if t == 1:
        me(sc, (112, 200), 0.7)
    else:
        me(sc, (150, 200), 0.7)
        tracer(sc, (150, 175), (150, 84), YELLOW)
        target(sc, c, 12)
        bits(sc, (172, 150), 14, 14, ORANGE)


def in_the_dark(sc, t):
    c, k = (150, 74), 0.42
    gone = (2, 3) if t == 2 else ()
    all_of(sc, "black_sun", ["flare_%d" % i for i in range(8) if not (gone and i == 1)] + ["shell_%d" % i for i in range(12) if i not in gone]
           + ["cap_%d" % i for i in range(6) if i != 1 or not gone] + [""], c, k)
    lit = Image.new("L", (PW, PH), 30)
    d = ImageDraw.Draw(lit)
    p = (150, 200) if t == 1 else (196, 190)
    if t == 2:
        d.polygon([off(c, -8, 0), off(c, 8, 0), (216, 215), (84, 215)], fill=235)
        sc.fd.polygon([off(c, -8, 10), off(c, 8, 10), (216, 215), (84, 215)], fill=a(ORANGE, 46))
        d.ellipse((c[0] - 30, c[1] - 30, c[0] + 30, c[1] + 34), fill=235)
    d.ellipse((p[0] - 34, p[1] - 36, p[0] + 34, p[1] + 30), fill=230)
    lit = lit.filter(ImageFilter.GaussianBlur(5))
    ship = me(sc, p, 0.7)
    black = Image.new("RGBA", (PW, PH), (0, 0, 0, 255))
    sc.base.paste(Image.composite(sc.base, black, lit))
    for s in sc.ships:
        if s is ship:
            continue
        for y in range(s.img.height):
            for x in range(s.img.width):
                r, g, b, al = s.px[x, y]
                q = x + s.ox, y + s.oy
                if al and 0 <= q[0] < PW and 0 <= q[1] < PH:
                    f = lit.getpixel(q) / 255
                    s.px[x, y] = (int(r * f), int(g * f), int(b * f), al)
    if t == 1:
        for q in ((96, 150), (212, 146), (70, 190)):
            shot(sc, q, toward(q, p))
        tracer(sc, (150, 174), (150, 118), YELLOW)
        target(sc, (150, 106), 12)
    else:
        sc.dot(c, 10, YELLOW, 160)
        spin_arrow(sc, c, 60, True, ORANGE)


# --- between the stages, and the next time round ------------------------------------------------------------------------------
REWARD = open(os.path.join(REPO, "reward.gd"), encoding="utf-8").read()


def icon13(d, name, p, s):
    """A 13 x 13 icon out of pixui.gd, centred on p, s times its size."""
    pal = dict(zip("ktmwyorbcgPvp", (INK, STEEL, MIST, WHITE, YELLOW, ORANGE, RED, BLUE, CYAN, GREEN, PURPLE, hexc("e0b0ff"), hexc("5d275d"))))
    for y, row in enumerate(re.findall(r'"([^"]{13})"', re.search(r'"%s": \[([^]]*)' % name, SRC).group(1))):
        for x, ch in enumerate(row):
            if ch != ".":
                q = off(p, (x - 6.5) * s, (y - 6.5) * s)
                d.rectangle((q[0], q[1], q[0] + s - 1, q[1] + s - 1), fill=pal[ch])


def picture(sc, name, p, s):
    """The icon of a weapon as the cards have it (gen_icons.py), centred on p, s times its size."""
    im = gen_icons.render(name)
    im = im.resize((im.width * s, im.height * s), Image.NEAREST)
    sc.mid.alpha_composite(im, off(p, -im.width // 2, -im.height // 2))


def take_or_keep(sc, t):
    boxes = [((85, 75), "gamble", PURPLE, "RANDOM"), ((215, 75), "Flak", PURPLE, "NEW")] if t == 1 else \
        [((85, 75), "Flak", PURPLE, "NEW"), ((215, 75), "Rocket", YELLOW, "YOURS")]
    for (x, y), name, c, label in boxes:
        sc.md.rectangle((x - 38, y - 45, x + 38, y + 45), fill=INK, outline=c, width=2)
        picture(sc, name, (x, y - 8), 2)
        big(sc.md, x - big(ImageDraw.Draw(Image.new("RGBA", (1, 1))), 0, 0, label, c) / 2, y + 29, label, c)
    if t == 1:
        arrow(sc, (130, 75), (170, 75), WHITE)
    else:
        big(sc.md, 150 - big(ImageDraw.Draw(Image.new("RGBA", (1, 1))), 0, 0, "OR", MIST) / 2, 70, "OR", MIST)
    for y, row in enumerate(re.findall(r'"([kw.]{11})"', re.search(r"const POINTER := \[(.*?)\]", REWARD, re.S).group(1))):
        for x, ch in enumerate(row):  # the pointer on the card, as reward.gd draws it
            if ch != ".":
                q = (113 + x * 3, 110 + y * 3)
                sc.md.rectangle((*q, q[0] + 2, q[1] + 2), fill=WHITE if ch == "w" else INK)
    me(sc, (150, 190), 0.9)


def damage_stays(sc, t):
    if t == 2:  # over another ground
        sc.base.paste(hexc("3a2c24"), (0, 0, PW, PH))
    p = (150, 80 if t == 1 else 125)
    s = Ship("player", p, 1.6, player=True)
    for q in cells(s, "player", "wing_r"):
        if q[0] > p[0] + 26:
            s.px[q[0] - s.ox, q[1] - s.oy] = (0, 0, 0, 0)
    sc.ships.append(s)
    holes(sc, s, [(-32, 18), (-24, 8), (4, 30), (24, 6)], 7)
    if t == 1:
        for x in (-10, 10):
            for k in range(5):
                sc.dot(off(p, x, 54 + k * 14), 5 - k * 0.8, ORANGE, 190 - k * 30)
        arrow(sc, (225, 120), (225, 40), GREEN)
    else:
        for x, y in ((-32, 18), (24, 6), (4, 30)):
            sc.ring(off(p, x, y), 12, RED, 200, 2)


def painted(sc, s, col, k=0.4):
    """Washes a ship's hull with a colour, as enemy._paint does."""
    wash = Image.new("RGBA", s.img.size, col)
    wash.putalpha(s.img.getchannel("A"))
    s.img = Image.blend(s.img, wash, k)
    s.px = s.img.load()
    return s


def loops(sc, t):
    me(sc, (150, 205), 0.8)
    flock = [("lantern", (150, 50)), ("kite", (85, 85)), ("kite", (215, 85))]
    if t == 2:
        flock += [("rift", (32, 45)), ("eclipse", (268, 45))]
    for name, p in flock:
        s = sc.ship(name, p, 0.55)
        if t == 2:
            painted(sc, s, hexc("dcae48"))
            for dx in (-6, 6):
                shot(sc, off(p, dx, 55 + (p[0] * 7 % 25)), BACK)
        elif name == "kite":
            shot(sc, off(p, 0, 55), BACK)


def refits(sc, t):
    s = painted(sc, sc.ship("kite", (150, 75), 1.0), hexc("dcae48"), 0.3)
    left, right = (100, 62), (199, 62)
    for k in (45, 85, 125):
        shot(sc, off(right, 0, k), BACK)
    if t == 1:
        sc.dot(left, 12, YELLOW, 90)
        sc.dot(left, 6, YELLOW, 230)
        sc.dot(left, 2.5, WHITE)
        for i in range(5):
            dx, dy = heading(BACK + (i - 2) * 0.28)
            shot(sc, off(left, dx * 75, dy * 75), BACK + (i - 2) * 0.28)
    else:
        s.hole(left, 13, sc.rng)
        sc.sparks(left, 10, YELLOW)
        sc.smoke(off(left, -8, -8), 7)
        tracer(sc, (100, 225), (100, 80), YELLOW, False)


def lives(sc, t):
    row = [(150 + dx, 38) for dx in ((-44, 0, 44) if t == 1 else (-22, 22, 66))]
    for i, q in enumerate(row):
        lost, won = t == 1 and i == 2, t == 2 and i == 2
        icon13(sc.md, "life", q, 3)
        if lost:
            for dx in (-1, 1):
                sc.fd.line([off(q, -18 * dx, -18), off(q, 18 * dx, 18)], fill=a(WHITE, 255), width=4)
        elif won:
            sc.ring(q, 24, GREEN, 230, 2)
    if t == 1:
        p = (150, 145)
        sc.fireball(p, 40)
        bits(sc, p, 60, 80)
        arrow(sc, off(p, 34, -50), (188, 62), MIST)
        return
    box = (216, 118)  # the golden case, as pixui.crate() draws it
    for x0, y0, x1, y1, c in ((-22, -24, 22, 24, INK), (-20, -22, 20, 22, hexc("c98f2e")), (-20, -22, 20, -16, RED), (-20, 16, 20, 22, RED),
                              (-15, -14, 15, 14, hexc("10121e"))):
        sc.md.rectangle((*off(box, x0, y0), *off(box, x1, y1)), fill=c)
    icon13(sc.md, "life", box, 2)
    sc.ring(box, 36, RED, 150)
    p = me(sc, (110, 175))
    arrow(sc, off(p.pos, 34, -16), off(box, -34, 24), RED)


# file name, colour, drawing, panels: (title, caption of up to 2 lines)
MECHANICS = [
    ("pixel-damage", YELLOW, pixel_damage, [("SHOOT", "EVERY HIT REMOVES THE PIXELS IT HITS.", ""),
                                            ("HOLES", "NO HIT POINTS: WHERE YOU HIT IS", "WHAT COUNTS.")]),
    ("tearing-off", YELLOW, tearing, [("CUT THE JOINT", "SHOOT THROUGH WHAT HOLDS A PART ON.", ""),
                                      ("IT TEARS OFF", "AND TAKES EVERYTHING ATTACHED", "TO IT ALONG.")]),
    ("weak-points", RED, weak_points, [("COCKPIT OR CORE", "SHOOT THE WEAK POINT TO PIECES", ""),
                                       ("SHIP DESTROYED", "AND THE WHOLE SHIP BLOWS APART.", "")]),
    ("flight-damage", ORANGE, flight, [("INTACT", "WINGS AND ENGINES KEEP IT STRAIGHT", "AND FAST."),
                                       ("WING LOST", "IT PULLS TO THE WEAK SIDE. AN ENEMY", "THAT LOSES TOO MUCH LIFT CRASHES.")]),
    ("gun-loss", SHOT, guns, [("ARMED", "EVERY WORKING GUN FIRES.", ""),
                              ("GUN SHOT OFF", "A DESTROYED GUN STOPS FIRING.", "")]),
    ("fuel-tanks", ORANGE, tanks, [("HIT THE TANK", "ONE HIT SETS IT OFF.", ""),
                                   ("IT EXPLODES", "TEARS A HOLE IN ITS SHIP, AND PIECES", "HIT THE SHIPS AROUND IT.")]),
    ("armor-plates", BLUE, plates, [("GUN ROUNDS BOUNCE", "PLATES STOP THEM DEAD.", ""),
                                    ("LASER CUTS", "SHOOT AROUND PLATES, OR USE A WEAPON", "THAT GETS THROUGH.")]),
    ("shields", CYAN, shields, [("SHIELD UP", "IT TAKES THE HITS, AND COMES BACK", "WHEN LEFT ALONE."),
                                ("SHIELD DOWN", "THE HULL IS EXPOSED.", "")]),
    ("ramming", YELLOW, ramming, [("SHIELD UP", "ONLY THE ENEMY LOSES PIXELS,", "YOUR SHIELD DRAINS."),
                                  ("SHIELD DOWN", "PIXELS GRIND AWAY ON BOTH SHIPS.", "")]),
    ("crates", YELLOW, crates, [("DROP", "DESTROYED ENEMIES SOMETIMES LEAVE", "A CRATE."),
                                ("PICK UP", "FLY OVER IT FOR AMMO, A WEAPON", "OR A TIER.")]),
    ("side-dash", CYAN, side_dash, [("UNDER FIRE", "DASH THE WAY YOU ARE MOVING.", ""),
                                    ("DASH", "A QUICK BURST OUT OF THE LINE OF FIRE,", "THEN A COOLDOWN.")]),
    ("barrel-roll", CYAN, barrel_roll, [("FLAT", "A WIDE SHIP IS EASY TO HIT.", ""),
                                        ("EDGE-ON", "ROLLING MAKES IT THIN: SHOTS PASS,", "THERE ARE FEWER PIXELS TO HIT.")]),
    ("ram-boost", CYAN, ram_boost, [("CHARGE", "SPEND THE WHOLE SHIELD", ""),
                                    ("GRIND THROUGH", "ON A SHORT CHARGE THROUGH WHATEVER", "IS IN THE WAY.")]),
    ("laser-pointer", RED, laser_pointer, [("WITHOUT", "A DAMAGED SHIP FLIES CROOKED: HARD", "TO SEE WHERE IT AIMS."),
                                           ("WITH", "THE LINE STOPS AT THE FIRST HULL,", "PLATE OR SHIELD.")]),
    ("invulnerability", YELLOW, invulnerability, [("NO DAMAGE", "SHOTS TAKE NO PIXELS.", ""),
                                                  ("RAM", "FLYING INTO SHIPS BECOMES A WEAPON.", "")]),
    ("slow-time", CYAN, slow_time, [("NORMAL", "ENEMY SHOTS ARE FAST.", ""),
                                    ("SLOWED", "ENEMIES AND THEIR SHOTS CRAWL,", "YOU DON'T.")]),
    ("magnet", PURPLE, magnet, [("WITHOUT", "YOU HAVE TO FLY OVER EACH CRATE.", ""),
                                ("WITH", "CRATES AND SCRAP COME TO YOU.", "")]),
    ("reflector", PURPLE, reflector, [("NORMAL SHIELD", "TAKES THE SHOT AND DRAINS.", ""),
                                      ("REFLECTOR", "THROWS THE SHOT BACK.", "")]),
    ("repair-crate", GREEN, repair_crate, [("DAMAGED", "PICK UP A REPAIR CRATE.", ""),
                                           ("REPAIRED", "HOLES CLOSE FROM THEIR EDGES. A LOST", "WING TAKES SEVERAL CRATES.")]),
    ("scrap", YELLOW, scrap, [("TEAR APART", "DEBRIS DROPS SMALL PIECES OF SCRAP.", ""),
                              ("COLLECT", "SCRAP SLOWLY REGROWS YOUR PIXELS.", "")]),
    ("repair-or-upgrade", GREEN, repair_or_upgrade, [("BOSS DOWN", "AFTER THE BOSS YOU GET A CHOICE.", ""),
                                                     ("PICK ONE", "FULL REPAIR, A WEAPON TIER OR", "A RANDOM NEW WEAPON.")]),
    ("shield-carrier", CYAN, shield_carrier, [("PROTECTED", "ONE SHIP SHIELDS THE WHOLE FORMATION.", ""),
                                              ("EMITTER GONE", "CUT IT OFF AND ALL OF THEM ARE OPEN.", "")]),
    ("kamikaze", RED, kamikaze, [("DAMAGED", "AN ENEMY THAT WOULD STALL", ""),
                                 ("DIVES AT YOU", "AIMS ITSELF AT YOU INSTEAD.", "")]),
    ("cargo-ship", YELLOW, cargo_ship, [("CUT IT LOOSE", "HARMLESS SHIP. SHOOT WHAT HOLDS A", "CONTAINER, NOT THE CONTAINER."),
                                        ("KEEP IT", "ONE THAT COMES OFF INTACT IS A CRATE.", "")]),
    ("waves", RED, waves, [("ALONE", "A SINGLE SHIP IS EASY PREY.", ""),
                           ("FORMATION", "EACH SHIP HAS A JOB: SHIELD (CYAN),", "ATTACK (RED), CARGO (YELLOW).")]),
    ("stages", PURPLE, stages, [("IN THE AIR", "WRECKS FALL, CAST SHADOWS AND", "CRASH ON THE GROUND BELOW."),
                                ("IN SPACE", "NOTHING FALLS: PIECES DRIFT OFF", "AT THE SPEED THEY HAD.")]),
    ("spinners", RED, spinners, [("SPINS", "IT TURNS ALL THE TIME, AND FIRES", "AT YOU WHICHEVER WAY IT FACES."),
                                 ("TURNS BACK", "NOW AND THEN IT SPINS THE OTHER", "WAY, AT ANOTHER SPEED.")]),
    ("facing", RED, facing, [("FACES YOU", "IT TURNS SLOWLY TO POINT ITS FRONT", "AT YOU, AND FIRES ONLY STRAIGHT."),
                             ("STEP ASIDE", "IT CAN'T TURN AS FAST AS YOU FLY.", "SKEWS COME MIRRORED TOO.")]),
    ("asteroids", ORANGE, asteroids, [("COVER", "ROCKS STOP SHOTS FROM BOTH SIDES", "UNTIL THEY ARE SHOT AWAY."),
                                      ("IT BREAKS UP", "PIECES FLY APART AND GRIND", "WHATEVER THEY HIT.")]),
    ("warning-lights", SHOT, warning, [("GUNS GLOW", "A SHIP IS ABOUT TO FIRE.", ""),
                                       ("THEN IT FIRES", "MOVE BEFORE THE SHOTS COME.", "")]),
    ("spines", GREEN, spines, [("SPINES GLOW", "THE URCHIN FLINGS THE SPINES", "ON YOUR SIDE."),
                               ("EYE BARE", "SPINES HOLE ANY SHIP. UNTIL THEY GROW", "BACK, HIT THE EYE.")]),
    ("launcher", YELLOW, launcher, [("LAUNCH", "THE HIVE SENDS OUT ITS WASPS", "ONE BY ONE."),
                                    ("HIT A FULL CELL", "A WASP STILL INSIDE BLOWS UP,", "AND THE CELL WITH IT.")]),
    ("jaws", ORANGE, jaws, [("THIN LINE", "JAWS SHUT: IT AIMS.", "GET OUT OF THE LINE."),
                            ("BEAM", "THE JAWS OPEN AND IT BURNS. SHOOT", "THE THROAT WHILE IT IS BARE.")]),
    ("chain", RED, chain, [("ONE SHIP", "LINKS FOLLOW THE HEAD.", "SHOOT ONE OUT."),
                           ("CUT IN TWO", "THE FRONT FLIES ON, THE REAR", "DIVES AT YOU.")]),
    ("drill", RED, drill, [("MARKS ITS LANE", "THE LANCER IS ABOUT TO CHARGE.", "GET OUT OF THE LANE."),
                           ("OVERSHOOTS", "NOW IT IS BELOW YOU.", "SHOOT ITS BARE TAIL.")]),
    ("fading", PURPLE, fading, [("FADES", "THE WRAITH SHOWS ONLY TO FIRE.", ""),
                                ("HOLES STAY", "WHAT YOU DAMAGED NEVER FADES.", "")]),
    ("bending", PURPLE, bending, [("BENDS SHOTS", "ROUNDS MEANT FOR OTHERS CURVE", "INTO THE LODESTONE."),
                                  ("BEAMS GO STRAIGHT", "IT DRAGS YOU IN AS WELL. SHOOT OFF", "ITS TWO POLES TO STOP IT.")]),
    ("mirrors", CYAN, mirrors, [("HEAD-ON", "ROUNDS AND LASERS GLANCE OFF, AND CAN", "HIT ANYONE, YOU TOO."),
                                ("FROM THE SIDE", "IT TURNS SLOWLY. BLASTS BREAK THE", "MIRRORS AS WELL.")]),
    ("wire", PURPLE, wire, [("SWEEP", "THE WIRE CUTS WHAT IT TOUCHES.", "GO ROUND AN END."),
                            ("ONE LEFT", "NO WIRE BETWEEN THEM, BUT THE OTHER", "COMES FOR YOU.")]),
    ("splitting", GREEN, cells_free, [("CUT A NECK", "OR HIT THE MIDDLE.", ""),
                                      ("CELLS FLY ON", "EACH WITH A LIVE NUCLEUS IS A SHIP", "OF ITS OWN.")]),
    ("rotor", CYAN, rotor, [("BRAKE IT", "SHOOT THE SIDE WHERE ITS BLADES", "COME DOWN TOWARD YOU."),
                            ("STOPPED", "ITS EYE OPENS FOR A MOMENT.", "SHOOT IT THROUGH THE GAP.")]),
    ("thrown-blade", SHOT, thrown_blade, [("MARKS ITS PATH", "THE CYCLONE IS ABOUT TO THROW", "A BLADE ALONG THE LINE."),
                                          ("ONCE ROUND", "STAY INSIDE THE LOOP. IT RETURNS", "TO ITS PLACE.")]),
    ("light-and-shade", ORANGE, shade, [("STAY IN THE SHADE", "LIGHT BURNS BETWEEN THE BLOCKS,", "AND THE RING TURNS."),
                                        ("MORE LIGHT", "EVERY BLOCK YOU BREAK LETS MORE OUT.", "THE FRONT SPEAR'S SHADE STAYS PUT.")]),
    ("star-breaks-out", ORANGE, break_out, [("SHOOT THE MAGNETS", "ENOUGH OF THEM", "NEXT TO EACH OTHER."),
                                            ("THE STAR BREAKS OUT", "WITHOUT IT THE SOLSTICE GOES DOWN.", "KEEP CLEAR OF IT.")]),
    ("feeding", VIOLET, feeding, [("FROM THE OUTSIDE IN", "EACH STONE FEEDS THE SHIELD OF THE", "NEXT ONE. ONLY THE LAST IS BARE."),
                                     ("THE NEXT LIES BARE", "WITH THE STONE ITS SHIELD IS GONE.", "SHOOT ITS LIGHT, OR ITS MOUNT.")]),
    ("light-star", VIOLET, light_star, [("THE STAR CLOSES", "STONES FLY OUT AROUND YOU.", "STAY OFF THE LINES AS THEY TURN."),
                                           ("THE WAY OUT", "THE LINES GO OUT ONE BY ONE.", "THEN THE STONES FLY BACK.")]),
    ("silos", SHOT, silos, [("MIRRORS WHILE SHUT", "ROUNDS AND LASERS GLANCE OFF", "ITS BLACK FACES."),
                            ("SHOOT WHAT OPENS", "AN OPEN SILO IS SOFT, AND ITS", "MISSILE BLOWS A HOLE IN THE WING.")]),
    ("drops-its-wings", SHOT, drops_wings, [("ENOUGH SILOS GONE", "BOTH WINGS TEAR OFF.", ""),
                                            ("THE MIDDLE DIVES", "OUT OF ITS LANE! NOTHING MIRRORS", "ANY MORE: SHOOT IT.")]),
    ("cut-the-band", SHOT, cut_band, [("LIGHT FEEDS THE CORE", "ITS SHIELD HOLDS AS LONG AS THE", "LIGHT RUNS ROUND IN THE BAND."),
                                      ("SHOOT A GAP", "THE SHIELD FAILS FOR A MOMENT, AND", "GUN CARS RUN OFF THE END.")]),
    ("net-of-light", SHOT, net_of_light, [("THE CORNERS OPEN", "BEAMS CROSS THE WHOLE SCREEN.", "STAY IN ONE OF THE CELLS."),
                                          ("FEWER BEAMS", "A PIECE THAT FALLS OFF TAKES", "ITS BEAM ALONG.")]),
    ("closing-ring", CYAN, closing_ring, [("ONE PLACE IS EMPTY", "SHIELDS FLY ROUND YOU AND CLOSE IN.", "THE GAP IS THE WAY OUT."),
                                          ("GAPS FOR GOOD", "A SHIELD YOU DESTROYED IS MISSING", "FROM EVERY LATER RING.")]),
    ("locked-bomb", SHOT, locked_bomb, [("A BOMB IN THE WALL", "SOME SHIELDS CARRY A BOMB, AND", "THE OTHERS ARE LOCKED TO THEM."),
                                        ("SET IT OFF", "IT WRECKS ALL THAT IS LOCKED TO IT.", "")]),
    ("steering-masts", SHOT, steering_masts, [("A MAST STEERS THEM", "EACH MAST OF THE SHIP HOLDS", "SOME OF ITS SHIELDS."),
                                              ("SHOOT THE MAST", "WHAT IT STEERED DRIFTS AWAY.", "")]),
    ("turning-sides", CYAN, turning_sides, [("IT TURNS", "THE MOTHERSHIP BRINGS SIDE AFTER", "SIDE TO THE FRONT."),
                                            ("BROKEN STAYS BROKEN", "A SIDE YOU HIT COMES ROUND AGAIN", "JUST AS YOU LEFT IT.")]),
    ("loading-turret", SHOT, loading, [("IT LOADS", "A TRIPLE TURRET GLOWS BEFORE", "ITS SALVO."),
                                       ("HIT IT THEN", "ITS OWN SHELLS TEAR IT APART.", "")]),
    ("spirals", SHOT, spirals, [("IT TURNS AND FIRES", "ITS TURRETS SPIN THEIR FIRE", "INTO SPIRALS."),
                                ("MAKE A GAP", "EVERY TURRET SHOT AWAY OPENS", "A WIDER LANE.")]),
    ("line-up", CYAN, line_up, [("TWISTED", "THE VERTIGO'S CORNERS THROW", "SPIRALS. ITS CORE IS COVERED."),
                                ("IN LINE", "BEAMS BURN, AND A LANE LEADS TO THE", "CORE. MOVE ALONG WITH IT.")]),
    ("coming-loose", ORANGE, loose, [("SHOOT ONE CORNER", "FROM THE LOWEST FLOOR UP.", ""),
                                     ("IT COMES LOOSE", "WHAT IS LEFT IS SMALLER,", "AND FASTER.")]),
    ("torpedo-wakes", CYAN, torpedoes, [("WATCH THE WAKES", "THE TRIDENT'S TORPEDOES RUN", "UNDER THE WATER, AND STEER."),
                                        ("THEY COME UP", "BESIDE YOU. LEAVE THE CIRCLE", "BEFORE IT BURSTS.")]),
    ("loose-hull", ORANGE, loose_hull, [("CUT A FOIL", "THE HULL ON IT COMES OFF.", ""),
                                        ("IT SAILS ON ALONE", "NO SHIELD ANY MORE, BUT IT MARKS", "A LANE AND RAMS.")]),
    ("slug-lane", SHOT, slug, [("THE COILS LIGHT UP", "THEN A SLUG TEARS UP ALL THAT", "IS IN THE LANE."),
                               ("A RAIL SHOT SHORT", "BENDS ITS SHOTS TO THAT SIDE.", "WITHOUT RAILS IT HAS NONE.")]),
    ("lightning-gap", CYAN, lightning_gap, [("THREE OF FOUR", "THE THUNDERHEAD'S COILS STRIKE.", "WHERE ONE IS SILENT IT IS SAFE."),
                                            ("CELLS CARRY IT", "EACH ONE BURST TAKES WHAT HANGS ON", "IT ALONG, AND THE SHIP SINKS.")]),
    ("sun-sails", YELLOW, sun_sails, [("SAILS FEED THE BEAM", "THE HELIOS SWEEPS IT ACROSS YOU.", "ITS SAILS MIRROR YOUR SHOTS."),
                                      ("CUT THE STRUTS", "EVERY SAIL LESS MAKES THE BEAM", "WEAKER AND SHORTER.")]),
    ("flung-rocks", VIOLET, flung_rocks, [("IT CATCHES ROCKS", "THE MOONS OF THE ORRERY FLING THEM", "DOWN A MARKED LANE."),
                                          ("WHERE GAPS LINE UP", "SHOTS REACH ITS HEART. A PIECE OF", "RING DRIFTS OFF AS COVER.")]),
    ("blades-called-back", SHOT, blades_back, [("IT THROWS ITS BLADES", "THREE LANES, THREE BLADES.", ""),
                                               ("OPEN UNTIL THEN", "THEY FLY BACK, BUT NOT THE ONE", "YOU SHOT DOWN. HIT THE EYE.")]),
    ("light-in-the-dark", ORANGE, in_the_dark, [("IT PUTS THE LIGHT OUT", "ALL YOU SEE IS YOUR LAMP", "AND THE SHOTS."),
                                                ("HOLES LET LIGHT OUT", "SHOOT ITS SHELL TO SEE.", "THE SHAFTS TURN WITH IT.")]),
    ("take-or-keep", PURPLE, take_or_keep, [("A NEW WEAPON", "THE RANDOM CARD SHOWS WHAT IT IS.", ""),
                                            ("TAKE IT OR KEEP YOURS", "CLICK THE ONE YOU WANT.", "")]),
    ("damage-stays", ORANGE, damage_stays, [("STAGE WON", "YOUR SHIP FLIES ON JUST AS IT IS.", ""),
                                            ("NEXT STAGE", "THE DAMAGE CAME ALONG. ONLY REPAIRS", "MAKE IT WHOLE AGAIN.")]),
    ("loops", ORANGE, loops, [("THE FIRST TIME", "BEAT THE LAST BOSS, AND THE RUN", "STARTS OVER."),
                              ("THE NEXT LOOP", "THE SAME STAGES, IN NEW PAINT:", "MORE SHIPS, TOUGHER AND FASTER.")]),
    ("refits", YELLOW, refits, [("A GUN THAT GLOWS", "IN LATER LOOPS SOME GUNS ARE ANOTHER", "WEAPON: HERE A FAN OF SHOTS."),
                                ("SHOOT IT OFF", "LIKE ANY GUN, IT IS GONE THEN.", "")]),
    ("lives", RED, lives, [("A DEFEAT TAKES ONE", "THE STAGE STARTS AGAIN WITH A NEW", "SHIP. NONE LEFT: THE WHOLE GAME DOES."),
                            ("ONE MORE", "NOW AND THEN A GOLDEN CRATE DROPS.", "PICK IT UP.")]),
]


def sheet(i, name, col, fn, panels):
    M, HEAD, CAP = 6, 26, 42
    im = Image.new("RGBA", (M + 2 * (PW + M), HEAD + PH + CAP), INK)
    d = ImageDraw.Draw(im)
    big(d, M, 5, name.replace("-", " "), col, 2)
    for t in (1, 2):
        sc = scene(i * 10 + t)
        fn(sc, t)
        x = M + (t - 1) * (PW + M)
        im.alpha_composite(sc.render(), (x, HEAD))
        d.rectangle((x - 1, HEAD - 1, x + PW, HEAD + PH), outline=SLATE)
        caption(d, x, HEAD + PH, *panels[t - 1], col)
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST).convert("RGB").quantize(128)


if __name__ == "__main__":
    only = sys.argv[1:]
    unknown = set(only) - {m[0] for m in MECHANICS}
    if unknown:
        sys.exit("no such mechanic: " + ", ".join(sorted(unknown)))
    os.makedirs(OUT, exist_ok=True)
    for n, m in enumerate(MECHANICS):
        if not only or m[0] in only:
            sheet(n, *m).save(os.path.join(OUT, m[0] + ".png"), optimize=True)
