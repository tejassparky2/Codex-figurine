"""v5_brows.py IN.npz OUT.npz [--dbg DIR] : brows = the WHOLE sculpted pad (FACE_LESSONS: brows = the sculpted pad only, edge on the
foot crease), traced on the v8 clay.  Ortho view along the pad's normal, 120 px/mm; pad = flood from the seed over relief
(depth minus a 0.7 mm blur) > PAD_T inside a window, holes filled, opened 0.08 mm; + the foot valley half (relief(0.25 mm) < 0,
<= 0.06 mm).  Old black in the window that is not pad -> skin.  Clay not moved."""
import sys, argparse, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg"); ap.add_argument("--pad_t", type=float, default=0.14); ap.add_argument("--only", default=None); ap.add_argument("--rin_t", type=float, default=0.10); ap.add_argument("--trim", action="store_true")
a = ap.parse_args()
z = np.load(a.inp); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
E = RD.EmbreeIds(V, F); C = V[F].mean(1)
nF = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nF /= np.maximum(np.linalg.norm(nF, axis=1, keepdims=True), 1e-12)
PPM = 120
BROWS = {"R": (np.array([-37.85, 0, 124.5]), 4.65, 2.4), "L": (np.array([-26.2, 0, 127.9]), 5.4, 3.1),
         "Rin": (np.array([-34.2, 0, 125.0]), 1.8, 1.4)}   # Rin: her right brow INNER half in the owner's front view (the pad top face)   # centre (x,z), half w, half h
def px(mm): return max(1, int(round(mm * PPM)))
def disk(r): k = 2 * r + 1; return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
rep = {}
for name, (c, hw, hh) in BROWS.items():
    if a.only and name != a.only: continue
    col = (np.abs(C[:, 0] - c[0]) < 0.15) & (np.abs(C[:, 2] - c[2]) < 0.15); c = C[col][np.argmin(C[col][:, 1])].copy()
    n = nF[np.linalg.norm(C - c, axis=1) < 1.5].mean(0); n /= np.linalg.norm(n)
    dvec = RD.view_dir(0, 0) if name == "Rin" else -n            # her right brow: the owner's front view sees the pad's top face
    ids, fr = RD.ortho(E, None, dvec, c, hw + 1, hh + 1, PPM)
    ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
    xs = (np.arange(W) + 0.5) / PPM - (hw + 1); ys = (hh + 1) - (np.arange(H) + 0.5) / PPM; gx, gy = np.meshgrid(xs, ys)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
    T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
    relB = -(dd - ndi.gaussian_filter(dd, 0.7 * PPM)); relS = -(dd - ndi.gaussian_filter(dd, 0.25 * PPM))
    win = (np.abs(gx) <= hw) & (np.abs(gy) <= hh)
    cy, cx = H // 2, W // 2
    reg = (relB > ({'R': 0.10, 'Rin': a.rin_t}.get(name, a.pad_t))) & win & ok
    lab, _ = ndi.label(reg)
    # seed: the largest piece that covers the centre 1 mm disk
    cand = lab[cy - px(0.5):cy + px(0.5), cx - px(0.5):cx + px(0.5)]; ks, cn = np.unique(cand[cand > 0], return_counts=True)
    pad = lab == ks[np.argmax(cn)]
    pad = ndi.binary_fill_holes(pad); pad = cv2.morphologyEx(pad.astype(np.uint8), cv2.MORPH_OPEN, disk(px(0.08))).astype(bool)

    pad = pad | (cv2.dilate(pad.astype(np.uint8), disk(px(0.06))).astype(bool) & (relS < 0))
    lab, _ = ndi.label(pad); pad = lab == np.bincount(lab[lab > 0]).argmax()
    lab_px = np.full(ids.shape, -1, np.int16); lab_px[win] = 0; lab_px[pad] = 1
    sel = ok & (lab_px >= 0); fi = ids[sel]; li = lab_px[sel]
    cnt = np.zeros((len(F), 2), np.int32); np.add.at(cnt, (fi, li), 1); hit = cnt.sum(1) > 0
    # only touch skin/black faces (eyes, hair keep theirs); skin->black only from the pad, black->skin only in the window
    new = cnt.argmax(1).astype(np.int16)
    chg = hit & np.isin(L, [0, 1]) & ~((L == 1) & (new == 0) & (cnt[:, 1] > 0))
    # do not erase the eye's black (lash/iris): only black faces above the pad's lower side can turn skin
    if name == 'Rin' and a.trim: chg = hit & (L == 1) & (new == 0) & (cnt[:, 0] > 0)   # --trim: black above the pad top in this window -> skin
    elif name == 'Rin': chg &= new == 1          # add only
    L[chg] = np.where(new[chg] == 1, 1, 0)
    rep[name] = dict(pad_mm2=round(pad.sum() / PPM / PPM, 2), faces=int(chg.sum()))
    if a.dbg:
        im = cv2.applyColorMap(np.clip((relB + 0.15) / 0.3 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
        ov = im.copy(); ov[pad] = [20, 20, 20]; ov[~win] *= 0.5
        cv2.imwrite(str(Path(a.dbg) / f"v5_{name}.jpg"), np.concatenate([im, ov], 1)[..., ::-1].astype(np.uint8))
print(json.dumps(rep))
np.savez(a.out, **{k: z[k] for k in z.files if k != "l"}, l=L)
