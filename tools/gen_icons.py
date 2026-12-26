"""Icons of the weapons and power-ups -> icons/icons.png (reimport it afterwards). With a file name as argument it also draws a preview.

Bold flat shapes on a 28 x 28 grid, in the colours of pixui.gd. Light comes from the top left; every part has at most four
tones (MATS) with hard edges between them and a dark line round it. No dithering, no gradients.
A new one: a function that lays its parts from back to front, an entry in DRAW, and its name in PICS in pixui.gd.
"""
import math
import os
import re
import sys

from PIL import Image

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = 28
INK = "1a1c2c"
MATS = {  # dark, middle, light, highlight
    "steel": ["333c57", "566c86", "94b0c2", "f4f4f4"],
    "dark": ["1f2338", "333c57", "566c86", "94b0c2"],
    "white": ["566c86", "94b0c2", "f4f4f4", "ffffff"],
    "red": ["6e2146", "b13e53", "e2574c", "ffb38a"],
    "orange": ["b13e53", "ef7d57", "ffa95e", "ffcd75"],
    "yellow": ["ef7d57", "ffcd75", "ffe9a8", "ffffff"],
    "brass": ["8f4f24", "d08a35", "ffcd75", "fff3c4"],
    "blue": ["29366f", "3b5dc9", "41a6f6", "73eff7"],
    "cyan": ["3b5dc9", "41a6f6", "73eff7", "f4f4f4"],
    "ice": ["41a6f6", "73eff7", "f4f4f4", "ffffff"],
    "violet": ["5d275d", "8238c9", "b55cff", "e0b0ff"],
    "pink": ["8238c9", "b55cff", "e0b0ff", "ffffff"],
    "void": ["0b0c14", "0b0c14", "0b0c14", "0b0c14"],
}


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Art:
    def __init__(self):
        self.px = {}  # (x, y) -> (material, tone) or INK
        self.turn = 0.0

    # --- shapes: sets of pixels ------------------------------------------------------------------
    def fill(self, inside):
        """The pixels whose middle lies in a shape; inside(x, y) is asked in the drawing's own, turned coordinates."""
        a = math.radians(-self.turn)
        c, s = math.cos(a), math.sin(a)
        out = set()
        for y in range(N):
            for x in range(N):
                u, v = x + 0.5 - N / 2, y + 0.5 - N / 2
                if inside(u * c - v * s + N / 2, u * s + v * c + N / 2):
                    out.add((x, y))
        return out

    def poly(self, *pts):
        def inside(x, y):
            hit = False
            for i in range(len(pts)):
                (x0, y0), (x1, y1) = pts[i], pts[i - 1]
                if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                    hit = not hit
            return hit
        return self.fill(inside)

    def sym(self, *left):
        """A shape mirrored about the middle, from its left half, top to bottom."""
        return self.poly(*left, *[(N - x, y) for x, y in reversed(left)])

    def disc(self, x, y, r):
        return self.fill(lambda u, v: math.hypot(u - x, v - y) < r)

    def ring(self, x, y, r0, r1):
        return self.fill(lambda u, v: r0 <= math.hypot(u - x, v - y) < r1)

    def box(self, x0, y0, x1, y1):
        return self.fill(lambda u, v: x0 < u < x1 and y0 < v < y1)

    # --- laying them down ------------------------------------------------------------------------
    def lay(self, shape, mat, lit=1, dim=1, line=True):
        """Puts a part on top: lit px of light along its upper left edge, dim px of shade along the lower right, a dark line round it."""
        if line:
            for x, y in shape:
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (x + d[0], y + d[1])
                    if q not in shape and q in self.px:
                        self.px[q] = INK
        for x, y in shape:
            up = min([k for k in range(1, 9) if (x - k, y) not in shape or (x, y - k) not in shape] or [9])
            dn = min([k for k in range(1, 9) if (x + k, y) not in shape or (x, y + k) not in shape] or [9])
            self.px[x, y] = (mat, 2 if up <= lit and up <= dn else 0 if dn <= dim else 1)

    def flat(self, shape, mat, tone=1):
        for q in shape:
            if q in self.px:
                self.px[q] = (mat, tone)

    def put(self, shape, mat, tone=1):
        for q in shape:
            self.px[q] = (mat, tone)

    def fire(self, outer, mid, core, mats=("red", "orange", "yellow")):
        self.lay(outer, mats[0], 0, 0)
        for shape, mat, tone in ((outer, mats[0], 1), (mid, mats[1], 1), (core, mats[2], 1)):
            self.put(shape & outer, mat, tone)


# --- the weapons ---------------------------------------------------------------------------------
def gun(a):
    for x, y in ((5.5, 6), (22.5, 6), (14, 1)):
        a.lay(a.poly((x - 2.5, y + 8), (x - 2.5, y + 4.5), (x - 1.5, y + 2), (x - 0.4, y), (x + 0.4, y), (x + 1.5, y + 2), (x + 2.5, y + 4.5), (x + 2.5, y + 8)), "orange", 2, 1)
        a.lay(a.box(x - 3.5, y + 8, x + 3.5, y + 18), "brass", 2, 2)
        a.lay(a.box(x - 3.5, y + 19, x + 3.5, y + 21), "brass", 1, 1)
        a.put(a.box(x - 2.5, y + 9, x - 1.5, y + 16), "brass", 3)


def rocket(a):
    a.turn = 45
    a.fire(a.poly((10, 22), (9, 26), (11, 28.6), (12.4, 27.6), (14, 32), (15.6, 27.6), (17, 28.6), (19, 26), (18, 22)),
           a.poly((11.4, 22), (11, 25.4), (14, 29.4), (17, 25.4), (16.6, 22)), a.poly((12.6, 22), (12.4, 24.4), (14, 27), (15.6, 24.4), (15.4, 22)))
    for s in (-1, 1):
        a.lay(a.poly((14 + s * 3, 10), (14 + s * 9.6, 16), (14 + s * 9.6, 23.4), (14 + s * 3, 20)), "red", 1, 1)
    a.lay(a.box(11, 20, 17, 22.8), "dark", 1, 1)
    a.lay(a.box(9.6, 4, 18.4, 20.6), "white", 3, 2)
    a.lay(a.poly((9.6, 5), (10, 2), (11.4, -1), (14, -4), (16.6, -1), (18, 2), (18.4, 5)), "red", 3, 2)
    a.flat(a.box(9.6, 14.6, 18.4, 17.2), "red", 1)
    a.lay(a.disc(14, 9.4, 2.6), "blue", 1, 1)


def laser(a):
    a.turn = 45
    a.lay(a.box(10.6, 2, 17.4, 21), "cyan", 0, 0)
    a.put(a.box(11.8, 2, 16.2, 21), "ice", 1)
    a.put(a.box(13, 2, 15, 21), "ice", 3)
    a.fire(star(a, 14, 2.2, 8, 4.4, (8.8, 6.8)), star(a, 14, 2.2, 8, 3.2, (6.2, 4.8)), a.disc(14, 2.2, 2.9), ("cyan", "ice", "ice"))
    a.put(a.disc(14, 2.2, 2.9), "ice", 3)
    a.lay(a.box(8, 18.6, 20, 30), "steel", 2, 2)
    a.lay(a.box(6.4, 16.6, 21.6, 19.8), "dark", 1, 1)
    a.lay(a.box(6.4, 25.6, 21.6, 28.4), "dark", 1, 1)
    a.put(a.box(11.6, 21.4, 16.4, 24), "cyan", 2)


def flamer(a):
    outer = a.poly((14.6, 0.4), (17.6, 5), (18.2, 8.6), (20.4, 6.4), (24, 12), (25, 18), (22.4, 24), (18, 27.4), (10, 27.4), (5.4, 24), (3, 18), (4.4, 12), (7, 8.6),
                   (8, 12), (10.6, 9.6), (12.6, 5))
    mid = a.poly((14.8, 8), (17, 12.4), (18.6, 14.6), (20.4, 13.4), (21.6, 18), (19.6, 23.4), (16.6, 26.4), (11.4, 26.4), (8, 23.4), (6.6, 18.4), (8.4, 15.4), (10.4, 16.4), (12.6, 13))
    core = a.poly((14.4, 15.6), (17, 19.4), (17.6, 22.4), (15.6, 25.4), (12.4, 25.4), (10.6, 22.6), (11.6, 19.6))
    a.fire(outer, mid, core)
    a.put(a.poly((14, 20), (15.6, 23), (14.6, 25.4), (13.2, 25.4), (12.6, 23)), "yellow", 3)


def railgun(a):
    a.lay(a.sym((11, 12), (11, 26)), "violet", 0, 0)
    a.put(a.sym((12, 14), (12, 26)), "pink", 1)
    for s in (-1, 1):
        a.lay(a.poly((14 + s * 5, 3), (14 + s * 8, 1), (14 + s * 9, 3), (14 + s * 9, 27), (14 + s * 5, 27)), "steel", 1, 1)
        for y in (6, 13, 20):
            a.lay(a.box(14 + min(s * 4, s * 12), y, 14 + max(s * 4, s * 12), y + 4), "dark", 1, 1)
            a.put(a.box(14 + min(s * 6, s * 10), y + 1, 14 + max(s * 6, s * 10), y + 3), "violet", 2)
    a.lay(a.sym((14, 0.4), (11, 6), (11, 14), (12, 16)), "white", 1, 1)


def arc(a):
    a.lay(a.poly((17, 0.6), (5, 15.6), (12, 15.6), (8, 27.6), (23.4, 11), (15.4, 11), (22, 0.6)), "ice", 2, 1)
    a.put(a.poly((17.4, 2), (9, 13.6), (12.4, 13.6)), "ice", 3)
    for x, y in ((3, 5), (24, 21)):  # sparks
        a.lay(a.poly((x - 2.6, y), (x, y - 2.6), (x + 2.6, y), (x, y + 2.6)), "cyan", 1, 1)


def star(a, x, y, n, r0, r1, off=0.0):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r0
        r = r[(i // 2) % len(r)] if isinstance(r, tuple) else r
        t = math.pi * i / n - math.pi / 2 + off
        pts.append((x + r * math.cos(t), y + r * math.sin(t)))
    return a.poly(*pts)


def flak(a):
    a.fire(star(a, 14, 14, 8, 8.2, (14, 12.4)), star(a, 14, 14, 8, 5.8, (10.4, 8.4)), star(a, 14, 14, 8, 3.4, (6.4, 4.6)))
    a.put(a.disc(14, 14, 2.1), "yellow", 3)
    for x, y in ((4, 6), (22.6, 4.6), (24, 22.4), (5.4, 23.4)):
        a.lay(a.poly((x - 2.6, y + 0.6), (x - 0.4, y - 2.6), (x + 2.6, y - 0.6), (x + 1, y + 2.6)), "steel", 1, 1)


def gravity(a):
    def arm(w):
        def inside(x, y):
            d, t = math.hypot(x - 14, y - 14), math.atan2(y - 14, x - 14)
            if not 6 < d < 14:
                return False
            u = (t - 0.4 + (d - 6) * 0.27) % math.pi
            return min(u, math.pi - u) * d < w * (1.0 - ((d - 6) / 8.0) ** 2) * 7.0 + 0.6
        return a.fill(inside)
    a.lay(arm(1.0), "violet", 1, 1)
    a.lay(a.disc(14, 14, 7.6), "violet", 0, 0)
    a.put(a.disc(14, 14, 7.6), "pink", 1)
    a.put(a.disc(14, 14, 6.6), "pink", 3)
    a.put(a.disc(14, 14, 5.4), "void")


def broadside(a):
    for y in (9, 20):
        for s in (-1, 1):
            a.fire(*[a.poly((14 + s * 7, y - h), (14 + s * 9, y - h), (14 + s * l, y), (14 + s * 9, y + h), (14 + s * 7, y + h))
                     for h, l in ((3.6, 14), (2.6, 12.6), (1.4, 11))], ("orange", "yellow", "yellow"))
            a.put(a.box(14 + min(s * 8, s * 10), y - 1, 14 + max(s * 8, s * 10), y + 1), "yellow", 3)
            a.lay(a.box(14 + min(s * 3, s * 8), y - 2, 14 + max(s * 3, s * 8), y + 2), "steel", 1, 1)
    a.lay(a.sym((14, 0.4), (11, 4), (10, 9), (10, 23), (12, 27.6)), "steel", 1, 2)
    a.lay(a.sym((14, 5), (12, 8), (12, 13)), "blue", 1, 1)
    a.put(a.box(11, 18, 17, 20), "orange", 1)
    a.put(a.box(11, 21, 17, 22), "orange", 1)


def tailgun(a):
    a.turn = 135  # a turret from above, looking back
    for s in (-1, 1):
        x = 14 + s * 3.6
        a.fire(*[a.poly((x - w, 6), (x - w * 1.3, 4 - l * 0.3), (x, 4 - l), (x + w * 1.3, 4 - l * 0.3), (x + w, 6)) for w, l in ((2.9, 6.4), (2, 4.4), (1.2, 2.6))],
               ("orange", "yellow", "yellow"))
        a.lay(a.box(x - 1.7, 6, x + 1.7, 18), "steel", 1, 1)
        a.lay(a.box(x - 2.6, 5, x + 2.6, 8.4), "dark", 1, 1)
    a.lay(a.poly((8, 14), (20, 14), (23, 17.6), (23, 25), (18, 30), (10, 30), (5, 25), (5, 17.6)), "steel", 2, 2)
    a.lay(a.box(9.4, 16.4, 18.6, 19.4), "blue", 1, 1)
    a.lay(a.box(9.4, 22, 18.6, 26.6), "brass", 1, 1)


def mines(a):
    for i in range(8):
        t = i * math.tau / 8
        c, s = math.cos(t), math.sin(t)
        a.lay(a.disc(14 + 11.6 * c, 14 + 11.6 * s, 2.1), "white", 1, 1)
    a.lay(a.disc(14, 14, 10), "steel", 2, 3)
    a.put(a.disc(9.6, 9.4, 1.5), "steel", 3)
    a.lay(a.disc(14, 14, 5.2), "dark", 1, 1)
    a.lay(a.disc(14, 14, 3.6), "red", 1, 1)
    a.put(a.box(12, 12, 14, 14), "red", 3)


def nova(a):
    ring = a.fill(lambda x, y: 9.6 <= math.hypot(x - 14, y - 14) < 13.9 and abs(x - 14) > 3 and abs(y - 14) > 3)
    a.lay(ring, "cyan", 1, 1)
    a.put(a.fill(lambda x, y: 9.6 <= math.hypot(x - 14, y - 14) < 11 and abs(x - 14) > 4 and abs(y - 14) > 4), "blue", 1)
    a.fire(star(a, 14, 14, 8, 4.6, (13.9, 8.2)), star(a, 14, 14, 8, 3.2, (10, 5.4)), a.disc(14, 14, 2.7), ("cyan", "ice", "ice"))
    a.put(a.disc(14, 14, 2.7), "ice", 3)


def drones(a):
    for s in (-1, 1):
        a.lay(a.box(14 + s * 3.5 - 1.5, 0.6, 14 + s * 3.5 + 1.5, 9), "steel", 1, 1)
    a.lay(a.poly((8, 5.6), (20, 5.6), (27.4, 16.4), (20, 27.2), (8, 27.2), (0.6, 16.4)), "steel", 2, 2)
    a.lay(a.disc(14, 16.4, 7), "dark", 1, 1)
    a.lay(a.disc(14, 16.4, 4.8), "cyan", 1, 1)
    a.put(a.box(11, 13, 13, 15), "cyan", 3)
    for x, y in ((8, 8), (20, 8), (24, 16.4), (20, 25), (8, 25), (4, 16.4)):  # the lights on its rim
        a.put(a.box(x - 1, y - 1, x + 1, y + 1), "cyan", 2)


def gamble(a):
    a.lay(a.poly((5, 10), (5, 6), (9, 1.6), (19, 1.6), (23, 5.6), (23, 11), (17, 16), (17, 19), (11, 19), (11, 13), (17, 9.4), (17, 7.6), (15.6, 6.6), (12.4, 6.6), (11, 8), (11, 10)), "violet", 2, 1)
    a.lay(a.box(11, 21.4, 17, 26.6), "violet", 2, 1)


# --- the power-ups -------------------------------------------------------------------------------
def pointer(a):
    a.lay(a.ring(14, 14, 7.6, 10.6), "red", 1, 1)
    for p in (a.box(12.5, 1, 15.5, 9), a.box(12.5, 19, 15.5, 27), a.box(1, 12.5, 9, 15.5), a.box(19, 12.5, 27, 15.5)):
        a.lay(p, "red", 1, 1)
    a.lay(a.disc(14, 14, 2.6), "white", 1, 1)


def invulnerable(a):
    a.lay(a.sym((14, 0.6), (3, 4), (3, 14), (6, 21), (14, 27.6)), "brass", 2, 2)
    a.lay(a.sym((14, 6), (8, 8), (8, 14), (10, 18), (14, 22)), "yellow", 1, 1)


def slow_time(a):
    a.lay(a.disc(14, 14, 13.5), "blue", 2, 2)
    a.lay(a.disc(14, 14, 9.8), "white", 0, 1)
    a.put(a.disc(14, 14, 9), "white", 2)
    for p in (a.box(13, 6, 15, 15), a.box(13, 13, 20, 15)):
        a.put(p, "dark", 0)
    for p in (a.box(13, 21, 15, 23), a.box(5, 13, 7, 15), a.box(21, 13, 23, 15)):
        a.put(p, "steel", 2)


def magnet(a):
    legs = a.fill(lambda x, y: (1.6 < x < 26.4 and y < 14 and not 9.6 < x < 18.4 and y > 1) or (y >= 14 and 4.4 <= math.hypot(x - 14, y - 14) < 12.4))
    a.lay(legs, "violet", 2, 2)
    a.lay({q for q in legs if q[1] < 7}, "white", 2, 1)


def reflector(a):
    bow = a.fill(lambda x, y: 13 <= math.hypot(x - 14, y - 30) < 17.6 and y < 25)
    a.lay(bow, "pink", 2, 1)
    a.lay(a.poly((1, 3), (4, 0.6), (13, 10), (10.4, 12.6)), "red", 1, 1)
    a.lay(a.poly((15, 10), (22, 3.4), (19.6, 1), (27.4, 0.6), (27, 8.4), (24.6, 6), (17.6, 12.6)), "yellow", 1, 1)


DRAW = {"Gun": gun, "Rocket": rocket, "Laser": laser, "Flamer": flamer, "Railgun": railgun, "Arc": arc, "Flak": flak, "Gravity": gravity,
        "Broadside": broadside, "Tailgun": tailgun, "Mines": mines, "Nova": nova, "Drones": drones, "gamble": gamble,
        "POINTER": pointer, "INVULNERABLE": invulnerable, "SLOW TIME": slow_time, "MAGNET": magnet, "REFLECTOR": reflector}


def render(name):
    a = Art()
    DRAW[name](a)
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    o = im.load()
    for (x, y), v in a.px.items():
        o[x, y] = hexc(INK if v == INK else MATS[v[0]][v[1]]) + (255,)
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):  # the line round the whole
            if q not in a.px and 0 <= q[0] < N and 0 <= q[1] < N:
                o[q] = hexc(INK) + (255,)
    return im


def sheet():
    """One row of icons, in the order of PICS in pixui.gd."""
    names = re.findall(r'"([^"]+)"', re.search(r"const PICS := \[(.*?)\]", open(os.path.join(REPO, "pixui.gd"), encoding="utf-8").read(), re.S).group(1))
    im = Image.new("RGBA", (N * len(names), N), (0, 0, 0, 0))
    for i, n in enumerate(names):
        im.paste(render(n), (i * N, 0))
    return im


def preview(path):
    """All icons at 6x, and at the 2x the HUD has on a 1920 x 1080 screen."""
    cols, w = 7, N * 6 + 8
    im = Image.new("RGB", (cols * w + 8, -(-len(DRAW) // cols) * (w + N * 2 + 8) + 8), (16, 18, 30))
    for i, n in enumerate(DRAW):
        x, y = 8 + i % cols * w, 8 + i // cols * (w + N * 2 + 8)
        im.paste((40, 44, 66), (x, y, x + N * 6, y + N * 6))
        for s, oy in ((6, 0), (2, N * 6 + 4)):
            big = render(n).resize((N * s, N * s), Image.NEAREST)
            im.paste(big, (x, y + oy), big)
    im.save(path)


if __name__ == "__main__":
    sheet().save(os.path.join(REPO, "icons", "icons.png"), optimize=True)
    if len(sys.argv) > 1:
        preview(sys.argv[1])
