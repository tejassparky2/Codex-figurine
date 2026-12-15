"""tseg2 renders: hero, turnaround, coil backs (before | after), exploded assembly with pins and push arrows, tseg2 vs tseg."""
import sys, json, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts", "../../../../scripts/f1"]; import rv, pal
from PIL import Image, ImageDraw, ImageFont
import manifold3d as m3
from pin_holes import place
rv.GREY = 7; OUT = "../renders/"; NM = ("saint", "cobra", "pot"); PRE = sys.argv[1] if len(sys.argv) > 1 else "tseg2/f_"
R = lambda p: (lambda z: (z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64), z["cap"].astype(bool)))(np.load(p))
def asm(parts, moves=None, capcol=None):
    V, F, L, off = [], [], [], 0
    for i, (v, f, l, cap) in enumerate(parts):
        l = l.copy(); 
        if capcol is not None: l[cap] = capcol
        V.append(v + (moves[i] if moves else 0)); F.append(f + off); L.append(l); off += len(v)
    return np.vstack(V), np.vstack(F), np.concatenate(L)
B = [R(f"{PRE}{k}.npz") for k in NM]; A = [R(f"tseg_{k}.npz") for k in NM]; lb = rv.Look(*asm(B), pal.PREVIEW_HEX); la = rv.Look(*asm(A), pal.PREVIEW_HEX)
V = asm(B)[0]; lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
lb.shot(ctr, half, 0, 0, 1100, mode="lit", Hh=1300)[0].save(OUT + "tseg2_hero_front.png")
rv.turnaround(lb, yaws=(0, 90, 180, 270), W=600, Hh=860, mode="lit", centre=ctr, half=half, title="tseg2 ").save(OUT + "tseg2_turnaround.jpg", quality=93)
t = []; HXB = list(pal.PREVIEW_HEX); HXB[pal.BLACK] = "#46464C"; lbb, lab = rv.Look(*asm(B), HXB), rv.Look(*asm(A), HXB)      # black lightened on this sheet only, so the shapes can be seen
for n, l in (("tseg (before)", lab), ("tseg2", lbb)):
    t.append(rv.label(l.shot(ctr, half, 180, 0, 640, mode="lit", Hh=760)[0], f"{n}: back (black shown lighter here)"))
    for s_, y in ((34, 115), (-34, -115)): t.append(rv.label(l.shot(np.array([s_, 5, 60.0]), 26, -y, 18, 640, mode="lit", Hh=760)[0], f"{n}: coil at his {'left' if s_ > 0 else 'right'} hip, from behind"))
rv.grid(t, 3).save(OUT + "tseg2_back.jpg", quality=92)
rows = []
for yaw, el in ((0, 0), (35, 0), (-35, 0), (0, 25)):
    a, b = (l.shot(ctr, 78, yaw, el, 560, mode="lit", Hh=800)[0] for l in (la, lb)); ia, ib = (np.asarray(l.ids(ctr, 78, yaw, el, 560, 800)[0]) for l in (la, lb)); LA, LB = asm(A)[2], asm(B)[2]
    ca, cb = np.where(ia >= 0, LA[np.clip(ia, 0, None)], -1), np.where(ib >= 0, LB[np.clip(ib, 0, None)], -1); d = ca != cb; bl = d & (ca == pal.ORANGE) & (cb == pal.BLACK); m = np.asarray(b.convert("L").convert("RGB")).copy() // 2 + 110; m[d] = (255, 0, 200); m[bl] = (0, 90, 255)
    rows += [rv.label(a, f"tseg yaw{yaw:+d} el{el}"), rv.label(b, f"tseg2 yaw{yaw:+d} el{el}"), rv.label(Image.fromarray(m.astype(np.uint8)), f"blue = coil black {int(bl.sum())} px, pink = other {int((d & ~bl).sum())} of {int((ib >= 0).sum())}")]
rv.grid(rows, 3).save(OUT + "tseg2_vs_tseg.jpg", quality=92)
# exploded: saint forward 55, pot off the saint along the pot axis 28; pins drawn red-violet, 9 mm, half way out of the cobra / saint
pins = json.load(open("tseg2/pins.json")); ex = {"saint": np.array([0, -60.0, 0]), "cobra": np.zeros(3), "pot": np.array([0, -60.0, 0])}; HX = list(pal.PREVIEW_HEX) + ["#20D0D0", "#E020E0"]; CAPC, PINC = len(HX) - 2, len(HX) - 1
pd = -np.array(pins[-1]["axis"]) ; pd = pd if pd[2] > 0 else -pd; ex["pot"] = ex["pot"] + 26 * pd
P = []; mv = []
for k, b in zip(NM, B): P.append(b); mv.append(ex[k])
for p in pins:
    ax = np.array(p["axis"], float); at = np.array(p["at"]); c = place(m3.Manifold.cylinder(9, 0.875, 0.875, 24, True), ax, at).to_mesh(); v = np.asarray(c.vert_properties)[:, :3].astype(float); f = np.asarray(c.tri_verts).astype(np.int64); host = np.array([0, -14.0, 0]) if "cobra" in p["parts"] else ex["saint"] + 10 * pd
    P.append((v, f, np.full(len(f), PINC), np.zeros(len(f), bool))); mv.append(host)
Ve, Fe, Le = asm(P, mv, CAPC); Le[np.isin(Le, [CAPC])] = CAPC; le = rv.Look(Ve, Fe, Le, HX); font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 30); c = (Ve.min(0) + Ve.max(0)) / 2
def cam(shot, pt, ce, h, yaw, el, W, H):
    return None
ims = []
for yaw, el, W in ((48, 24, 1100), (-62, 24, 1100)):
    im = le.shot(c, 92, yaw, el, W, mode="lit", Hh=1150)[0]; ims.append(im)
w = Image.new("RGB", (2 * 1100, 1150 + 150), "white"); [w.paste(i, (j * 1100, 150)) for j, i in enumerate(ims)]; w.save("tseg2/explode_raw.png"); json.dump({"c": c.tolist(), "half": 92}, open("tseg2/explode.json", "w"))
hol = []
for k, yaw in (("saint", 180), ("cobra", 0), ("pot", None)):
    v, f, l, cap = B[NM.index(k)]; l = l.copy(); l[cap] = CAPC; q = rv.Look(v, f, l, HX); ce = (v.min(0) + v.max(0)) / 2
    if k == "pot": hol.append(q.shot(ce, 9, 140, -30, 700, mode="lit", Hh=800)[0])
    else: hol.append(q.shot(ce, 80, yaw, 0, 700, mode="lit", Hh=800)[0])
w = Image.new("RGB", (2100, 800), "white"); [w.paste(i, (j * 700, 0)) for j, i in enumerate(hol)]; w.save("tseg2/holes_raw.png")
