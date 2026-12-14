"""REJECTED 2026-12-14 (stage 2, qa_az top spots): the hairline staircase stays (it follows the clay step) and new teeth
appear at his brow/hair junction (renders/s2_c4_24.jpg, s2_c4_48.jpg; 24 and 48 rounds). Kept for the record; not in run_v8.sh.
color_v8 c4 (stage 2, qa_az top spots): the HAIRLINE (skin|black on each head) as a smooth conforming curve, the same
diffusion cut as c3 (below).  Region: each head (14 mm round the head origin, above the c3 chin cut), NOT protected (eye
whites, frame, lash, nath), and outside 4.5 mm of each eye centre and each brow centre (frozen: eyes, lash, brows).
usage: c4_hair.py in.npz out.npz [ITERS]  -> work/c4.json
---- c3 doc ----
color_v8 c3 (stage 2, row 2): clothing borders as SMOOTH conforming curves (not face majority: colour_cleanup's 0.3 mm
ball majority made the cut edges ragged, renders/s2_c2_cmp.jpg).  Per person, below the chin, per label pair (a, b):
  vertex field f = (area of incident a-faces - area of incident b-faces) / incident area, on vertices whose incident
  faces are all a or b (others NaN = fixed: triple junctions, protected faces, other people);
  f smoothed by ITERS rounds of neighbour averaging over the valid vertices (diffusion length ~ SIGMA mm);
  cut conformingly at f = 0 (face_trace.cut_split, tmin 0.02), and every a|b face with all corners valid takes the sign.
Strands narrower than ~2 SIGMA and wiggles shorter than ~4 SIGMA go; the boundary stays a cut curve.
usage: c3_borders.py in.npz out.npz   -> work/c3.json (mm2 changed per pair)"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.sparse import coo_matrix
from face_trace import cut_split

ITERS = int(sys.argv[3]) if len(sys.argv) > 3 else 8
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent",) if k in z]
hd = v8.heads()
PAIRS = {0: [(0, 1)], 1: [(0, 1)]}
fr = json.load(open(H / "work/frames.json"))
EXC = {}
for who, pid in (("groom", 0), ("bride", 1)):
    o, Rr, U, N, D = v8.frame(who)
    EXC[pid] = [np.asarray(fr[who][e], float) for e in ("eye_l_3d", "eye_r_3d")] + \
               [o + Rr * sg * 0.62 * D + U * 0.42 * D for sg in (-1, 1)]
HEAD = {0: np.asarray(hd["groom"]["origin"], float), 1: np.asarray(hd["bride"]["origin"], float)}
CHIN = {0: hd["groom"]["origin"][2] - 10.0, 1: hd["bride"]["origin"][2] - 9.0}
rep = {}
for pid in (0, 1):
    for a, b in PAIRS[pid]:
        c = V[F].mean(1); _, ar = meshops.face_normals_areas(V, F)
        R = (per == pid) & np.isin(L, [a, b]) & ~prot & (c[:, 2] >= CHIN[pid]) & (np.linalg.norm(c - HEAD[pid], axis=1) < 14.0)
        for q in EXC[pid]:
            R &= np.linalg.norm(c - q, axis=1) > 4.5
        if not R.any():
            continue
        nv = len(V)
        # vertex field
        fi = np.repeat(np.arange(len(F)), 3); vi = F.ravel()
        w = np.repeat(ar, 3)
        tot = np.bincount(vi, w, nv)
        inr = np.bincount(vi, w * R[fi], nv)
        sa = np.bincount(vi, w * (R[fi] & (L[fi] == a)), nv)
        valid = (tot > 0) & (np.abs(inr - tot) < 1e-12 * np.maximum(tot, 1))
        if valid.sum() < 10:
            continue
        f = np.where(valid, (2 * sa - inr) / np.maximum(inr, 1e-15), np.nan)
        # neighbour averaging over valid vertices
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = e[valid[e[:, 0]] & valid[e[:, 1]]]
        A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
        A.data[:] = 1.0
        deg = np.asarray(A.sum(1)).ravel()
        g = np.where(valid, f, 0.0)
        for it in range(ITERS):
            g = np.where(valid & (deg > 0), 0.5 * g + 0.5 * (A @ g) / np.maximum(deg, 1), g)
        s = np.where(valid, g, np.nan)
        before = L.copy()
        V, F, outa, nc = cut_split(V, F, s, [L, per, prot] + [z[k].astype(np.int64) for k in akeys], tmin=0.02)
        L, per, prot = outa[0], outa[1].astype(np.int64), outa[2].astype(bool)
        for k, arr in zip(akeys, outa[3:]):
            z[k] = arr
        s = np.concatenate([s, np.zeros(len(V) - len(s))])
        okf = np.isfinite(s[F]).all(1) & np.isin(L, [a, b]) & (per == pid) & ~prot
        sm = s[F].mean(1)
        newl = np.where(sm > 0, a, b)
        # parent-face bookkeeping: compare against the label each new face inherited
        ch = okf & (newl != L)
        _, ar2 = meshops.face_normals_areas(V, F)
        L[okf] = newl[okf]
        rep[f"p{pid} {v8.NAMES[a]}|{v8.NAMES[b]}"] = {"valid_vertices": int(valid.sum()), "cut_faces": int(nc),
                                                      "changed_mm2": round(float(ar2[ch].sum()), 3)}
        print(pid, v8.NAMES[a], v8.NAMES[b], rep[f"p{pid} {v8.NAMES[a]}|{v8.NAMES[b]}"], flush=True)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(sys.argv[2], **z)
json.dump({"iters": ITERS, "pairs": rep}, open(H / "work/c4.json", "w"), indent=1)
