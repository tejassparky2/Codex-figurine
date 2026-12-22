import sys, json
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\seated_sweatshirt_mala\color_r1")
import numpy as np, job
for nm in sys.argv[1:]:
    z = np.load(nm); zb = np.load(r"C:\Users\tejas\Documents\figurines\projects\seated_sweatshirt_mala\color_r1d\final_r1d.npz")
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; o_ = z["orig_r1d"]; Lb = zb["l"][o_]; K = z["kind"]
    h = job.head(); c = V[F].mean(1); q = c - h["origin"]; a = q @ h["right"]; b = q @ h["up"]; hn = q @ h["normal"]
    SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
    mc = (np.array(mi["mouth"]["left_uv"]) + np.array(mi["mouth"]["right_uv"])) / 2 * SC
    eyes = (np.abs(np.abs(a) - 8.9) < 5.0) & (np.abs(b - 0.2) < 2.6)
    brows = (np.abs(a) > 1.0) & (np.abs(a) < 16.0) & (b > 1.4) & (b < 8.5)
    mou = (np.abs(a - mc[0]) < 13.0) & (b > mc[1] - 6.0) & (b < mc[1] + 9.5)
    box = (eyes | brows | mou) & (hn > -8)
    A = job.areas(V, F); m = (L != Lb) & ~box
    print(nm, "outside mm2", A[m].sum(), "n", m.sum())
    for i in np.flatnonzero(m)[:: max(1, m.sum() // 12)]:
        print(f"  a {a[i]:.2f} b {b[i]:.2f} hn {hn[i]:.2f} L {Lb[i]}->{L[i]} kind {K[i]} area {A[i]:.4f}")
