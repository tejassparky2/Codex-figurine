"""Place each model exactly where the approved key image puts it.

World frame (mm): +X = key image right, +Z = up, Y = depth; camera looks +Y.
Tripo models face -Y after Y-up->Z-up. In the key the bride faces image-right
(+X: yaw +90) and the groom image-left (-X: yaw -90); search +-20 deg around.

For each yaw: orthographic silhouette onto XZ at the key's px/mm, then fit
scale + translation to the KEY outline (chamfer). Outline points within 40 px of
the partner, and inside the hand zone (hands are fixed later in 3D), are left
out: the key has no true edge there. First version recomputed a 40-iteration
dilation inside every cost call -- hours. Masks are built once now.

Usage: place.py <figure> <npz>   -> place_<figure>.json
"""
import sys, json, math
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
HERE = Path(__file__).resolve().parent; RV = HERE.parent
sys.path.insert(0, str(RV))
from masks import mask
fig, npz = sys.argv[1], sys.argv[2]
mk = mask(str(RV/'images'/'couple_key_v1.png')); Hk, Wk = mk.shape
edge = lambda m: m & ~ndi.binary_erosion(m)
dk = ndi.distance_transform_edt(~edge(mk))
other = mask(str(RV/'images'/('bride_iso_v1.png' if fig == 'groom' else 'groom_iso_v1.png')))
if fig == 'groom':          # bride cut-out sits 26 px high vs the key (register.py); shift it into the key frame
    other = np.roll(other, 26, axis=0)
usable = ~ndi.binary_dilation(other, iterations=40)
usable[700:900, 400:640] = False                                   # hand zone
ys, xs = np.nonzero(mk); floor = ys.max(); key_h = ys.max() - ys.min(); ppm = key_h/150.0
d = np.load(HERE/npz); v0 = d['v']
def rot(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.0]])
def sil(v):
    x = v[:,0]*ppm; y = -v[:,2]*ppm; x0, y0 = x.min(), y.min(); x -= x0; y -= y0
    h, w = int(y.max())+3, int(x.max())+3; m = np.zeros((h, w), bool)
    xi = np.round(x).astype(int); yi = np.round(y).astype(int)
    for a in (0, 1):
        for b in (0, 1): m[np.clip(yi+b,0,h-1), np.clip(xi+a,0,w-1)] = True
    return ndi.binary_fill_holes(ndi.binary_closing(m, iterations=2)), x0, y0
base = 90.0 if fig == 'bride' else -90.0
size0 = json.load(open(HERE/'key_heights.json'))[fig]['height_mm']   # measured in the key, not fitted
rng = np.random.default_rng(0)
best = None
YAWS = [float(t) for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
for dyaw in (([y - base for y in YAWS]) if YAWS else range(-20, 21, 4)):
    yaw = base + dyaw
    v = (v0 @ rot(yaw).T); v = v*(size0/np.ptp(v[:,2]))
    m, x0, y0 = sil(v)
    ey, ex = np.nonzero(edge(m)); P = np.stack([ex, ey], 1).astype(float)
    if len(P) > 3000: P = P[rng.choice(len(P), 3000, replace=False)]
    # guess: feet on the key floor, horizontal centre from the figure's side of the key
    guess_tx = (xs[xs < 500].min() if fig == 'bride' else 470) ; guess_ty = floor - m.shape[0]
    def cost(s, tx, ty):
        Q = P*s + [tx, ty]; xi = np.clip(np.round(Q[:,0]).astype(int), 0, Wk-1); yi = np.clip(np.round(Q[:,1]).astype(int), 0, Hk-1)
        ok = usable[yi, xi]
        return np.median(dk[yi, xi][ok]) if ok.sum() > 200 else 1e9
    loc = (1e9, None)
    for s in (1.0,):
        for tx in range(guess_tx-120, guess_tx+121, 8):
            for ty in range(guess_ty-80, guess_ty+81, 8):
                c = cost(s, tx, ty)
                if c < loc[0]: loc = (c, (s, tx, ty))
    s0, tx0, ty0 = loc[1]
    for s in (1.0,):
        for tx in range(tx0-8, tx0+9, 2):
            for ty in range(ty0-8, ty0+9, 2):
                c = cost(s, tx, ty)
                if c < loc[0]: loc = (c, (s, tx, ty))
    print('  yaw %+6.1f: residual %.2f px' % (yaw, loc[0]), flush=True)
    if best is None or loc[0] < best[0]: best = (loc[0], yaw, loc[1], x0, y0)
c, yaw, (s, tx, ty), x0, y0 = best
mm = size0*s
print('%s BEST yaw %.1f deg, height %.2f mm, offset (%d, %d) px, median outline residual %.2f px = %.2f mm'
      % (fig, yaw, mm, tx, ty, c, c/ppm), flush=True)
json.dump(dict(fig=fig, npz=npz, yaw=yaw, size0=size0, s=s, tx=tx, ty=ty, x0=x0, y0=y0, ppm=ppm, floor=int(floor),
               residual_px=float(c)), open(HERE/('place_%s%s.json' % (fig, sys.argv[4] if len(sys.argv) > 4 else '')), 'w'), indent=2)
