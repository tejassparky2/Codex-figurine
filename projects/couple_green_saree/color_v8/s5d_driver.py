"""color_v8 s5d: whole-body leak windows WITH PER-WINDOW LIMITS (coordinator 4d item 4; the s5 pass without limits was
rejected: jagged edges at z110/z115/z136, a bead row turned red at z150).
Per window of windows.json (s5_crease format), in order, on the current mesh:
  try mode "crease" (s5_crease = min-cut on the clay crease + csmooth), then "csmooth" (S4H_NOCREASE=1: smooth the
  current A|B edge only); the first mode that passes ALL limits is kept, else the window is rejected:
    pair only      : s5_crease changes only A <-> B faces of that person (by construction);
    area           : to_a + to_b <= MAXA mm2;
    components     : the number of A and of B components touching the window ball does not rise;
    roughness      : the A|B boundary length inside the ball does not rise by more than RTOL (a jagged edge is longer);
    gold           : windows whose pair is not gold never touch gold (pair only); bead windows (gold pair) obey the above.
  Skipped by name: the sindoor (red|black at the parting, by design).
usage: s5d_driver.py in.npz out.npz windows.json   -> work/s5d_report.json"""
import sys, os, json, subprocess
from pathlib import Path
H0 = Path(__file__).resolve().parent
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
PY = sys.executable
MAXA = float(os.environ.get("S5D_MAXA", "2.0")); RTOL = float(os.environ.get("S5D_RTOL", "0.02"))
SKIP = ("red_black",)
src, out, wj = sys.argv[1:4]
W = {k: v for k, v in json.load(open(wj)).items() if not k.startswith("_")}


def load(p):
    z = np.load(p); return {k: z[k] for k in ("v", "f", "l", "person")}


def local(m, p, r, pid, la, lb):
    V = m["v"].astype(np.float64); F = m["f"]; L = m["l"]; per = m["person"]
    c = V[F].mean(1); ball = (np.linalg.norm(c - p, axis=1) < r) & (per == pid)
    idx = np.flatnonzero(ball); Fs = F[idx]; Ls = L[idx]
    E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(Fs)), 3)
    key = E[:, 0].astype(np.int64) * len(V) + E[:, 1]; o_ = np.argsort(key); k = key[o_]; same = np.flatnonzero(k[1:] == k[:-1])
    a = fid[o_][same]; b = fid[o_][same + 1]; e = E[o_][same]
    ncomp = {}
    for lab in (la, lb):
        s = Ls == lab; mm = s[a] & s[b]
        nc, cc = connected_components(coo_matrix((np.ones(mm.sum()), (a[mm], b[mm])), shape=(len(Fs), len(Fs))), directed=False)
        ncomp[lab] = int(len(np.unique(cc[s]))) if s.any() else 0
    bd = ((Ls[a] == la) & (Ls[b] == lb)) | ((Ls[a] == lb) & (Ls[b] == la))
    eb = e[bd]; mid = (V[eb[:, 0]] + V[eb[:, 1]]) / 2; inner = np.linalg.norm(mid - p, axis=1) < r * 0.8
    blen = float(np.linalg.norm(V[eb[inner, 0]] - V[eb[inner, 1]], axis=1).sum())
    return ncomp, blen


cur = src; curm = load(cur); rep = {}
tmp = str(H0 / "work/_s5d_tmp.npz")
for name, w in W.items():
    if any(s in name for s in SKIP):
        rep[name] = dict(result="skipped (sindoor at the parting, by design)"); print(name, rep[name], flush=True); continue
    pid = 0 if w["who"] == "groom" else 1; p = np.asarray(w["p"], float); r = float(w.get("half", 1.6)) + 0.4
    la, lb = int(w["a"]), int(w["b"])
    nc0, bl0 = local(curm, p, r, pid, la, lb)
    res = dict(before=dict(comps=nc0, blen=round(bl0, 3)), tries={})
    kept = None
    for mode in ("crease", "csmooth"):
        env = dict(os.environ, S5_REP=str(H0 / "work/_s5d_rep.json"))
        if mode == "csmooth":
            env["S4H_NOCREASE"] = "1"
        subprocess.run([PY, str(H0 / "s5_crease.py"), cur, tmp, wj, name], env=env, capture_output=True, text=True)
        rr = json.load(open(H0 / "work/_s5d_rep.json")).get(name, {})
        area = float(rr.get("to_a_mm2", 0)) + float(rr.get("to_b_mm2", 0))
        if area <= 1e-6:
            res["tries"][mode] = dict(area=0, ok=False, why="no change"); continue
        tm = load(tmp); nc1, bl1 = local(tm, p, r, pid, la, lb)
        why = []
        if area > MAXA: why.append(f"area {area:.2f} > {MAXA}")
        if nc1[la] > nc0[la] or nc1[lb] > nc0[lb]: why.append(f"components {nc0} -> {nc1}")
        if bl1 > bl0 * (1 + RTOL): why.append(f"boundary {bl0:.2f} -> {bl1:.2f} mm")
        res["tries"][mode] = dict(area=round(area, 3), comps=nc1, blen=round(bl1, 3), ok=not why, why=why)
        if not why:
            kept = mode; os.replace(tmp, str(H0 / "work/_s5d_cur.npz")); cur = str(H0 / "work/_s5d_cur.npz"); curm = tm; break
    res["result"] = f"ACCEPTED ({kept})" if kept else "REJECTED"
    rep[name] = res; print(name, json.dumps(res), flush=True)
    json.dump(rep, open(H0 / "work/s5d_report.json", "w"), indent=1)
z = dict(np.load(cur)); np.savez(out, **z)
json.dump(rep, open(H0 / "work/s5d_report.json", "w"), indent=1)
print("S5D_DONE", sum(1 for v in rep.values() if str(v.get("result", "")).startswith("ACC")), "accepted of", len(rep))
