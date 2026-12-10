import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
src = (HERE / "a3d_lash.py").read_text(encoding="utf-8").split("# ---------------------------------------------------------------- apply")[0]
src = src.replace('open("a3d_lash.json", "w")', 'open("a3e_design_tmp.json", "w")').replace("renders/a3d_dbg_design.png", "renders/a3e_dbg_design.png")
os.environ["STAGE"] = "apply"; g_ = {"__file__": str(HERE / "a3d_lash.py"), "__name__": "x"}
exec(compile(src, "d", "exec"), g_)
eyes, G, hmap, S_lash, o, eu, ev, en = (g_[k] for k in ("eyes", "G", "hmap", "S_lash", "o", "eu", "ev", "en"))
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load("figure_a3e.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); lb = z["l"].astype(int)
cF = V[F].mean(1); rel = cF - o; a = rel @ eu; b = rel @ ev; hP = rel @ en
eL = eyes["eye_L"]; ic = eL["ic"]
win = (np.hypot(a - ic[0], b - ic[1]) < 12)
idx = np.flatnonzero(win); Vi = V; Fw = F[idx]; cw = cF[idx]
def ff(img, fill=9.0): return hmap.sample(img, G, V[Fw.ravel()], fill).reshape(-1, 3).mean(1)
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0); hmv = hmap.sample(hm, G, cw, -99.0); dep = hmv - hP[idx]
fLash, fS, fI, fC, fd = ff(S_lash), ff(eL["S"]), ff(eL["S_iris"]), ff(eL["S_catch"]), ff(eL["dball"])
ar = np.linalg.norm(np.cross(V[Fw[:, 1]] - V[Fw[:, 0]], V[Fw[:, 2]] - V[Fw[:, 0]]), axis=1) / 2
lw = lb[idx]
# skin faces inside the iris circle +0.3 / in the opening
s_ = (lw == 0) & (fS < 0.3)
print("skin near/in L opening: n", s_.sum(), "area", ar[s_].sum().round(3))
for nm_, m in (("in iris circle", s_ & (fI < 0)), ("fS<0 not iris", s_ & (fS < 0) & (fI >= 0)), ("0<=fS<0.3", s_ & (fS >= 0))):
    print(nm_, m.sum(), ar[m].sum().round(3), "depth q", np.round(np.quantile(dep[m], [0, .5, .9, 1]), 2) if m.any() else "", "fI q", np.round(np.quantile(fI[m], [0, .5, 1]), 3) if m.any() else "")
# black components in L window (not in iris circle)
bm = (lw == 1) & (fI >= 0) & (fd < 6)
ids = np.flatnonzero(bm); vf = coo_matrix((np.ones(3 * len(ids)), (Fw[ids].ravel(), np.repeat(np.arange(len(ids)), 3))), shape=(len(V), len(ids))).tocsr()
_, labc = connected_components(vf.T @ vf, directed=False)
for c in np.unique(labc):
    f_ = ids[labc == c]; A_ = ar[f_].sum()
    print(f"comp {c}: n {len(f_)} area {A_:.3f} a {a[idx][f_].mean():.2f} b {b[idx][f_].mean():.2f} lash_in {np.mean(fLash[f_] < 0):.2f} depth_med {np.median(dep[f_]):.2f} fd {np.median(fd[f_]):.2f}")
