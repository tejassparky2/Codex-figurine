"""color_r1f f4: visible iris as SEEN in renders, r1e vs r1f: iris faces (eye black inside the f1 opening mask) are
recoloured white in a second render; the pixels that change = the visible iris.  Same camera scale for both eyes, so
L/R pixel areas compare directly.  Views: face yaw 0, bust front (owner view), face yaw +-35.
out: work/f4.json.  usage: f4_view_area.py"""
import sys, json
from pathlib import Path
HF = Path(__file__).resolve().parent
sys.path.insert(0, str(HF.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv  # noqa: E402

BK, WH = 1, 2
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]; FY = h["yaw"]
M = np.load(HF / "work/f1_masks.npz")


def iris_faces(V, F, L, K, which):
    c = V[F].mean(1); q = c - o; a, b, hn = q @ eu, q @ ev, q @ en
    out = np.zeros(len(F), bool)
    for e in ("eye_l", "eye_r"):
        A2, B2, wa = M[f"{e}_A2"], M[f"{e}_B2"], M[f"{e}_white_all"]
        R, ca, cb = M[f"{e}_{which}"]
        da = A2[0, 1] - A2[0, 0]; db = B2[1, 0] - B2[0, 0]
        j = np.round((a - A2[0, 0]) / da).astype(int); i = np.round((b - B2[0, 0]) / db).astype(int)
        inb = (i >= 0) & (i < wa.shape[0]) & (j >= 0) & (j < wa.shape[1]) & (hn > -6)
        m = np.zeros(len(F), bool); m[inb] = wa[i[inb], j[inb]]
        out |= m & (K == 1) & (L == BK) & (np.hypot(a - ca, b - cb) < R + 0.1)
    return out


rep = {}
for tag, path, which in (("r1e", HF.parent / "color_r1e/final_r1e.npz", "old"), ("r1f", HF / "final_r1f.npz", "new")):
    z = np.load(path); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); K = z["kind"].astype(np.int64)
    ir = iris_faces(V, F, L, K, which)
    lk1 = rv.Look(V, F, L)
    rep[tag] = {}
    for nm, yy in (("face_yaw0", FY), ("owner_view_bust_front", 0.0), ("face_yaw+35", FY + 35), ("face_yaw-35", FY - 35)):
        px = {}
        for e in ("eye_l", "eye_r"):
            pc = np.asarray(h[e]["iris"], float)
            ids = np.asarray(lk1.ids(pc, 4.5, yy, 0, 900, Hh=500)[0]).astype(np.int64)
            okk = (ids >= 0) & (ids < len(F))
            px[e] = int(ir[ids[okk]].sum())
        ppm = 900 / 9.0
        rep[tag][nm] = {"eye_l_mm2": round(px["eye_l"] / ppm ** 2, 3), "eye_r_mm2": round(px["eye_r"] / ppm ** 2, 3),
                        "diff_pct": round(abs(px["eye_l"] - px["eye_r"]) / max(min(px.values()), 1) * 100, 2)}
    print(tag, json.dumps(rep[tag]), flush=True)
json.dump(rep, open(HF / "work/f4.json", "w"), indent=1)
