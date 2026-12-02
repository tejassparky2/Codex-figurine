"""Are a figure's four views consistent with each other?

Tripo fuses front/left/back/right into one model; views that disagree on
height or silhouette produce a blurred or doubled model. Checks:
  1. figure height and vertical landmarks (top, hem) per view, after each view
     is scaled so its height matches the side master;
  2. left vs mirrored right, and front vs mirrored back: silhouette IoU after
     best similarity fit (these pairs are true mirrors of each other's outline).
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from masks import mask
fig = sys.argv[1]
V = {v: mask('input/%s/%s.png' % (fig, v)) for v in ('front', 'left', 'back', 'right')}
print(fig.upper())
for v, m in V.items():
    ys, xs = np.nonzero(m)
    print('  %-5s height %4d px  top %4d  bottom %4d  width %4d  centre-x %4d' % (v, ys.max()-ys.min(), ys.min(), ys.max(), xs.max()-xs.min(), (xs.min()+xs.max())//2))
def norm(m, H=1200, W=900):
    ys, xs = np.nonzero(m); crop = m[ys.min():ys.max()+1, xs.min():xs.max()+1]
    s = H/crop.shape[0]; im = Image.fromarray((crop*255).astype(np.uint8)).resize((max(1,int(crop.shape[1]*s)), H), Image.NEAREST)
    out = np.zeros((H, W), bool); a = np.asarray(im) > 127
    x0 = (W - a.shape[1])//2; out[:, max(0,x0):max(0,x0)+min(W,a.shape[1])] = a[:, :min(W,a.shape[1])]
    return out
def best_iou(a, b):
    best = 0
    for dx in range(-60, 61, 3):
        bb = np.roll(b, dx, axis=1); best = max(best, (a & bb).sum()/(a | bb).sum())
    return best
L, R = norm(V['left']), norm(V['right'])[:, ::-1]
F, B = norm(V['front']), norm(V['back'])[:, ::-1]
print('  left vs mirrored right   silhouette IoU %.3f' % best_iou(L, R))
print('  front vs mirrored back   silhouette IoU %.3f' % best_iou(F, B))
# width profile front vs back by height band (shoulders, waist, hem)
for nm, (lo, hi) in (('head', (0.00, 0.15)), ('shoulders', (0.15, 0.30)), ('waist', (0.40, 0.55)), ('knee', (0.65, 0.80)), ('hem', (0.90, 1.00))):
    rows = slice(int(lo*1200), int(hi*1200))
    wf = F[rows].sum(1).mean(); wb = B[rows].sum(1).mean(); wl = L[rows].sum(1).mean(); wr = R[rows].sum(1).mean()
    print('  %-10s width front %5.0f back %5.0f (%+.0f%%)   left %5.0f right %5.0f (%+.0f%%)' % (nm, wf, wb, 100*(wb-wf)/max(wf,1), wl, wr, 100*(wr-wl)/max(wl,1)))
