"""Round 15 brow outlines that differ from round 14.
girl_R: the round-14 outline with the bump on its top edge taken off (opening, 0.45 mm).
mom_L:  the round-14 outline plus the thin sculpted tail that runs on along under the hair lock (a ridge: top-hat of the
        height map made without the hair), which round 14 left skin."""
import numpy as np, cv2
from scipy import ndimage as ndi
PPM = 40
def disk(r):
    k = int(r * PPM); y, x = np.mgrid[-k:k + 1, -k:k + 1]; return (x * x + y * y) <= k * k
def largest(B):
    lb, k = ndi.label(B); return lb == (1 + np.argmax(ndi.sum(B, lb, range(1, k + 1))))
def smooth(B, s=0.10): return ndi.gaussian_filter(B.astype(np.float32), s * PPM) > 0.5

g = dict(np.load("maps_r14/brow_girl_R.npz")); B = g["B"]
np.savez("maps/brow_girl_R.npz", **g)      # outline kept as in round 14 (it sits on the sculpted brow); only the strand tip is separated, in r15_b_brows.py
print("girl_R area", B.sum() / PPM ** 2, "->", g["B"].sum() / PPM ** 2)

m14 = dict(np.load("maps_r14/brow_mom_L.npz")); new = np.load("maps_r15_trace_mom_L.npz"); B = m14["B"]
Hm = new["Hm"].astype(np.float32); Hall = m14["Hall"].astype(np.float32)
k = int(1.4 * PPM) | 1
th = cv2.morphologyEx(cv2.GaussianBlur(Hm, (0, 0), 1.0), cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
free = (Hall - Hm) < 0.25                                  # not under the hair lock
near = ndi.binary_dilation(B, iterations=int(5.0 * PPM))
ridge = ndi.binary_opening((th > 0.05) & free & near, iterations=2)
lb, n = ndi.label(ridge | B); tail = (lb == lb[np.nonzero(B)][0])
ys, xs = np.nonzero(B); cx = xs.mean()
tail &= (np.arange(B.shape[1])[None, :] > cx)             # only on the outer (temple) side of her left brow
Bn = smooth(largest(ndi.binary_closing(B | tail, structure=disk(1.1))), 0.08)
m14["B"] = Bn; np.savez("maps/brow_mom_L.npz", **m14)
print("mom_L area", B.sum() / PPM ** 2, "->", Bn.sum() / PPM ** 2, "length", np.ptp(np.nonzero(Bn)[1]) / PPM)
t = cv2.cvtColor(np.clip(128 + th * 600, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
for m, c in ((B, (255, 120, 0)), (Bn, (0, 0, 255))):
    cn, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(t, cn, -1, c, 1)
cv2.imwrite("base/mom_L_tail.jpg", t)
