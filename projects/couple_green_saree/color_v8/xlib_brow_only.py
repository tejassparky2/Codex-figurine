"""color_v8: brow-ONLY IoU vs the art in the color_v8x scorer frame.  The scorer's "brows" set also holds the temple
hair pieces inside the brow roi (vertical lenses at both outer ends, renders/s2_brow_diff_hybD_b4.png); hybD repaints
them (its m4/m9 hairline), a brow-only change cannot.  Here only the art components that are wider than tall (the two
brow arcs) count, inside their 0.3 mm dilation.  usage: xlib_brow_only.py crop.npz [crop2.npz ...]"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H / "xlib/lib"))
import numpy as np, common as C
from scipy import ndimage as ndi
who = "bride"
z = np.load(C.X / f"base/artcls_{who}.npz"); acls = z["cls"]; R = z["R"]
for p in sys.argv[1:]:
    d = C.load(p); C.fixed_mask(d, who); lk = C.look(d)
    lab, ids, cam = C.label_image(lk, d, who)
    rois = C.feature_rois(R, lab.shape, C.PPM_FRONT)
    m = C.feature_sets(np.where(lab >= 0, lab, -1), rois)["brows"]
    art = C.feature_sets(np.where(lab >= 0, acls, -1), rois)["brows"]
    la, na = ndi.label(art); keep = np.zeros_like(art)
    for k, sl in enumerate(ndi.find_objects(la), 1):
        if (sl[1].stop - sl[1].start) > (sl[0].stop - sl[0].start):
            keep |= la == k
    zone = ndi.binary_dilation(keep, iterations=int(0.3 * C.PPM_FRONT))
    mm = m & zone
    iou = (mm & keep).sum() / max((mm | keep).sum(), 1)
    # width of the model brows: 2 x max EDT along the skeleton (mm)
    print(Path(p).name, "brow-only IoU", round(float(iou), 3), "model mm2", round(mm.sum() / C.PPM_FRONT ** 2, 3), "art mm2", round(keep.sum() / C.PPM_FRONT ** 2, 3), flush=True)
