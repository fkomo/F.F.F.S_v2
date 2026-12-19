"""Talon: player ship planned in docs/todo/ships.md (flying wing, hard-surface style, 64x64, nose up).
Same part set as player/player.json, so it can replace the player ship later.

Run:  python tools/talon.py            -> docs/todo/sketches/talon.png (preview only)
      python tools/talon.py <folder>   -> sprite.png, parts.png, talon.json in <folder>
"""
import os
import sys

from PIL import Image

import hs
from gen_ships import box

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W = 64
C = (W - 1) / 2


def sym(left):
    """Left-half outline (top to bottom) -> full symmetric polygon."""
    return left + [(W - 1 - x, y) for x, y in reversed(left)]


def talon():
    """Flying wing with a serrated trailing edge, engines buried in the wing roots."""
    c = hs.Canvas(W, W)
    c.part("hull")
    wl, wr = c.part("wing_l", parent="hull", lift=0.5), c.part("wing_r", parent="hull", lift=0.5)
    el, er = c.part("engine_l", parent="hull", thrust=0.5), c.part("engine_r", parent="hull", thrust=0.5)
    ck, re = c.part("cockpit", parent="hull", critical=0.5), c.part("reactor", parent="hull", explosive=8)

    c.add("poly", sym([(31.5, 6), (22, 18), (4, 38), (2, 46), (10, 42), (16, 48), (22, 44), (26, 52), (31.5, 48)]),
          "violet", 3, 4)
    c.paint("poly", [(10, 32), (4, 38), (2, 46), (10, 42)], "obsidian", mirror=True)
    c.add("poly", sym([(31.5, 4), (28, 14), (27, 30), (29, 44), (31.5, 46)]), "violet", 2.5, 3)
    c.add("rect", box(23, 40, 2.5, 6), "obsidian", -1, 1, "flat", solid=False, mirror=True)
    c.add("rect", box(23, 46, 2, 1), "magenta", 0, 1, "flat", solid=False, mirror=True)
    c.groove([(22, 20), (6, 40)], mirror=True)
    c.add("ellipse", box(C, 16, 2.5, 5), "glass", 3, 2.5, "dome", solid=False)
    c.add("ellipse", box(C, 34, 2, 3), "magenta", 0, 1, "flat", solid=False)

    c.assign("rect", (0, 18, 19, 50), wl)
    c.assign("rect", (44, 18, 63, 50), wr)
    c.assign("rect", (20, 33, 26, 53), el)
    c.assign("rect", (37, 33, 43, 53), er)
    c.assign("ellipse", box(C, 16, 3, 5.5), ck)
    c.assign("ellipse", box(C, 34, 2.5, 3.5), re)
    return c


if __name__ == "__main__":
    c = talon()
    if len(sys.argv) > 1:
        c.save(sys.argv[1], "talon", [(C, 4), (3, 44), (60, 44)])  # first gun = laser nose gun
    else:
        out = os.path.join(ROOT, "docs", "todo", "sketches", "talon.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        c.render().resize((256, 256), Image.NEAREST).save(out)
        print("wrote", out)
