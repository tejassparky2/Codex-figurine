"""face3: close the eye corners (owner circles 2026-12-15: lower inner + lower outer corner of both eyes).
In front-ish ortho views of each eye, the eye = the connected white+black region through the iris; a 2D closing with
a disk of R mm fills the skin wedges left between the lash end, the white and the lid at the corners (concave notches
only, so it cannot run down the tear trough).  Each filled skin face takes the colour (white or black) that is nearer
in the image.  usage: eye_corners.py in.npz out.npz [R_mm] [--dbg]"""
import sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(r"C:/Users/tejas/Documents/figurines")
for p in ("scripts", "scripts/qa", ""): sys.path.insert(0, str(ROOT / p))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import clay_parts as CP, v8
from qa_az import render as RD
a = [x for x in sys.argv[1:] if not x.startswith("--")]; DBG = "--dbg" in sys.argv
R = float(a[2]) if len(a) > 2 else 0.35; PPM = 110
z = dict(np.load(a[0])); P = CP.load_part(a[0]); L = z["l"].copy(); PROT = z.get("protect", np.zeros(len(L), bool))
E = RD.EmbreeIds(P.V, P.F); hd = v8.heads()["bride"]; y0 = hd["yaw_deg"]
nF = len(L); tot = np.zeros(nF); addw = np.zeros(nF); addb = np.zeros(nF)
yy, xx = np.mgrid[-int(R * PPM):int(R * PPM) + 1, -int(R * PPM):int(R * PPM) + 1]; disk = xx ** 2 + yy ** 2 <= (R * PPM) ** 2
for eye in ("eye_l", "eye_r"):
    c = np.asarray(hd[eye]["iris"])
    for yaw in (y0 - 25, y0, y0 + 25):
        for pitch in (5, -10):
            ids, fr = RD.ortho(E, P, RD.view_dir(yaw, pitch), c, 2.7, 1.7, PPM)
            ok = ids >= 0; lab = np.full(ids.shape, -1); lab[ok] = L[ids[ok]]
            m = (lab == 1) | (lab == 2)
            cc, n = ndi.label(m); ci = cc[ids.shape[0] // 2, ids.shape[1] // 2]
            if ci == 0: print("no eye at centre", eye, yaw, pitch); continue
            eyem = cc == ci
            pad = int(R * PPM) + 2
            cl = ndi.binary_closing(np.pad(eyem, pad), structure=disk)[pad:-pad, pad:-pad]
            add = cl & ~eyem & (lab == 0)
            dw = ndi.distance_transform_edt(~(eyem & (lab == 2))); db = ndi.distance_transform_edt(~(eyem & (lab == 1)))
            np.add.at(tot, ids[ok], 1)
            w = add & (dw <= db); b = add & (db < dw)
            np.add.at(addw, ids[w], 1); np.add.at(addb, ids[b], 1)
frac = (addw + addb) / np.maximum(tot, 1)
sel = (frac >= 0.5) & (L == 0) & ~PROT
neww = sel & (addw >= addb); newb = sel & (addb > addw)
L2 = L.copy(); L2[neww] = 2; L2[newb] = 1
print("corner fill: white %d faces %.3f mm2, black %d faces %.3f mm2" % (neww.sum(), P.area[neww].sum(), newb.sum(), P.area[newb].sum()))
if DBG: L2[neww] = 4; L2[newb] = 5
z["l"] = L2; np.savez(a[1], **z)
