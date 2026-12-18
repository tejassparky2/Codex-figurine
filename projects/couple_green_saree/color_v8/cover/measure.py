"""Measure the two groom wrist seams on the saree couple (owner 2026-12-19: gold piece for the front hand, white shirt
piece for the back hand, to hide the glue gap). Frame per wrist: c = seam centre, n = arm axis (sleeve -> hand),
u = up-ish, w = n x u. Prints the wrist section size along the axis and what else is near (her arm, his sleeve)."""
import sys, numpy as np, json
R = "projects/couple_green_saree/color_v8/ready/"
b = np.load(R + "final/bride_face3e.npz"); g = np.load(R + "glasses/g_D.npz")
Vb, Fb, cb, lb = b["v"].astype(float), b["f"].astype(np.int64), b["cap"].astype(bool), b["l"].astype(int)
Vg, Fg, cg, lg = g["v"].astype(float), g["f"].astype(np.int64), g["cap"].astype(bool), g["l"].astype(int)
S = np.load("projects/couple_green_saree/color_v8/cover/seam_pts.npy")
WR = {"front": ([-12.8, -18, 125], [-2.7, -4.8, 134.7]), "back": ([28, 12.5, 150.5], [39, 17.8, 156.5])}
out = {}
for nm, (lo, hi) in WR.items():
    lo, hi = np.array(lo), np.array(hi)
    sk = S[(S[:, 3] == 0) & (S[:, :3] > lo).all(1) & (S[:, :3] < hi).all(1), :3]       # skin seam points = the wrist loop
    c = sk.mean(0); _, s, vt = np.linalg.svd(sk - c); n = vt[2]
    hand = Vb[Fb[(lb == 0) & ~cb]].mean(1); hand = hand[np.linalg.norm(hand - c, axis=1) < 8].mean(0)
    if (hand - c) @ n < 0: n = -n
    up = np.array([0, 0, 1.0]); u = up - n * up @ n; u /= np.linalg.norm(u); w = np.cross(n, u)
    print(f"{nm}: seam loop {len(sk)} pts, centre {c.round(2)}, axis n {n.round(3)}, loop flatness {s[2]/np.sqrt(len(sk)):.3f}, loop size {np.ptp((sk-c)@u):.2f} x {np.ptp((sk-c)@w):.2f} mm")
    for t in (-2, -1, -0.5, 0.5, 1, 2, 3):
        for who, V, F, cp in (("groom", Vg, Fg, cg), ("bride", Vb, Fb, cb)):
            FF = F[~cp]; d = (V - c) @ n; P = V[FF].mean(1); near = np.linalg.norm(P - c, axis=1) < 9; FF = FF[near]
            sg = np.sign(d[FF] - t); cr = (sg.min(1) < 0) & (sg.max(1) > 0)
            if not cr.any(): continue
            q = V[FF[cr]].mean(1) - c; uu, ww = q @ u, q @ w; r = np.hypot(uu, ww)
            inner = r < 4.5
            if inner.any(): print(f"   t {t:+.1f} {who}: within 4.5 mm of axis u {uu[inner].min():+.2f}..{uu[inner].max():+.2f} w {ww[inner].min():+.2f}..{ww[inner].max():+.2f};  other geometry 4.5-9 mm: {int((~inner).sum())} faces, nearest at r {r[~inner].min() if (~inner).any() else 0:.2f}")
    out[nm] = dict(c=c.tolist(), n=n.tolist(), u=u.tolist(), w=w.tolist())
json.dump(out, open("projects/couple_green_saree/color_v8/cover/frames.json", "w"), indent=1)
