"""j2_crowns.py IN.npz OUT.npz : r8j teeth = whole white CROWNS by clay pieces (FACE_LESSONS M2/M3), port of football_dad_son/color_r1b/b14_crowns10.py
on her mouth (her face frame box U0..U1, V0..V1, in front of H0).  1. pieces split along concave clay creases > CREASE deg; a piece with area < AMAX
and white >= FMIN -> all white (no skin on a crown, last crowns at the corners included); 1b. white in big pieces (white < SPILL) -> skin (white flaps
on the lips / cheek); 2. small skin pieces (< GAPMAX mm2) bordered >= 70 % by white -> white.  Labels only (shape unchanged).
Env: CREASE 10, AMAX 6, FMIN 0.4, SPILL 0.15, GAPMAX 0.6, BOX=u0,u1,v0,v1 (default -5.5,6.8,-12.6,-7.6), H0 -4."""
import sys, os, json, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
E = lambda k, d: float(os.environ.get(k, d))
CREASE, AMAX, FMIN, SPILL, GAPMAX = E("CREASE", 10), E("AMAX", 6), E("FMIN", 0.4), E("SPILL", 0.15), E("GAPMAX", 0.6)
U0, U1, V0, V1 = [float(x) for x in os.environ.get("BOX", "-5.5,6.8,-12.6,-7.6").split(",")]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1); N /= np.maximum(2 * A, 1e-12)[:, None]
o, eu, ev, en = fgrid.frame(); q = C - o; u, v, h = q @ eu, q @ ev, q @ en
box = (u > U0) & (u < U1) & (v > V0) & (v < V1) & (h > E("H0", -4)) & ((L == 0) | (L == 2))
ids = np.nonzero(box)[0]; loc = -np.ones(len(F), np.int64); loc[ids] = np.arange(len(ids)); Fs = F[ids]
Ed = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
o_ = np.lexsort((Ed[:, 1], Ed[:, 0])); Ed = Ed[o_]; fid = fid[o_]; same = (Ed[1:] == Ed[:-1]).all(1); fa = ids[fid[:-1][same]]; fb = ids[fid[1:][same]]
ang = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1))); conc = (((C[fb] - C[fa]) * N[fa]).sum(1) > 0) | (((C[fa] - C[fb]) * N[fb]).sum(1) > 0)
ok = ~(conc & (ang > CREASE))
G = sp.coo_matrix((np.ones(ok.sum() * 2), (np.r_[loc[fa[ok]], loc[fb[ok]]], np.r_[loc[fb[ok]], loc[fa[ok]]])), shape=(len(ids),) * 2)
n, cc = connected_components(G, directed=False); ar = np.bincount(cc, A[ids], n); wa = np.bincount(cc, A[ids] * (L[ids] == 2), n); fr = wa / np.maximum(ar, 1e-12)
crown = (ar < AMAX) & (fr >= FMIN)
CU = E("CORNER", 0)                                # last crowns at the corners that are all skin: small pieces past |u| > CU in the tooth row, touching a crown
if CU:
    uu = np.bincount(cc, A[ids] * u[ids], n) / np.maximum(ar, 1e-12); vv = np.bincount(cc, A[ids] * v[ids], n) / np.maximum(ar, 1e-12); hh = np.bincount(cc, A[ids] * h[ids], n) / np.maximum(ar, 1e-12)
    for it in range(int(E("CIT", 3))):
        ca, cb = cc[loc[fa]], cc[loc[fb]]; t = np.zeros(n, bool); t[ca[crown[cb] & (ca != cb)]] = True; t[cb[crown[ca] & (ca != cb)]] = True
        add = t & ~crown & (ar > E("CMIN", 0.03)) & (ar < 2.0) & (np.abs(uu) > CU) & (vv < E("CV", -8.2)) & (hh > E("CH", -3.0)); crown |= add
        print("corner crowns added", [(round(float(ar[k]), 3), round(float(uu[k]), 2), round(float(vv[k]), 2)) for k in np.flatnonzero(add)])
pick = crown[cc] & (L[ids] == 0); L[ids[pick]] = 2
spill = (ar >= AMAX) & (fr < SPILL); pk2 = spill[cc] & (L[ids] == 2); L[ids[pk2]] = 0
# 2. interdental skin gaps: skin pieces (same-colour connectivity) small and mostly bordered by white
sk = L[ids] == 0; m = (L[fa] == 0) & (L[fb] == 0)
G2 = sp.coo_matrix((np.ones(m.sum() * 2), (np.r_[loc[fa[m]], loc[fb[m]]], np.r_[loc[fb[m]], loc[fa[m]]])), shape=(len(ids),) * 2); n2, c2 = connected_components(G2, directed=False)
a2 = np.bincount(c2, A[ids] * sk, n2); bw = np.zeros(n2); bt = np.zeros(n2)
for x, y in ((fa, fb), (fb, fa)):
    e = (L[x] == 0) & (L[y] != 0); np.add.at(bt, c2[loc[x[e]]], 1); np.add.at(bw, c2[loc[x[e & (L[y] == 2)]]], 1)
gap = (a2 > 0) & (a2 < GAPMAX) & (bw >= 0.7 * np.maximum(bt, 1)) & (bt > 0); pk3 = gap[c2] & sk; L[ids[pk3]] = 2
rep = dict(pieces=int(n), crowns=int(crown.sum()), skin_to_white_mm2=round(float(A[ids[pick]].sum()), 3), white_to_skin_mm2=round(float(A[ids[pk2]].sum()), 3),
           gaps_to_white_mm2=round(float(A[ids[pk3]].sum()), 3),
           filled=[dict(area=round(float(ar[k]), 3), white_before=round(float(fr[k]), 2), uv=[round(float(np.average(u[ids[cc == k]], weights=A[ids[cc == k]])), 2), round(float(np.average(v[ids[cc == k]], weights=A[ids[cc == k]])), 2)])
                   for k in np.unique(cc[pick])],
           spilled=[dict(area=round(float(ar[k]), 3), white_before=round(float(fr[k]), 3), white_mm2=round(float(wa[k]), 3)) for k in np.unique(cc[pk2])])
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[2], **z); print(json.dumps(rep, indent=0)); json.dump(rep, open(sys.argv[2] + ".json", "w"), indent=1)
if os.environ.get("DUMP"):                       # piece map for a look: faces in the box coloured by piece (1..7), the rest 0
    Lp = np.zeros(len(F), np.int16); Lp[ids] = 1 + (cc * 5) % 7; np.savez(os.environ["DUMP"], v=V, f=F.astype(np.int32), l=Lp)
