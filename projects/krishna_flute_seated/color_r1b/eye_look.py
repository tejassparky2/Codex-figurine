"""r1b T0 eyes: per eye height map at 80 px/mm (head frame), relief (opening r 0.8, ball 4) and roughness
(S1 0.06, S2 0.08) next to the d1 labels -> check/eye_look.png, work/eye_<e>.npz"""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
z, V, F, L = r.load(r.WB / "d1.npz")
c = V[F].mean(1); a, b, hh = r.abh(c)
s4 = json.load(open(r.R1 / "work/s4.json"))
PPM = 80; rows = []
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
for e in ("eye_l", "eye_r"):
    ia, ib = s4["eyes"][e]["iris_centre_ab"]
    keep = (np.abs(a - ia) < 6) & (np.abs(b - ib) < 6) & (hh > -6)
    rr = r.RL.relief(V, F, (ia, ib), 3.6, PPM, rad=0.8, ball=4.0, keep=keep)
    g = rr["g"]; ok = g["fid"] >= 0; H = rr["h"]
    idx = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    Hn = np.where(ok, H, np.nan)[tuple(idx)]
    R = ndi.gaussian_filter(np.abs(Hn - ndi.gaussian_filter(Hn, 0.06 * PPM)), 0.08 * PPM); R[~ok] = 0
    np.savez_compressed(r.WB / f"eye_{e}.npz", H=H, rel=rr["rel"], R=R, fid=g["fid"], a=g["a"], b=g["b"])
    lab = np.full(ok.shape + (3,), 255, np.uint8); lab[ok] = pal[L[g["fid"][ok]]]
    rel = np.nan_to_num(rr["rel"], nan=0)
    i1 = (np.clip(rel / 0.4, 0, 1) * 255).astype(np.uint8); i2 = (np.clip(R / 0.03, 0, 1) * 255).astype(np.uint8)
    # shaded height
    gy, gx = np.gradient(Hn); sh = (np.clip(0.5 + (gx - gy) * PPM * 0.15, 0, 1) * 255).astype(np.uint8)
    rows.append(np.concatenate([np.stack([sh] * 3, -1), np.stack([i1] * 3, -1), np.stack([i2] * 3, -1), lab], 1))
Image.fromarray(np.concatenate(rows, 0)).save(r.CK / "eye_look.png")
