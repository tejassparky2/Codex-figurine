import sys, json, numpy as np
sys.path.insert(0, 'color_r1e'); import r1e
sys.path.insert(0, str(r1e.r1d.ROOT / "projects/couple_gown_sherwani/color_r6")); import r6
fit = json.load(open('color_r1d/work/bride_g4x.npz.json'))
ST = {"right": [57.624, 59.464, 60.964, 62.884], "left": [33.141, 34.821, 36.621, 38.241]}
WR = {"right": [15.0, -31.0, 114.0], "left": [-1.0, -25.5, 112.5]}
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
fa, fb = r6.adjacency(F); C = V[F].mean(1); A = r1e.areas(V, F)
for nm in ("right", "left"):
    f = fit[nm]; a = np.array(f["axis"]); e1 = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1); cp = np.array(f["axis_point_perp"]); cu = np.array([cp @ e1, cp @ e2])
    t = C @ a; r = np.linalg.norm(np.c_[C @ e1, C @ e2] - cu, axis=1)
    ball = np.linalg.norm(C - WR[nm], axis=1) < 8
    print(nm, "groove_r", f["groove_r"], "steps", ST[nm])
    for la, lb in ((3, 0), (4, 0), (3, 4)):
        bd = ball[fa] & ball[fb] & (((L[fa] == la) & (L[fb] == lb)) | ((L[fa] == lb) & (L[fb] == la)))
        tt = (t[fa[bd]] + t[fb[bd]]) / 2; rr = (r[fa[bd]] + r[fb[bd]]) / 2
        far = np.min(np.abs(tt[:, None] - np.array(ST[nm])[None]), 1) > 0.25
        print(f" {la}|{lb} n={bd.sum()} far_from_steps={far.sum()}  t pct", np.percentile(tt, [5, 25, 50, 75, 95]).round(2) if bd.sum() else None,
              " r pct", np.percentile(rr, [5, 50, 95]).round(2) if bd.sum() else None)
        if far.sum():
            h, e = np.histogram(tt[far], bins=np.arange(ST[nm][0]-4, ST[nm][-1]+4, 0.5)); print("   t hist far", list(zip(e[:-1].round(1), h)))
            h, e = np.histogram(rr[far], bins=np.arange(2, 8, 0.5)); print("   r hist far", list(zip(e[:-1].round(1), h)))
