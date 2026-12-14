"""REJECTED 2026-12-14 (stage 3): the fitted lower lid cut skin into the white near the iris top and ate the lower
corners (renders/s3_e4_wings.jpg); the groom found no corner.  Not in run_v8.sh.
color_v8 e4 (stage 3, row 2): eye-white wing tips at the OUTER corners, as one smooth curve that ends at the corner.
Per eye (lid line v_top(u) from color_v8x lid_envelope on work/frozen_g1out.npz, the curve the planar lash was cut on):
  lower lid  v_bot(u) = quadratic fitted to the bottom of the white over [u_end - 1.5, u_end - 0.35] mm (the tip itself,
             where the wings are, is left out of the fit);
  corner     u_c = where v_bot meets v_top (searched up to 0.4 mm beyond u_end);
  field      s = min(v_top - v, v - v_bot) for u <= u_c, -(u - u_c) beyond;
  corridor   faces within 1.5 mm (in the eye plane) of the corner, labelled WHITE or SKIN only (the lash, the iris and
             every other colour never change), on this person;
  conforming cut at s = 0, then corridor faces: s > 0 -> white, else skin.
usage: e4_wings.py in.npz out.npz [env E4_ENV]  -> work/e4.json"""
import sys, json, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts")); sys.path.insert(0, str(H / "xlib/lib"))
import numpy as np, v8, meshops
import common as C
from face_trace import cut_split

ENV = os.environ.get("E4_ENV", str(H / "work/frozen_g1out.npz")); CORR = 1.5
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
akeys = [k for k in ("parent",) if k in z]
rep = {}
for who, pid in (("groom", 0), ("bride", 1)):
    o = np.asarray(v8.heads()[who]["origin"], float)
    for e in C.lid_envelope(C.crop(ENV, who), who):
        c0, r_, u_ = e["c0"], e["r"], e["u"]
        endu = [(c0 + r_ * e["u0"] - o) @ r_, (c0 + r_ * e["u1"] - o) @ r_]
        sgn = 1.0 if abs(endu[1]) > abs(endu[0]) else -1.0          # +1: outer end is u1
        uend = e["u1"] if sgn > 0 else e["u0"]
        cen = V[F].mean(1); qc = cen - c0; fu, fv = qc @ r_, qc @ u_
        t = sgn * (fu - uend)                                         # <= 0 inside the eye, 0 at the white's end
        near = (per == pid) & (np.linalg.norm(qc, axis=1) < 3.0)
        wf = near & (L == v8.WHITE) & (t > -1.5) & (t < -0.35)
        if wf.sum() < 20:
            continue
        bins = np.floor(t[wf] / 0.03).astype(int)
        ub, vb = [], []
        for b in np.unique(bins):
            mm = bins == b
            ub.append(fu[wf][mm].mean()); vb.append(np.percentile(fv[wf][mm], 2))
        ub, vb = np.array(ub), np.array(vb)
        cb = np.polyfit(ub, vb, 2)
        vtop = lambda uu: np.interp(uu, e["grid"], e["vtop"])
        # corner: first u (moving outward) where v_bot >= v_top
        us = uend + sgn * np.linspace(-1.5, 0.4, 800)
        gap = vtop(us) - np.polyval(cb, us)
        k = np.flatnonzero(gap <= 0)
        k = k[(sgn * (us[k] - uend)) > -0.6]
        if not len(k):
            rep[f"{who} {e['name']}"] = "no corner found"; continue
        uc = us[k[0]]
        vc = float(vtop(uc))
        # vertex field
        q = V - c0; uu, vv = q @ r_, q @ u_
        inside = sgn * (uu - uc) <= 0
        s = np.where(inside, np.minimum(vtop(uu) - vv, vv - np.polyval(cb, uu)), -(sgn * (uu - uc)))
        R = (near & np.isin(L, [v8.WHITE, v8.SKIN]) & (np.hypot(fu - uc, fv - vc) < CORR))
        nv = len(V)
        inR = np.zeros(nv, bool); inR[F[R].ravel()] = True
        bad = np.zeros(nv, bool); bad[F[~np.isin(L, [v8.WHITE, v8.SKIN, v8.BLACK])].ravel()] = True
        sv = np.where(inR & ~bad, s, np.nan)
        V, F, outa, nc = cut_split(V, F, sv, [L, per, prot, R.astype(np.int64)] + [z[k_].astype(np.int64) for k_ in akeys], tmin=0.02)
        L, per, prot, R = outa[0], outa[1].astype(np.int64), outa[2].astype(bool), outa[3].astype(bool)
        for k_, arr in zip(akeys, outa[4:]):
            z[k_] = arr
        sv = np.concatenate([sv, np.zeros(len(V) - len(sv))])
        ok = R & np.isfinite(sv[F]).all(1)
        newl = np.where(sv[F].mean(1) > 0, v8.WHITE, v8.SKIN)
        _, ar = meshops.face_normals_areas(V, F)
        w2s = ok & (L == v8.WHITE) & (newl == v8.SKIN); s2w = ok & (L == v8.SKIN) & (newl == v8.WHITE)
        L[ok] = newl[ok]
        rep[f"{who} {e['name']}"] = dict(outer="u1" if sgn > 0 else "u0", u_end=round(float(uend), 3), u_corner=round(float(uc), 3),
                                         corner_xyz=np.round(c0 + r_ * uc + u_ * vc, 3).tolist(), fit=np.round(cb, 4).tolist(),
                                         cut_faces=int(nc), white_to_skin_mm2=round(float(ar[w2s].sum()), 4),
                                         skin_to_white_mm2=round(float(ar[s2w].sum()), 4))
        print(who, e["name"], rep[f"{who} {e['name']}"], flush=True)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(sys.argv[2], **z)
json.dump(dict(corridor_mm=CORR, eyes=rep), open(H / "work/e4.json", "w"), indent=1)
