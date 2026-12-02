"""Family 70th round 13: the owner circles the general passes (cuff_ring, regularize_job, autocheck --fix) cannot fix.
 1. dad's sideburns end where the art ends them: the approved art shows short sideburns, the model carried them down
    beside the eyes (owner circles r13-gm-2, r13-dad-1: "black line on the temple").  Black faces of dad on the sides
    of the face (y < SB_Y), below SB_Z, outside the eyes (x < SB_X0 or x > SB_X1) become skin.
 2. brows: notches and ticks (girl r13-dad-3, mom r13-mom-1): black/skin regularisation at R_BROW in the brow bands
    above each drawn eye (the bands the hair pass protects), only changes that remove a real blob are kept.
 3. lash streaks inside the drawn eyes (grandpa r13-gp-1): black/white regularisation at R_LASH inside the eye
    drawing, same blob filter, so the contour-split highlights are not re-staircased.
 4. the girl's thumb: skin/pink regularisation at 0.45 mm around it (r13-dad-5)
 5. (dropped) snapping hairlines to the art design: streaks where the art and the sculpt disagree
usage: python r13_targeted.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import face_design as FD  # noqa: E402
from regularize_labels import regularize, smooth_mm  # noqa: E402

SB_Y, SB_Z, SB_X0, SB_X1 = 6.0, 117.5, 0.0, 27.5
R_BROW, R_LASH = 0.35, 0.2

src, dst = sys.argv[1], sys.argv[2]
z = np.load(src)
V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
L = np.asarray(z["l"]).astype(np.int64)
par = np.asarray(z["parent"])
c = V[F].mean(1)
person = np.load(H / "person.npy").astype(int)[par]
out = L.copy()
sb = (person == 2) & (out == 1) & (c[:, 1] < SB_Y) & (c[:, 2] < SB_Z) & ((c[:, 0] < SB_X0) | (c[:, 0] > SB_X1))
out[sb] = 0
print(f"dad sideburns shortened: {sb.sum():,} faces black -> skin")

eye = np.load(H / "views" / "autocheck_protect.npy")[par]
fr = np.zeros(len(F), bool)
for p, ((x0, x1, z0, z1), fc) in FD.GLASSES.items():
    fr |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1) & (out == fc)
args = (H / "views" / "eye_args.txt").read_text().split()
eyewins = [tuple(map(float, args[i + 1:i + 5])) for i, a_ in enumerate(args) if a_ == "--win"]
band = np.zeros(len(F), bool)
for x0, x1, z0, z1 in eyewins:
    band |= (c[:, 0] > x0 - 1.5) & (c[:, 0] < x1 + 1.5) & (c[:, 2] > z1 - 1.0) & (c[:, 2] < z1 + 5.0)
band &= np.isin(person, [2, 3, 4, 5])          # black-haired people; grandparents' brows are black on silver hair
C = {}
# the new sideburn ends: smooth them (the cut leaves a wedge tip)
sbz = (person == 2) & (c[:, 2] > 112) & (c[:, 2] < 121) & ((c[:, 0] < 1.0) | (c[:, 0] > 27.0)) & ~band
out = smooth_mm(V, F, out, 0.8, eye | fr, may_change=sbz, labels_only=[0, 1], cache=C)
out = smooth_mm(V, F, out, R_BROW, eye | fr, may_change=band & ~eye, labels_only=[0, 1], cache=C)
out = smooth_mm(V, F, out, R_LASH, fr, may_change=eye, labels_only=[1, 2], cache=C)
# 4. the girl's thumb on her T-shirt is skin, not pink (owner circle r13-dad-5)
th = np.array([12.78, -13.84, 36.35])
thumb = (person == 3) & (np.abs(c - th) < 3.5).all(1)
out = smooth_mm(V, F, out, 0.45, eye | fr, may_change=thumb, labels_only=[0, 9], cache=C)
# 5. (tried, dropped) snapping hair/skin to the art design where the front sees it: the design and the sculpted hair
#    edges disagree by ~0.5-1 mm, so it painted grey streaks on grandpa's temple and did not move grandma's hairline.
d = {k: z[k] for k in z.files}
d["l"] = out.astype(z["l"].dtype)
np.savez(dst, **d)
print(f"wrote {dst}: {int((out != L).sum()):,} faces changed")
