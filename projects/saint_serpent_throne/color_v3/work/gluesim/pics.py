"""assembled front: nominal, worst case (saint standing 0.2 mm open + sag), next to the art; run in work/"""
import sys, numpy as np
sys.path[:0] = [".", "tools", "../../../../scripts"]; import rv, pal
from PIL import Image
rv.GREY = 7
R = lambda p: (lambda z: (z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)))(np.load(p))
def asm(ps, mv=None):
    V, F, L, o = [], [], [], 0
    for i, (v, f, l) in enumerate(ps): V.append(v + (mv[i] if mv else 0)); F.append(f + o); L.append(l); o += len(v)
    return np.vstack(V), np.vstack(F), np.concatenate(L)
old = [R(f"tseg2/f_{k}.npz") for k in ("saint", "cobra", "pot")]; new = [R("gluesim/m_saint.npz"), old[1], R("gluesim/g_pot.npz")]
d = np.array([0, -.2, 0]); A = asm(old); B = asm(new); C = asm(new, [d, np.zeros(3), d + np.array([-.12, -.07, .14])]); lo, hi = B[0].min(0), B[0].max(0); ctr = (lo + hi) / 2; half = (hi[2] - lo[2]) / 2 * 1.04
la, lb, lc = (rv.Look(*q, pal.PREVIEW_HEX) for q in (A, B, C)); W, H = 1000, 1180
b = lb.shot(ctr, half, 0, 0, W, mode="lit", Hh=H)[0]; c = lc.shot(ctr, half, 0, 0, W, mode="lit", Hh=H)[0]
for n, l, M in (("new vs sent file", lb, B), ("0.2 mm open vs sent file", lc, C)):
    for yaw in (0, 35, -35):
        i0, i1 = np.asarray(la.ids(ctr, half, yaw, 0, 1600, 1900)[0]), np.asarray(l.ids(ctr, half, yaw, 0, 1600, 1900)[0]); c0, c1 = np.where(i0 >= 0, A[2][np.clip(i0, 0, None)], -1), np.where(i1 >= 0, M[2][np.clip(i1, 0, None)], -1); print(n, "yaw", yaw, "changed colour pixels", int((c0 != c1).sum()), "of", int((i0 >= 0).sum()), f"= {100*(c0!=c1).sum()/(i0>=0).sum():.3f} %")
art = Image.open("../../approved/saint_coils_v3_front.png").convert("RGB"); a = np.asarray(art).min(2) < 235; ys, xs = np.where(a); art = art.crop((xs.min() - 12, ys.min() - 12, xs.max() + 12, ys.max() + 12)); k = min(W / art.width, H / art.height); art = art.resize((int(art.width * k), int(art.height * k)), Image.LANCZOS); ca = Image.new("RGB", (W, H), "white"); ca.paste(art, ((W - art.width) // 2, (H - art.height) // 2))
rv.grid([rv.label(ca, "approved art"), rv.label(b, "glued: closed fully"), rv.label(c, "glued: worst case, 0.2 mm open")], 3).save("../renders/glue_front_vs_art.jpg", quality=92)
t = []
for nm, p, h, yaw, el in (("his right hem / seat", (-30, -30, 20), 16, 0, 0), ("his left hem / seat", (30, -30, 20), 16, 0, 0), ("pot + elbow", (-34, -15, 58), 14, 0, 0), ("his left shoulder / snakes", (28, 5, 92), 16, 0, 0)):
    for n, l in (("closed", lb), ("0.2 mm open", lc)): t.append(rv.label(l.shot(np.array(p, float), h, yaw, el, 620, mode="lit", Hh=560)[0], f"{nm}: {n}"))
rv.grid(t, 4).save("../renders/glue_seams_close.jpg", quality=92)
