"""How the printed r3 frames sit on the faces: per black frame pixel seen from the front, does the solid continue
into the head (attached) or is there an air gap behind the frame (standing off)?  How proud of the skin is it?"""
import sys
import numpy as np
from scipy import ndimage
from PIL import Image
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\family_70th_birthday\color\glasses_fuse")
import raycam
SS = "C:/Users/tejas/AppData/Local/Temp/claude/593baead25c5560b/b1598c72-b507-4be4-be8a-88c75ece836f/scratchpad/ss/"
z = np.load(SS + "r3.npz"); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)
sc = raycam.scene_of(V, F)
PX = 0.05
def cast(org, d):
    res = sc.run(org.astype(np.float32), np.repeat(np.asarray(d, np.float32)[None], len(org), 0), output=1)
    return res["geomID"] >= 0, res["tfar"].astype(float), res["primID"].astype(np.int64)
for nm, (x0, x1, z0, z1) in {"dad": (-44, -4, 112, 129), "mom": (4, 38, 104, 119)}.items():
    xs = np.arange(x0, x1, PX); zs = np.arange(z1, z0, -PX)
    gx, gz = np.meshgrid(xs, zs)
    org = np.c_[gx.ravel(), np.full(gx.size, -100.0), gz.ravel()]
    d = np.array([0, 1.0, 0])
    h1, t1, p1 = cast(org, d)
    h2, t2, p2 = cast(org + d * (t1 + 1e-3)[:, None], d)          # exit of the first solid
    h3, t3, p3 = cast(org + d * (t1 + t2 + 2e-3)[:, None], d)     # next surface behind
    blk = (h1 & (L[np.maximum(p1, 0)] == 1)).reshape(gx.shape)
    skin = (h1 & (L[np.maximum(p1, 0)] == 0)).reshape(gx.shape)
    T1 = t1.reshape(gx.shape); EX = np.where(h2, t2, np.inf).reshape(gx.shape); GP = np.where(h3, t3, np.inf).reshape(gx.shape)
    # the frame = black pixels near skin pixels (not hair/beard): within 3 mm of skin seen from the front
    near = ndimage.distance_transform_edt(~skin) * PX < 2.5
    fr = blk & near
    lab, n = ndimage.label(fr); sz = ndimage.sum(fr, lab, range(1, n + 1)) * PX * PX
    fr = np.isin(lab, 1 + np.flatnonzero(sz > 5))
    att = fr & (EX > 5.0)
    off = fr & (EX <= 5.0)
    # skin depth around: nearest skin pixel's depth
    idx = ndimage.distance_transform_edt(~skin, return_distances=False, return_indices=True)
    skin_t = T1[tuple(idx)]
    proud = (skin_t - T1)[fr]
    gap = GP[off]
    print(f"{nm}: frame face-on {fr.sum() * PX * PX:.1f} mm2; ATTACHED (solid into the head) {att.sum() / fr.sum() * 100:.0f} %, "
          f"standing off {off.sum() / fr.sum() * 100:.0f} %")
    print(f"   frame stands proud of the nearby skin: median {np.median(proud):.2f} mm, 90 % {np.percentile(proud, 90):.2f}")
    if off.any():
        print(f"   where it stands off: frame depth median {np.median(EX[off]):.2f} mm, air gap behind median {np.median(gap[np.isfinite(gap)]):.2f} mm")
    im = np.full(gx.shape + (3,), 235, np.uint8); im[skin] = (230, 185, 165); im[blk & ~fr] = (60, 60, 60)
    im[att] = (40, 160, 60); im[off] = (220, 30, 30)
    Image.fromarray(im).save(SS + f"../fable/r3_attach_{nm}.png")
