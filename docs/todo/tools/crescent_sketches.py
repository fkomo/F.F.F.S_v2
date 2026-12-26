"""Variations of the Crescent, drawn before it was built (tools/gen_boss.py makes the one in the game):
python docs/todo/tools/crescent_sketches.py [a|d] -> docs/todo/sketches/crescent_variants.png
(first round) or crescent_d_variants.png (twin-arc round, the default).
One configurable builder; the drawing helpers, canvas size (560x250) and sheet parts come from
boss_sketches.py. Front = bottom: the horns point at the player."""
import os
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw
from boss_sketches import Cv, turret, tank, slab, mx, sym, mask, W, H, C, REPO  # and with it the way to tools/
from gen_ships import box, pol, arc_poly


def crescent(CY=390, r0=300, r1=380, half=42, tip=(34, 236), mat="teal", trim="crimson", glow="ember",
             n_eng=3, tanks=(244, 258), fork=False, twin=None, pods=None, segments=0, spear=False,
             hub="pod", hub_mat="gunmetal", plates="horns", inner=None, cmd="hub", horns_on="outer"):
    """CY/r0/r1/half: the arc (centre below the sprite, inner/outer radius, half its span in
    degrees). tip: the left horn's point. tanks: angles (left side, mirrored) along the arc.
    fork: horns split in two prongs. twin: (r0, r1) of a second, inner gun arc tied on by struts.
    pods: radius of engine nacelles hung behind the arc on pylons (tanks move into them).
    segments: the arc is cut into this many blocks per side, chained by narrow bridges.
    spear: a long spine with a cannon reaching forward between the horns.
    inner: extra arcs in front of the main one, outermost first, each a dict: r0, r1, half, cy,
    struts / guns / tanks (degrees from the centre line, mirrored), mat. Each hangs on the arc
    behind it by its struts plus a centre strut (or the keel). cmd: where the command module sits:
    "hub" (the centre pod), "outer" / "inner" (set into the main / first inner arc) or "keel" (a
    spine tying all arcs together). horns_on: "outer" or "inner" (the horns grow from the first
    inner arc)."""
    if twin:
        inner = [dict(r0=twin[0], r1=twin[1])]
    inner = [dict(dict(half=half - 8, cy=CY, struts=(half - 28, half - 12), guns=(half - 22,), tanks=(), mat=hub_mat), **a)
             for a in (inner or [])]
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
    arcs = [[c.part("arc%d_l" % k, parent="hub"), c.part("arc%d_r" % k, parent="hub")] for k in range(len(inner))]
    hpar = ("arc0_l", "arc0_r") if horns_on == "inner" and inner else (outer_l, outer_r)
    hn = [c.part("horn_l", parent=hpar[0]), c.part("horn_r", parent=hpar[1])]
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
    itk = [[c.part("tank_a%d_%d" % (k, i), parent="arc%d_%s" % (k, "lr"[i % 2]), explosive=20) for i in range(len(a["tanks"]) * 2)]
           for k, a in enumerate(inner)]

    # --- shapes
    if horns_on == "inner" and inner:
        f = inner[0]
        po, pi = pol(C, f["cy"], f["r1"], 270 - f["half"]), pol(C, f["cy"], f["r0"], 270 - f["half"])
    else:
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
    back = (CY, r0)  # the arc each inner arc hangs from: (centre y, inner radius)
    for f in inner:
        c.add("poly", arc_poly(f["r0"], f["r1"], 270 - f["half"], 270 + f["half"], C, f["cy"], 24), f["mat"], 4, 7)
        for d in tuple(f["struts"]) + (() if cmd == "keel" else (0,)):
            for a in {270 - d, 270 + d}:
                c.add("line", [pol(C, f["cy"], f["r1"] - 2, a), pol(C, back[0], back[1] + 4, a)], "steel", 3, 2, width=8)
        for a in range(int(270 - f["half"]) + 3, int(270 + f["half"]), 6):
            c.groove([pol(C, f["cy"], f["r0"] + 3, a), pol(C, f["cy"], f["r1"] - 3, a)], 0.7)
        back = (f["cy"], f["r0"])
    if cmd == "keel":
        yk = (inner[-1]["cy"] - inner[-1]["r0"] + 8) if inner else CY - r0 + 40
        c.add("poly", sym([(C, CY - r1 + 10), (C - 16, CY - r1 + 20), (C - 13, yk - 6), (C, yk + 6)]), hub_mat, 5, 6)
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
    back = (CY, r0)
    for k, f in enumerate(inner):
        for side, sg in ((0, -1), (1, 1)):
            c.assign("poly", arc_poly(f["r0"] - 3, f["r1"] + 3, 270 + sg * 8, 270 + sg * (f["half"] + 4), C, f["cy"], 10), arcs[k][side])
            for d in f["struts"]:
                a = 270 + sg * d
                c.assign("line", [pol(C, f["cy"], f["r1"] - 2, a), pol(C, back[0], back[1] + 3, a)], arcs[k][side], width=9)
        back = (f["cy"], f["r0"])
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
            edge = [(g[0][0] * .7 + g[1][0] * .3, g[0][1] * .7 + g[1][1] * .3), (g[2][0] * .7 + g[1][0] * .3, g[2][1] * .7 + g[1][1] * .3)]
            band = [edge[0], g[1], edge[1]]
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
    for k, f in enumerate(inner):
        rm = (f["r0"] + f["r1"]) / 2
        for i, d in enumerate(f["tanks"]):
            for side, sg in ((0, -1), (1, 1)):
                tank(c, *pol(C, f["cy"], rm, 270 + sg * d), 11, 8, glow, itk[k][i * 2 + side])
        for d in f["guns"]:
            for side, sg in ((0, -1), (1, 1)):
                x, y = pol(C, f["cy"], rm, 270 + sg * d)
                turret(c, x, y, 7, "steel", arcs[k][side], length=16)
    if hub == "ring":
        c.add("ellipse", box(C, top + 34, 30), hub_mat, 4, 10, "dome", solid=True)
    if cmd == "hub":
        cy = top + 34 if not spear else top + 40
        c.add("ellipse", box(C, cy, 13, 17), "glass", 4, 6, "dome", solid=False)
        c.post.append(("ellipse", box(C, cy, 14, 18), ck))
        turret(c, C, cy + 26 if not spear else 210, 10, "steel", tu, length=22 if not spear else 30)
        return c.finish()
    last = inner[-1] if inner else dict(cy=CY, r0=r0, r1=r1)
    if cmd == "outer":
        cy = CY - (r0 + r1) / 2
    elif cmd == "inner":
        cy = inner[0]["cy"] - (inner[0]["r0"] + inner[0]["r1"]) / 2
    else:  # keel: between the main arc and the first inner one
        cy = (CY - r0 + (inner[0]["cy"] - inner[0]["r1"] if inner else CY - r0 + 60)) / 2
    c.add("ellipse", box(C, cy, 14, 10), "glass", 4, 5, "dome", solid=False)
    c.post.append(("ellipse", box(C, cy, 15, 11), ck))
    ty = last["cy"] - (last["r0"] + last["r1"]) / 2 if cmd != "inner" or len(inner) > 1 else CY - (r0 + r1) / 2
    turret(c, C, ty + (8 if cmd == "keel" else 0), 10, "steel", tu, length=22)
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


D = dict(CY=400, r0=340, r1=384, half=42, tip=(40, 230), mat="violet", trim="crimson", glow="magenta",
         tanks=(240, 256), hub="none", hub_mat="gunmetal")
VARIANTS_D = [
    ("D1  No pod: command set into the main arc", dict(D, cmd="outer", inner=[dict(r0=278, r1=308)])),
    ("D2  Keel spine ties both arcs", dict(D, mat="teal", trim="gold", glow="acid", cmd="keel",
                                          inner=[dict(r0=276, r1=306, struts=(26,))])),
    ("D3  Horns grow from the gun arc", dict(D, mat="steel", trim="crimson", glow="ember", half=34, tip=(30, 242),
                                             horns_on="inner", cmd="outer", tanks=(244, 258),
                                             inner=[dict(r0=270, r1=302, half=46, struts=(14, 32), guns=(24, 40))])),
    ("D4  Ladder: many thin struts, close arcs", dict(D, mat="gunmetal", trim="teal", glow="plasma", hub_mat="steel", cmd="inner",
                                                     inner=[dict(r0=300, r1=328, struts=(8, 18, 28), guns=(13, 33))])),
    ("D5  Three arcs: engines, fuel, guns", dict(D, mat="ivory", trim="crimson", glow="ember", tanks=(), cmd="outer",
                                                inner=[dict(r0=300, r1=326, tanks=(14, 30), guns=(), struts=(22,)),
                                                       dict(r0=246, r1=270, half=32, struts=(10, 24), guns=(6, 20))])),
    ("D6  Fuel up front on a long-strut arc", dict(D, mat="obsidian", trim="crimson", glow="red", tanks=(), cmd="keel", hub_mat="steel",
                                                  inner=[dict(r0=236, r1=266, half=34, struts=(30,), tanks=(10, 24), guns=(17, 31))])),
    ("D7  Flat gun bar under the arc", dict(D, mat="gold", trim="crimson", glow="plasma", hub_mat="obsidian", cmd="outer",
                                           inner=[dict(r0=520, r1=548, half=17, cy=700, struts=(7, 14), guns=(3, 10, 16))])),
    ("D8  Forked horns, command in the gun arc", dict(D, mat="steel", trim="gold", glow="acid", fork=True, tip=(36, 240), cmd="inner",
                                                     inner=[dict(r0=280, r1=310, guns=(14, 30))])),
]
SETS = {"a": (VARIANTS, "crescent_variants.png"), "d": (VARIANTS_D, "crescent_d_variants.png")}


def build(args):
    which, i = args
    name, kw = SETS[which][0][i]
    c = crescent(**kw)
    spr = c.render()
    solid = sum(1 for y in range(H) for x in range(W) if c.S[y][x])
    plated = sum(1 for y in range(H) for x in range(W) if c.S[y][x] and c.parts[max(c.P[y][x], 1) - 1].get("armor"))
    stats = "%d parts  %d tanks  %d guns  plates %d%%" % (
        len(c.parts), sum(1 for p in c.parts if p.get("explosive")), len(c.guns), round(100 * plated / solid))
    return name, spr.tobytes(), mask(c).tobytes(), c.guns, stats


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "d"  # variant set: a (first round) or d (twin-arc round)
    variants, out = SETS[which]
    with Pool(len(variants)) as pool:
        res = pool.map(build, [(which, i) for i in range(len(variants))])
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
    sheet.save(os.path.join(REPO, "docs", "todo", "sketches", out))
    print("sheet written")
