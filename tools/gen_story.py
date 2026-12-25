"""Draws the sprites of the story scenes (story.gd) into story/: the portraits of who speaks (48x48), the lighthouse, and the
bosses' pieces that lie about in the pictures, at half their size. The pictures themselves are shaders (story/*.gdshader).
Needs Pillow. Run: python tools/gen_story.py, then reimport in Godot."""
import math
import os
import random

from PIL import Image

from hs import BAYER, Canvas, hexc

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "story")
N = 48  # px, a portrait
rnd = random.Random(5)


def dith(x, y):
    return (BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5


def tone(ramp, v, x, y):
    """Colour of a ramp (dark to light) at v 0..1, dithered between its steps."""
    i = int(math.floor(v * (len(ramp) - 1) + 0.5 + dith(x, y) * 0.9))
    return hexc(ramp[max(0, min(len(ramp) - 1, i))]) + (255,)


def backdrop(ramp, light, k=1.0):
    """N x N, lit from a point: light = (x, y, reach)."""
    im = Image.new("RGBA", (N, N))
    px = im.load()
    for y in range(N):
        for x in range(N):
            d = math.hypot(x - light[0], y - light[1]) / light[2]
            px[x, y] = tone(ramp, max(0.0, 1.0 - d) * k, x, y)
    return im


def wren():
    """The pilot: helmet, visor and mask, the cockpit's lamps round them."""
    im = backdrop(["#070a14", "#0b1222", "#101c33", "#173050", "#1f4a6e"], (24, 20, 40))
    px = im.load()
    for x, y, c in [(3, 8, "#73eff7"), (3, 11, "#2a6a86"), (3, 14, "#73eff7"), (44, 6, "#ef7d57"), (44, 9, "#7a3a34"), (44, 30, "#73eff7"), (44, 33, "#2a6a86")]:
        for i in range(2):
            px[x + i - 1, y] = hexc(c) + (255,)
    c = Canvas(N, N)
    c.add("poly", [(3, 47), (7, 41), (15, 37), (32, 37), (40, 41), (44, 47)], "gunmetal", 2, 3)  # shoulders
    c.add("poly", [(14, 47), (16, 39), (31, 39), (33, 47)], "obsidian", 1.5, 2)
    c.add("ellipse", (8, 2, 39, 38), "steel", 5, 13, "dome")  # shell
    c.add("ellipse", (5, 17, 12, 30), "gunmetal", 3, 3, mirror=True)  # ear cups
    c.add("ellipse", (7, 21, 9, 26), "ember", 0.6, 1, mirror=True)
    c.add("poly", [(21, 2), (26, 2), (27, 12), (20, 12)], "crimson", 0.8, 1, solid=False)  # stripe over the top
    c.groove([(17, 4), (15, 11)], 0.8, mirror=True)
    c.add("poly", [(9, 17), (13, 11), (34, 11), (38, 17), (37, 26), (30, 29), (23.5, 27), (17, 29), (10, 26)], "obsidian", 2.0, 1.2)  # visor's frame
    glass = [(11, 18), (14, 13), (33, 13), (36, 18), (35, 24), (30, 27), (23.5, 25), (17, 27), (12, 24)]
    c.add("poly", glass, "glass", 1.5, 3, "dome")
    c.add("poly", [(17, 28), (23.5, 26), (30, 28), (32, 36), (28, 42), (19, 42), (15, 36)], "gunmetal", 3, 3, "dome")  # mask
    c.add("rect", (19, 31, 28, 38), "steel", 1.2, 1.5)
    for y in (33, 35, 37):
        c.groove([(20, y), (27, y)], 1.4)
    c.add("line", [(28, 40), (34, 42), (38, 47)], "obsidian", 2.5, 1.5, width=4)  # hose
    im.alpha_composite(c.render())
    ramp = ["#04101f", "#08192e", "#0f2c4c", "#184670", "#24689a", "#3c90c0", "#78c4e6"]
    for y in range(12, 28):  # what the visor mirrors: a dark sea under a lighter sky, and lights falling
        for x in range(10, 38):
            if c.M[y][x] != "glass" or not c.S[y][x] or y < 12:
                continue
            k = (y - 13) / 8.0
            horizon = 20 + (abs(x - 23.5) / 9.0) ** 2
            v = 0.2 + 0.62 * k if y < horizon else 0.46 - 0.05 * (y - horizon)
            if abs(y - horizon) < 0.6:
                v = 1.0
            v -= 0.35 * max(0.0, abs(x - 23.5) / 13.0 - 0.55)
            px[x, y] = tone(ramp, max(0.0, v), x, y)
    for x0, y0, n in [(18, 14, 4), (27, 14, 5), (32, 15, 3)]:
        for i in range(n):
            px[x0 - i // 2, y0 + i] = hexc("#fff4d0" if i == n - 1 else "#ff8a7a") + (255,)
    for i in range(5):  # gloss
        px[13 + i, 18 - i] = hexc("#e8fcff") + (255,)
        if 0 < i < 4:
            px[14 + i, 18 - i] = hexc("#aee8f6") + (255,)
    return im


def lighthouse():
    """The keeper with a headset, dark against the lamp turning behind."""
    im = backdrop(["#140b12", "#2c1518", "#5a2a1c", "#94501f", "#cf8a34", "#f4c860", "#fff0b0", "#fffbe6"], (30, 17, 41), 1.15)
    px = im.load()
    for y in range(N):  # the panes of the lamp room
        for x in range(N):
            if (x + y) % 22 == 0 or (x - y) % 22 == 0:
                r, g, b, _ = px[x, y]
                px[x, y] = (int(r * 0.5), int(g * 0.45), int(b * 0.45), 255)
    body = set()

    def add(f):
        for y in range(N):
            for x in range(N):
                if f(x, y):
                    body.add((x, y))
    add(lambda x, y: ((x - 21) / 9.0) ** 2 + ((y - 20) / 10.5) ** 2 <= 1)  # head
    add(lambda x, y: ((x - 22) / 8.5) ** 2 + ((y - 27) / 8.0) ** 2 <= 1 and y > 23)  # beard
    add(lambda x, y: 6 <= y <= 13 and abs(x - 20) <= 10.5 - (7 if y == 6 else 3 if y == 7 else 0) * 0.6)  # cap
    add(lambda x, y: 13 <= y <= 15 and 19 <= x <= 35 - (y - 13) * 2)  # its peak
    add(lambda x, y: y >= 33 and abs(x - 21) <= 9 + (y - 33) * 1.75 and abs(x - 21) <= 22)  # coat
    add(lambda x, y: 29 <= y < 34 and abs(x - 21) <= 7)
    add(lambda x, y: ((x - 12.5) / 4.2) ** 2 + ((y - 20) / 5.6) ** 2 <= 1)  # ear cup
    ramp = ["#0b0a14", "#15111d", "#221826", "#3a232c", "#6e3a2c", "#c27a38", "#ffd27a"]
    for x, y in body:
        lit = 0.0
        for dx, dy, v in [(1, 0, 0.85), (1, -1, 0.8), (0, -1, 0.7), (2, 0, 0.45), (1, -2, 0.4), (0, -2, 0.35), (-1, 0, 0.35)]:
            q = (x + dx, y + dy)
            if q not in body and q[0] < N and q[1] >= 0:
                lit = max(lit, v * (1.0 if x > 13 else 0.55))
        px[x, y] = tone(ramp, max(lit, 0.12 + 0.05 * (x > 22)), x, y)
    for x, y in [(x, y) for x in range(9, 33) for y in range(10, 13)]:  # cap band and badge
        if (x, y) in body and y == 11:
            px[x, y] = hexc("#4a2c30") + (255,)
    for x, y in [(23, 9), (24, 9), (23, 10), (24, 10), (25, 9), (22, 9)]:
        px[x, y] = hexc("#ffcd75") + (255,)
    for i in range(24):  # headband, over the cap
        a = math.pi * (0.93 + 0.55 * i / 23)
        x, y = int(round(21 + 11.5 * math.cos(a))), int(round(18 + 14 * math.sin(a)))
        if 0 <= x < N and 0 <= y < N:
            px[x, y] = hexc("#8a94a8") + (255,)
            if x + 1 < N:
                px[x + 1, y] = hexc("#3a4356") + (255,)
    for y in range(N):  # the cup's ring and its lamp
        for x in range(N):
            d = ((x - 12.5) / 4.2) ** 2 + ((y - 20) / 5.6) ** 2
            if 0.55 < d <= 1:
                px[x, y] = hexc("#6a7488" if x + y < 33 else "#2a3042") + (255,)
            elif d <= 0.55:
                px[x, y] = hexc("#3a4356" if x + y < 32 else "#1c2030") + (255,)
    px[12, 20] = px[12, 21] = hexc("#a7f070") + (255,)
    for i in range(13):  # microphone boom
        px[13 + i, 25 + (i * i) // 26] = hexc("#7a879d") + (255,)
        px[13 + i, 26 + (i * i) // 26] = hexc("#20242f") + (255,)
    for x in range(25, 29):
        for y in range(30, 33):
            px[x, y] = hexc("#10121e" if y > 30 else "#4a5468") + (255,)
    for y in range(35, N):  # the coat's collar and buttons
        for s in (-1, 1):
            x = 21 + s * (4 + (y - 35) // 2)
            if (x, y) in body:
                px[x, y] = hexc("#4a2c30") + (255,)
    for y in (39, 44):
        px[21, y] = hexc("#ffcd75") + (255,)
    return im


def zenith():
    """An eye in rings of metal."""
    im = backdrop(["#0a0410", "#160720", "#240b34", "#3a0f4c"], (24, 24, 36))
    c = Canvas(N, N)
    for k in range(8):  # claws round it
        a = k * math.pi / 4 + math.pi / 8
        def at(r, o):
            return (23.5 + r * math.cos(a) - o * math.sin(a), 23.5 + r * math.sin(a) + o * math.cos(a))
        c.add("poly", [at(17, -4), at(17, 4), at(24, 1.5), at(24, -1.5)], "obsidian", 3, 2)
    c.add("ellipse", (4, 4, 43, 43), "obsidian", 4, 3)
    c.add("ellipse", (7, 7, 40, 40), "violet", 2, 2)
    c.add("ellipse", (10, 10, 37, 37), "gunmetal", -4, 2, solid=False)
    for k in range(12):
        a = k * math.pi / 6
        c.groove([(23.5 + 15 * math.cos(a), 23.5 + 15 * math.sin(a)), (23.5 + 19 * math.cos(a), 23.5 + 19 * math.sin(a))], 1.6)
        c.bolt(23.5 + 17.5 * math.cos(a + 0.26), 23.5 + 17.5 * math.sin(a + 0.26))
    im.alpha_composite(c.render())
    px = im.load()
    iris = ["#22021e", "#5a0850", "#9a1488", "#e030c8", "#ff7ae8", "#ffc4f4", "#fff2fc"]
    for y in range(N):
        for x in range(N):
            dx, dy = x - 23.5, y - 23.5
            r = math.hypot(dx, dy)
            if r > 13.6:
                continue
            a = math.atan2(dy, dx)
            streak = 0.5 + 0.5 * math.sin(a * 17 + 1.7 * math.sin(a * 5))
            v = 0.95 - 0.52 * (r / 13.6) + 0.2 * (streak - 0.5) - (0.3 if r > 12.3 else 0.0)
            slit = math.hypot(dx / 2.6, dy / 11.0)
            if slit < 1.0:
                v = 0.0
            elif slit < 1.35:
                v = 1.0
            px[x, y] = tone(iris, v, x, y)
    for x, y in [(18, 16), (19, 16), (18, 17), (17, 17), (19, 15)]:
        px[x, y] = hexc("#ffffff") + (255,)
    return im


def recorder():
    """The box from the wreck: battered, sand on it, its little screen still on."""
    im = backdrop(["#170a1c", "#2c1330", "#4a1f42", "#72304e", "#9a4a5a"], (10, 6, 52))
    px = im.load()
    for y in range(N):
        for x in range(N):
            if y > 37 + 2.2 * math.sin(x / 6.0):
                px[x, y] = tone(["#3a1a34", "#62304a", "#94505a", "#c8806c"], 0.75 - (y - 37) / 16.0 + 0.15 * ((x + y * 2) % 7 == 0), x, y)
    c = Canvas(N, N)
    c.add("poly", [(5, 14), (9, 10), (41, 10), (44, 14), (44, 39), (40, 42), (8, 42), (5, 38)], "crimson", 5, 3)
    c.add("rect", (9, 14, 28, 26), "gunmetal", 1.6, 1.5)  # frame of the screen
    c.add("rect", (11, 16, 26, 24), "obsidian", -1.6, 1, solid=False)
    c.add("ellipse", (31, 14, 41, 24), "gunmetal", 1.6, 2)  # loudspeaker
    c.add("ellipse", (33, 16, 39, 22), "obsidian", -1.2, 1, solid=False)
    c.add("rect", (9, 30, 40, 37), "ivory", 0.9, 1)  # label
    for x in range(12, 38, 2):
        if x not in (20, 22, 30):
            c.groove([(x, 32), (x, 35)], 0.9)
    c.groove([(5, 28), (44, 28)], 1.2)
    for q in [(7, 13), (42, 13), (7, 39), (42, 39)]:
        c.bolt(*q)
    c.add("line", [(12, 10), (12, 5), (36, 5), (36, 10)], "steel", 2, 1.5, width=3)  # handle
    c.groove([(30, 27), (37, 38)], 1.8, 2)  # a deep scratch
    c.groove([(33, 26), (40, 36)], 1.2)
    s = c.render()
    sp = s.load()
    for x in range(12, 26):  # its voice on the screen
        h = 3.1 * abs(math.sin(x * 0.95)) * (0.45 + 0.55 * math.sin((x - 11) / 15.0 * math.pi))
        for y in range(16, 25):
            on = abs(y - 20) <= h
            sp[x, y] = hexc("#a7f070" if on and abs(y - 20) < 2 else "#5ac86a" if on else "#0d2016" if y % 2 else "#12301e") + (255,)
    sp[30, 12] = sp[31, 12] = hexc("#ff7a5a") + (255,)
    for y in range(9, 43):  # sand lying on it
        for x in range(5, 45):
            if sp[x, y][3] and not sp[x, y - 1][3] and rnd.random() < 0.75:
                sp[x, y] = hexc("#c8806c") + (255,)
            elif sp[x, y][3] and y > 36 + 3 * math.sin(x / 5.0 + 1) + rnd.random() * 2:
                sp[x, y] = tone(["#62304a", "#94505a", "#c8806c"], 0.55, x, y)
    im.alpha_composite(s)
    return im


def tower():
    """The lighthouse and the keeper's house at night, what faces the lights in the east a little brighter. The lamp is at (17, 9)."""
    w, h = 44, 70
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    white = ["#10162c", "#1b2442", "#2c3a5e", "#465680", "#7282a6", "#b98f9c"]
    red = ["#170f22", "#2a1530", "#46203c", "#6a2f48", "#94485a", "#d07a70"]
    dark = ["#080b18", "#10152a", "#1d2540", "#33405f", "#6a6a86"]

    def column(x0, x1, y0, y1, ramp, v0=0.05, v1=0.95):
        for y in range(y0, y1):
            for x in range(x0, x1):
                u = (x + 0.5 - x0) / max(1, x1 - x0)
                px[x, y] = tone(ramp, v0 + (v1 - v0) * u ** 1.6, x, y)
    for y in range(20, h):  # the tower, wider toward its foot
        half = 5.2 + (y - 20) * 0.075
        band = ((y - 20) // 11) % 2 == 1
        for x in range(int(round(17 - half)), int(round(17 + half)) + 1):
            u = max(0.0, (x - 17 + half) / (2 * half))
            px[x, y] = tone(red if band else white, 0.04 + 0.92 * u ** 1.7, x, y)
    for y in (27, 42, 57):  # windows
        for i in range(3):
            px[16, y + i] = px[17, y + i] = hexc("#ffcd75" if y == 42 else "#0a0d1a") + (255,)
    column(9, 26, 18, 20, dark)  # gallery and its rail
    for x in range(9, 26):
        px[x, 14] = hexc("#33405f") + (255,)
        if x % 3 == 0:
            for y in range(14, 18):
                px[x, y] = hexc("#1d2540") + (255,)
    for y in range(6, 18):  # the lamp room
        for x in range(12, 23):
            d = math.hypot(x - 17, (y - 10) * 0.9)
            px[x, y] = tone(["#b8642a", "#f0a848", "#ffd98a", "#fff6d0", "#ffffff"], 1.15 - d / 7.5, x, y)
        px[12, y] = px[22, y] = hexc("#1d2540") + (255,)
    for y in range(6, 18):
        px[15, y] = px[19, y] = hexc("#8a5a34") + (255,)
    for i, half in enumerate([1, 3, 5, 6, 7]):  # roof
        for x in range(17 - half, 18 + half):
            px[x, 1 + i] = tone(red, 0.1 + 0.85 * ((x - 17 + half) / (2 * half + 1)) ** 1.5, x, i)
    px[17, 0] = hexc("#6a6a86") + (255,)
    for y in range(52, h):  # the house
        for x in range(25, 42):
            if y >= 58:
                px[x, y] = tone(white, 0.12 + 0.55 * (x > 38), x, y)
            elif abs(x - 33) <= (y - 50) * 1.35:
                px[x, y] = tone(red, 0.15 + 0.6 * (x > 33), x, y)
    for x, y in [(29, 62), (30, 62), (29, 63), (30, 63), (36, 62), (37, 62), (36, 63), (37, 63)]:
        px[x, y] = hexc("#ffcd75") + (255,)
    return im


def arch():
    """A piece of the Solstice's ring as it sticks out of the sea around its star: dark against the light, ends torn off."""
    src = Image.open(os.path.join(ROOT, "enemies/solstice/sprite.png")).convert("RGBA")
    mid, reach, deep = (97.5, 164.5), 99, 106
    im = Image.new("RGBA", (reach * 2, deep), (0, 0, 0, 0))
    sp, px = src.load(), im.load()
    turn = math.radians(-24)
    for y in range(deep):
        for x in range(reach * 2):
            dx, dy = x + 0.5 - reach, y + 0.5 - reach
            r, a = math.hypot(dx, dy), math.degrees(math.atan2(-dy, dx)) % 360
            end = 74 + 5 * math.sin(r * 0.9) + 3 * math.sin(r * 2.3)  # torn off here, the other end is under water
            if not 71 < r < 99 or not end < a < 215:
                continue
            sx = mid[0] + dx * math.cos(turn) - dy * math.sin(turn)
            sy = mid[1] + dx * math.sin(turn) + dy * math.cos(turn)
            p = sp[int(sx), int(sy)]
            if not p[3]:
                continue
            glow = p[0] > 200 and p[2] < 160  # its lamps
            lit = max(0.0, 1.0 - (r - 72) / 14.0)  # the inside faces the star
            k = 0.42 + 0.35 * lit
            c = p[:3] if glow else (min(255, int(p[0] * k + 120 * lit)), min(255, int(p[1] * k + 52 * lit)), int(p[2] * k + 10 * lit))
            if a < end + 5 and rnd.random() < 0.6:
                c = (30, 18, 24)
            px[x, y] = c + (255,)
    return im


def half(path):
    """A sprite at half its size, in its own colours."""
    src = Image.open(os.path.join(ROOT, path)).convert("RGBA")
    small = src.resize((src.width // 2, src.height // 2), Image.BOX)
    colours = {}
    for n, p in src.getcolors(src.width * src.height):
        if p[3]:
            colours[p[:3]] = colours.get(p[:3], 0) + n
    pal = [c for c, n in sorted(colours.items(), key=lambda q: -q[1])[:40]]
    px = small.load()
    for y in range(small.height):
        for x in range(small.width):
            r, g, b, a = px[x, y]
            px[x, y] = min(pal, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2) + (255,) if a > 127 else (0, 0, 0, 0)
    return small


SPRITES = {
    "wren": wren, "lighthouse": lighthouse, "zenith": zenith, "recorder": recorder, "tower": tower,
    "arch": arch,
    "wing": lambda: half("enemies/nightfall/wing.png"),
    "band_a": lambda: half("enemies/gordian/band_6.png"),
    "band_b": lambda: half("enemies/gordian/band_3.png"),
    "shard": lambda: half("enemies/amethyst/stone_1.png"),
    "shield": lambda: half("enemies/phalanx/wall.png"),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, make in SPRITES.items():
        make().save(os.path.join(OUT, name + ".png"))
    print("wrote", len(SPRITES), "sprites to", os.path.normpath(OUT))
