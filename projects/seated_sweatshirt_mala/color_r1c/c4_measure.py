"""color_r1c c4 (= color_r1b/b4_measure.py, r1b vs r1c, same grids):
color_r1b b4: measure the result on a head-frame grid (r1 tools relief / eyefit grids), before (final_r1) vs after
(final_r1b): brow width along the length (vs the art), moustache thickness along the mouth chord, iris outline
roundness (radius std / max deviation of the iris boundary from its fitted circle) and white specks below the iris.
out: work/b4.json"""
import sys, json
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import relief as RLF  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

h = job.head(); SC = job.s0()["scale"]
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
BK, WH = 1, 2
out = {}


def along(mask, A2, B2, step=0.25):
    ys, xs = np.nonzero(mask)
    P = np.c_[A2[ys, xs], B2[ys, xs]]; mu = P.mean(0)
    U = np.linalg.svd(P - mu, full_matrices=False)[2]
    t = (P - mu) @ U[0]; p = (P - mu) @ U[1]
    b = np.floor((t - t.min()) / step).astype(int); nb = b.max() + 1
    lo = np.full(nb, np.inf); hi = np.full(nb, -np.inf)
    np.minimum.at(lo, b, p); np.maximum.at(hi, b, p)
    w = hi - lo
    return {"length_mm": round(float(t.max() - t.min()), 2), "width_median_mm": round(float(np.median(w)), 3),
            "width_max_mm": round(float(w.max()), 3), "width_every_mm": [round(float(x), 2) for x in w[::4]]}


for tag, path in (("r1b", HB.parent / "color_r1b/final_r1b.npz"), ("r1c", HB / "final_r1c.npz")):
    z = np.load(path); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    r = {}
    rb = RLF.relief(V, F, (1.2, 4.8), 16.5, 40, rad=1.5, ball=8.0)
    g = rb["g"]; A2, B2 = g["a"], g["b"]; fid = g["fid"]; ok = fid >= 0
    bz = np.zeros(A2.shape, bool)
    for b in ("brow_l", "brow_r"):
        bd = mi[b]["band"]; ax = np.array(bd["axis"]); cen = np.array(bd["centre"]) * SC
        q0 = A2 - cen[0]; q1 = B2 - cen[1]; s_ = q0 * ax[0] + q1 * ax[1]; t_ = -q0 * ax[1] + q1 * ax[0]
        bz |= (s_ > bd["u0"] * SC - 0.8) & (s_ < bd["u1"] * SC + 0.8) & (np.abs(t_) < 2.6)
    bz &= B2 > 1.4
    blk = ok & (L[np.maximum(fid, 0)] == BK) & bz
    lb, n = ndi.label(blk); sz = ndi.sum(np.ones_like(lb), lb, range(1, n + 1))
    for side, sel in (("brow_img_left", A2 < 1.6), ("brow_img_right", A2 >= 1.6)):
        ids = [i + 1 for i in range(n) if sz[i] > 200 and (sel & (lb == i + 1)).sum() > 0.5 * sz[i]]
        if ids:
            m = np.isin(lb, ids)
            r[side] = along(m, A2, B2); r[side]["projected_mm2"] = round(float(m.sum()) / 40 ** 2, 2)
    mo = mi["mouth"]; mL = np.array(mo["left_uv"]) * SC; mR = np.array(mo["right_uv"]) * SC; mc = 0.5 * (mL + mR)
    rm = RLF.relief(V, F, (mc[0], mc[1] + 1.5), 12.5, 50, rad=1.2, ball=8.0)
    g = rm["g"]; A3, B3 = g["a"], g["b"]; fid = g["fid"]; ok = fid >= 0
    ch = mL[1] + (mR[1] - mL[1]) * (A3 - mL[0]) / (mR[0] - mL[0])
    mz = (A3 > min(mL[0], mR[0]) - 4.5) & (A3 < max(mL[0], mR[0]) + 4.5) & (B3 > ch - 4.0) & (B3 < ch + 6.5)
    m = ok & (L[np.maximum(fid, 0)] == BK) & mz
    lb, n = ndi.label(m); sz = ndi.sum(np.ones_like(lb), lb, range(1, n + 1))
    m = lb == 1 + int(np.argmax(sz))
    du = (mR - mL) / np.linalg.norm(mR - mL); dv = np.array([-du[1], du[0]]) * (1 if du[0] > 0 else -1)
    Uu = (A3 - mc[0]) * du[0] + (B3 - mc[1]) * du[1]; Vv = (A3 - mc[0]) * dv[0] + (B3 - mc[1]) * dv[1]
    ub = np.floor((Uu[m] + 15) / 0.5).astype(int); lo = np.full(60, np.inf); hi = np.full(60, -np.inf)
    np.minimum.at(lo, ub, Vv[m]); np.maximum.at(hi, ub, Vv[m])
    okb = np.isfinite(lo)
    r["moustache"] = {"projected_mm2": round(float(m.sum()) / 50 ** 2, 2),
                      "span_u_mm": [round(float(Uu[m].min()), 2), round(float(Uu[m].max()), 2)],
                      "thickness_per_0.5mm_mm": [round(float(x), 2) for x in (hi - lo)[okb]],
                      "thickness_median_mm": round(float(np.median((hi - lo)[okb])), 3),
                      "lowest_below_corner_chord_mm": round(float(-Vv[m].min()), 3)}
    out[tag] = r
    print(tag, json.dumps(r), flush=True)
json.dump(out, open(HB / "work/c4.json", "w"), indent=1)
