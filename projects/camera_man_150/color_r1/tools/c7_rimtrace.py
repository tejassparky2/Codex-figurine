"""c7_rimtrace.py IN OUT [--dbg DIR]: trace the glasses rim where it lies ON the nose (owner r1d: "trace correctly"): front views (yaw 0,
-25, +25), 150 px/mm, relief = view depth minus a 0.4 mm blur; rim = raised pixels (relief > REL_T) connected to the grey frame pixels,
closed 0.1 mm; faces seen there (>= 50 % of their pixels in some view), skin/black and not protected -> grey."""
import sys, argparse
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg"); ap.add_argument("--rel", type=float, default=0.10)
a = ap.parse_args()
PPM = 150; GREY = 3
z = dict(np.load(a.inp)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
E = RD.EmbreeIds(V, F); hit = np.zeros(len(F)); tot = np.zeros(len(F))
def px(mm): return max(1, int(round(mm * PPM)))
for yaw in (0,):          # +-25 views read the nose silhouette as raised (painted the nose side, r1e try)
    c = np.array([0.0, -40, 116.5]); hw, hh = 6.0, 5.5
    ids, fr = RD.ortho(E, None, RD.view_dir(yaw, 0), c, hw, hh, PPM)
    ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
    xs = (np.arange(W) + 0.5) / PPM - hw; ys = hh - (np.arange(H) + 0.5) / PPM; gx, gy = np.meshgrid(xs, ys)
    P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
    T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
    rel = -(dd - ndi.gaussian_filter(dd, 0.4 * PPM))
    grey = ok & (L[f] == GREY)
    raised = ok & (rel > a.rel)
    lab, _ = ndi.label(raised | grey); keep = np.unique(lab[grey]); rim = np.isin(lab, keep[keep > 0]) & ~grey
    rim = cv2.morphologyEx((rim | grey).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px(0.1) + 1,) * 2)).astype(bool) & ~grey & ok
    np.add.at(tot, f[ok], 1); np.add.at(hit, f[rim], 1)
    if a.dbg:
        im = cv2.applyColorMap(np.clip((rel + 0.3) / 0.6 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
        ov = im.copy(); ov[grey] = [140, 150, 157]; ov[rim] = [255, 0, 255]
        cv2.imwrite(str(Path(a.dbg) / f"c7_{yaw}.jpg"), np.concatenate([im, ov], 1)[..., ::-1].astype(np.uint8))
m = (np.where(tot > 0, hit / np.maximum(tot, 1), 0) >= 0.5) & np.isin(L, [0, 1]) & ~pr
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
L[m] = GREY; print("rim on the nose -> grey:", int(m.sum()), "faces,", round(float(A[m].sum()), 2), "mm2")
z["l"] = L.astype(np.int16); np.savez(a.out, **z)
