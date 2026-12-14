"""color_v8 s4 hair strands (stage 4, owner "fix ... Haier exges"; coordinator: hair = the WHOLE clay hair object).
His fringe strands hang free over the forehead; their tips and undersides were skin (clay_check: 15 mm2 raised
uncoloured on the groom).  A strand is THIN clay: a ray from just inside a vertex along its inward normal leaves the
solid within THIN mm (strands ~0.5-1.2 mm; the forehead / skull > 10 mm) -- the s4_glasses thickness idea.
Per vertex in the region (this person, above VMIN mm in the head frame, frame excluded): s = thickness - THIN, NaN
elsewhere; conforming cut at s = 0 (a smooth iso-line round each strand root); skin faces with s < 0 that touch the
black hair (grown ring by ring) -> black.  Black never turns to skin here.
usage: s4_strands.py in.npz out.npz [who ...]   -> work/s4_strands.json"""
import sys, json, os
from pathlib import Path
H0 = Path(__file__).resolve().parent
sys.path.insert(0, str(H0)); sys.path.insert(0, str(H0.parents[2] / "scripts"))
import numpy as np, v8, trimesh, meshops
from face_trace import cut_split

THIN = float(os.environ.get("S4S_THIN", "1.4")); CAPD = float(os.environ.get("S4S_CAPD", "0.2")); CAPT = float(os.environ.get("S4S_CAPT", "0.6")); VMIN = {"groom": float(os.environ.get("S4S_VMIN", "4.6")), "bride": 99.0}
z = dict(np.load(sys.argv[1])); OUT = sys.argv[2]; WHO = sys.argv[3:] or ["groom"]
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent", "s4frame") if k in z]
rep = {}
for who in WHO:
    pid = 0 if who == "groom" else 1
    h = v8.heads()[who]; o = np.asarray(h["origin"]); U = np.asarray(h["up"])
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    c = V[F].mean(1)
    reg = (per == pid) & ((c - o) @ U > VMIN[who]) & ~GL & np.isin(L, [v8.SKIN, v8.BLACK])
    vs = np.unique(F[reg])
    tm = trimesh.Trimesh(V, F[(per == pid)], process=False)
    vn = np.zeros((len(V), 3)); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(vn, F[reg, k], fn[reg])
    vn[vs] /= np.maximum(np.linalg.norm(vn[vs], axis=1, keepdims=True), 1e-12)
    org = V[vs] - vn[vs] * 2e-3
    loc, ri, ti = tm.ray.intersects_location(org, -vn[vs], multiple_hits=False)
    t = np.full(len(vs), 50.0); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    s = np.full(len(V), np.nan); s[vs] = t - THIN
    s[np.unique(F[GL])] = np.nan
    extra = [L, per, prot] + [z[k].astype(np.int64) for k in akeys]
    V, F, outa, ncut = cut_split(V, F, s, extra)
    L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
    for kk, arr in zip(akeys, outa[3:]):
        z[kk] = arr
    s = np.concatenate([s, np.zeros(len(V) - len(s))])
    sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
    GL = z["s4frame"].astype(bool) if "s4frame" in z else np.zeros(len(F), bool)
    c = V[F].mean(1)
    thin = (per == pid) & (L == v8.SKIN) & (sf < 0) & ((c - o) @ U > VMIN[who]) & ~GL
    # keep only thin skin connected (through thin faces) to the black hair
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    got = np.zeros(len(F), bool); cur = (L == v8.BLACK) & (per == pid) & ~GL
    for it in range(400):
        nb = np.zeros(len(F), bool)
        m = cur[fa] & thin[fb] & ~got[fb]; nb[fb[m]] = True
        m = cur[fb] & thin[fa] & ~got[fa]; nb[fa[m]] = True
        if not nb.any():
            break
        got |= nb; cur = nb
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    # r2: strand-tip CAPS (hair_edge notches at 3 tips where the strand fuses into the forehead): skin faces within
    #     CAPD mm of the new black whose thickness is < THIN + CAPT -> black
    from scipy.spatial import cKDTree
    cand = (per == pid) & (L == v8.SKIN) & ~got & np.isfinite(sf) & (sf < CAPT) & ((c - o) @ U > VMIN[who]) & ~GL
    caps = np.zeros(len(F), bool)
    if got.any() and cand.any():
        d, _ = cKDTree(c[got]).query(c[cand], distance_upper_bound=CAPD); caps[np.flatnonzero(cand)[np.isfinite(d)]] = True
    got |= caps
    L = L.copy(); L[got] = v8.BLACK
    rep[who] = dict(thin_skin_mm2=round(float(ar[thin].sum()), 3), to_black_mm2=round(float(ar[got].sum()), 3),
                    not_connected_mm2=round(float(ar[thin & ~got].sum()), 3), cut_faces=int(ncut), caps_mm2=round(float(ar[caps].sum()), 4), THIN=THIN, VMIN=VMIN[who])
    print(who, rep[who], flush=True)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(OUT, **z)
json.dump(rep, open(H0 / "work/s4_strands.json", "w"), indent=1)
