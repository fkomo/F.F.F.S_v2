"""Crescent boss variations (run: python tools/crescent_sketches.py -> docs/sketches/crescent_variants.png).
One configurable builder; the drawing helpers, canvas size (560x250) and sheet parts come from
boss_sketches.py. Front = bottom: the horns point at the player."""
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
from gen_ships import box, pol, arc_poly
from boss_sketches import Cv, turret, tank, slab, mx, sym, mask, W, H, C, REPO


def crescent(CY=390, r0=300, r1=380, half=42, tip=(34, 236), mat="teal", trim="crimson", glow="ember",
             n_eng=3, tanks=(244, 258), fork=False, twin=None, pods=None, segments=0, spear=False,
             hub="pod", hub_mat="gunmetal", plates="horns"):
    """CY/r0/r1/half: the arc (centre below the sprite, inner/outer radius, half its span in
    degrees). tip: the left horn's point. tanks: angles (left side, mirrored) along the arc.
    fork: horns split in two prongs. twin: (r0, r1) of a second, inner gun arc tied on by struts.
    pods: radius of engine nacelles hung behind the arc on pylons (tanks move into them).
    segments: the arc is cut into this many blocks per side, chained by narrow bridges.
    spear: a long spine with a cannon reaching forward between the horns."""
    c = Cv()
    a0, a1 = 270 - half, 270 + half
    c.part("hub")
    nseg = max(1, segments)
    seg = []
    for s in "lr":
        prev = "hub"
        for k in range(nseg):
            n = "wing_%s%d" % (s, k)
            seg.append(c.part(n, parent=prev, lift=0.5 / nseg))
            prev = n
    outer_l, outer_r = "wing_l%d" % (nseg - 1), "wing_r%d" % (nseg - 1)
    hn = [c.part("horn_l", parent=outer_l), c.part("horn_r", parent=outer_r)]
    ne = n_eng * 2
    eng_parent = (lambda i: "pod_%d" % i) if pods else (lambda i: "wing_l0" if i < n_eng else "wing_r0")
    pod_parts = [c.part("pod_%d" % i, parent=("wing_l0" if i < n_eng else "wing_r0"), thrust=1 / ne) for i in range(ne)] if pods else []
    eng = [] if pods else [c.part("engine_%d" % i, parent=eng_parent(i), thrust=1 / ne) for i in range(ne)]
    nt = n_eng * 2 if pods else len(tanks) * 2  # with pods, every pod carries a tank
    tk = [c.part("tank_%d" % i, parent=("pod_%d" % i if pods else ("wing_l0" if i < nt // 2 else "wing_r0")), explosive=20) for i in range(nt)]
    ck = c.part("command", parent="hub", critical=.5)
    tu = c.part("turret", parent="hub")
    tips = [c.part("tip_%d" % i, parent=("horn_l" if i % 2 == 0 else "horn_r")) for i in range(4 if fork else 2)]
    pl = [c.part("plate_l", parent="horn_l", armor=5), c.part("plate_r", parent="horn_r", armor=5)]
    ga = [c.part("gunarc_l", parent="hub"), c.part("gunarc_r", parent="hub")] if twin else []

    # --- shapes
    po, pi = pol(C, CY, r1, a0), pol(C, CY, r0, a0)
    if pods:
        for k in range(n_eng):
            a = a0 + 8 + k * (half - 14) / max(1, n_eng - 1)
            for aa in (a, 540 - a):
                p, q = pol(C, CY, r1 - 4, aa), pol(C, CY, pods, aa)
                c.add("line", [p, q], "gunmetal", 3, 2, width=7)
                c.add("ellipse", box(q[0], q[1], 12, 20), hub_mat, 4, 5, "dome")
                c.add("rect", box(q[0], q[1] - 20, 6, 3), glow if glow == "ember" else "ember", 0, 1, "flat", solid=False)
    c.add("poly", arc_poly(r0, r1, a0, a1, C, CY, 28), mat, 4, 10)
    mid = ((po[0] + pi[0]) / 2, (po[1] + pi[1]) / 2)
    if fork:
        horns = [[po, (tip[0] - 14, tip[1]), mid], [mid, (tip[0] + 40, tip[1] - 10), pi]]
    else:
        horns = [[po, tip, pi]]
    for hp in horns:
        c.add("poly", hp, mat, 4, 6, mirror=True)
    if twin:
        q0, q1 = twin
        c.add("poly", arc_poly(q0, q1, a0 + 8, a1 - 8, C, CY, 24), hub_mat, 4, 7)
        for a in (a0 + 14, a0 + 30, 540 - a0 - 30, 540 - a0 - 14):
            c.add("line", [pol(C, CY, q1 - 2, a), pol(C, CY, r0 + 4, a)], "steel", 3, 2, width=8)
    top = CY - r0
    if hub == "pod":
        c.add("poly", sym([(C, top - 16), (C - 44, top), (C - 48, top + 50), (C, top + 78)]), hub_mat, 4, 10)
    elif hub == "bridge":
        c.add("rect", (C - 60, top - 20, C + 60, top + 34), hub_mat, 4, 8)
        c.add("poly", sym([(C, top + 30), (C - 40, top + 30), (C - 24, top + 66), (C, top + 74)]), hub_mat, 4, 8)
    if spear:
        c.add("poly", sym([(C, top - 10), (C - 20, top), (C - 14, 230), (C - 5, 246)]), hub_mat, 5, 8)
        c.add("line", [(C, top + 60), (C, 249)], "gunmetal", 6, 1, "flat", width=6)
    if segments:
        for k in range(1, segments):
            a = a0 + (half - 4) * k / segments
            for aa in (a, 540 - a):
                gap = arc_poly(r0 - 2, r1 + 2, aa - 1.4, aa + 1.4, C, CY, 2)
                c.erase("poly", gap)
                c.add("poly", arc_poly(r0 + (r1 - r0) * 0.38, r0 + (r1 - r0) * 0.62, aa - 2, aa + 2, C, CY, 2), "steel", 3, 2)
    # surface detail
    for a in range(int(a0) + 4, int(a1), 7):
        c.groove([pol(C, CY, r0 + 4, a), pol(C, CY, r1 - 4, a)], 0.8)
    c.groove([pol(C, CY, (r0 + r1) / 2, a) for a in range(int(a0), int(a1) + 1, 3)], 1.1)
    c.paint("poly", horns[0], trim, mirror=True)
    if not pods:
        EA = [a0 + 8 + k * (half - 12) / max(1, n_eng - 1) for k in range(n_eng)]
        for a in EA + [540 - a for a in EA]:
            x, y = pol(C, CY, r1 - 6, a)
            c.add("ellipse", box(x, y + 6, 9, 14), hub_mat, 3.5, 4, "dome")
            c.add("rect", box(x, y - 6, 5, 3), "ember", 0, 1, "flat", solid=False)

    # --- parts
    for s, sgn in ((0, -1), (1, 1)):
        for k in range(nseg):
            lo = max(10, half * k / nseg)  # the middle 20 degrees stay with the hub
            hi = half * (k + 1) / nseg + (6 if k == nseg - 1 else 0)
            if s == 0:
                g = arc_poly(r0 - 4, r1 + 4, 270 - hi, 270 - lo, C, CY, 8)
            else:
                g = arc_poly(r0 - 4, r1 + 4, 270 + lo, 270 + hi, C, CY, 8)
            c.assign("poly", g, seg[s * nseg + k])
    if twin:
        c.assign("rect", (0, 0, C - 70, H), ga[0])
        c.assign("rect", (C + 70, 0, W, H), ga[1])
    for i, hp in enumerate(horns):
        c.assign("poly", hp, hn[0])
        c.assign("poly", c._mirror("poly", hp), hn[1])
    if pods:
        k = 0
        for side in (0, 1):
            for j in range(n_eng):
                a = a0 + 8 + j * (half - 14) / max(1, n_eng - 1)
                aa = a if side == 0 else 540 - a
                p, q = pol(C, CY, r1 - 2, aa), pol(C, CY, pods, aa)
                c.assign("line", [p, q], pod_parts[k], width=8)
                c.assign("ellipse", box(q[0], q[1], 13, 21), pod_parts[k])
                tank(c, q[0], q[1] + 4, 7, 10, glow, tk[k])
                k += 1
    else:
        EA = [a0 + 8 + k * (half - 12) / max(1, n_eng - 1) for k in range(n_eng)]
        for i, a in enumerate(EA + [540 - a for a in EA]):
            x, y = pol(C, CY, r1 - 6, a)
            c.assign("ellipse", box(x, y + 6, 10, 15), eng[i])
        for i, a in enumerate(list(tanks) + [540 - a for a in tanks]):
            tank(c, *pol(C, CY, (r0 + r1) / 2, a), 12, 9, glow, tk[i])
    if plates == "horns":
        for i, hp in enumerate(horns):
            g = [hp[0], hp[1], hp[2]]
            inner = [(g[0][0] * .7 + g[1][0] * .3, g[0][1] * .7 + g[1][1] * .3), (g[2][0] * .7 + g[1][0] * .3, g[2][1] * .7 + g[1][1] * .3)]
            band = [inner[0], g[1], inner[1]]
            slab(c, "poly", band, pl[0])
            slab(c, "poly", c._mirror("poly", band), pl[1])
    elif plates == "leading":
        band = arc_poly(r0 - 1, r0 + 8, a0 + 2, 270 - 12, C, CY, 10)
        slab(c, "poly", band, pl[0])
        slab(c, "poly", c._mirror("poly", band), pl[1])
    k = 0
    for hp in horns:
        t = hp[1]
        for side in (0, 1):
            x = t[0] if side == 0 else mx(t[0])
            turret(c, x + (4 if side == 0 else -4), t[1] - 30, 7, "gold", tips[k + side], length=18)
        k += 2
    if twin:
        for a in (a0 + 22, 540 - a0 - 22):
            x, y = pol(C, CY, (twin[0] + twin[1]) / 2, a)
            turret(c, x, y, 7, "steel", ga[0 if a < 270 else 1], length=16)
    if hub == "ring":
        c.add("ellipse", box(C, top + 34, 30), hub_mat, 4, 10, "dome", solid=True)
    cy = top + 34 if not spear else top + 40
    c.add("ellipse", box(C, cy, 13, 17), "glass", 4, 6, "dome", solid=False)
    c.post.append(("ellipse", box(C, cy, 14, 18), ck))
    turret(c, C, cy + 26 if not spear else 210, 10, "steel", tu, length=22 if not spear else 30)
    return c.finish()


VARIANTS = [
    ("A  Round 2 original", dict()),
    ("B  Deep crescent, long horns", dict(CY=330, r0=272, r1=320, half=57, tip=(52, 244), mat="ivory", trim="crimson", glow="plasma",
                                          n_eng=4, tanks=(232, 250))),
    ("C  Shallow & thick boomerang", dict(CY=600, r0=505, r1=592, half=27, tip=(28, 176), mat="gunmetal", trim="gold", glow="acid",
                                          n_eng=4, tanks=(250, 258, 264), hub="bridge", hub_mat="steel", plates="leading")),
    ("D  Twin arcs: engines out, guns in", dict(CY=400, r0=340, r1=384, half=42, tip=(40, 230), mat="violet", trim="crimson", glow="magenta",
                                                twin=(278, 308), tanks=(240, 256), hub_mat="gunmetal")),
    ("E  Forked horns", dict(mat="steel", trim="teal", glow="acid", fork=True, tanks=(246, 262), tip=(36, 240))),
    ("F  Hanging engine pods with tanks", dict(CY=430, r0=330, r1=376, half=40, tip=(44, 236), mat="gold", trim="crimson", glow="ember",
                                               pods=404, n_eng=3, hub_mat="obsidian")),
    ("G  Segmented chain (tears off block by block)", dict(mat="crimson", trim="gold", glow="acid", segments=3, tanks=(240, 262),
                                                           hub_mat="steel", plates="leading")),
    ("H  Spear: cannon spine between the horns", dict(CY=420, r0=320, r1=400, half=40, tip=(40, 222), mat="obsidian", trim="crimson",
                                                      glow="red", spear=True, tanks=(240, 256), hub_mat="gunmetal")),
]


def build(i):
    name, kw = VARIANTS[i]
    c = crescent(**kw)
    spr = c.render()
    solid = sum(1 for y in range(H) for x in range(W) if c.S[y][x])
    plated = sum(1 for y in range(H) for x in range(W) if c.S[y][x] and c.parts[max(c.P[y][x], 1) - 1].get("armor"))
    stats = "%d parts  %d tanks  %d guns  plates %d%%" % (
        len(c.parts), sum(1 for p in c.parts if p.get("explosive")), len(c.guns), round(100 * plated / solid))
    return name, spr.tobytes(), mask(c).tobytes(), c.guns, stats


if __name__ == "__main__":
    with Pool(len(VARIANTS)) as pool:
        res = pool.map(build, range(len(VARIANTS)))
    cw, ch = W + W // 2 + 40, H + 30
    sheet = Image.new("RGBA", (cw * 2, ch * ((len(res) + 1) // 2)), (30, 36, 28, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, spr, msk, guns, stats) in enumerate(res):
        spr = Image.frombytes("RGBA", (W, H), spr)
        msk = Image.frombytes("RGBA", (W, H), msk)
        x, y = (i % 2) * cw + 10, (i // 2) * ch + 6
        d.text((x, y), name, fill=(240, 236, 220))
        d.text((x + W + 20, y), stats, fill=(170, 180, 160))
        sheet.alpha_composite(spr, (x, y + 16))
        sheet.alpha_composite(msk.resize((W // 2, H // 2), Image.NEAREST), (x + W + 20, y + 16))
        for gx, gy in guns:
            d.rectangle((x + W + 20 + gx / 2 - 1, y + 16 + gy / 2 - 1, x + W + 20 + gx / 2 + 1, y + 16 + gy / 2 + 1), outline=(255, 40, 40))
        d.text((x + W + 20, y + 24 + H // 2), "tanks = checker, plates = grey,\nguns = red", fill=(150, 160, 140))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs", "sketches", "crescent_variants.png"))
    print("sheet written")
