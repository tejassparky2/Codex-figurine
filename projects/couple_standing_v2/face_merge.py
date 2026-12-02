"""Merge two face paints by height band: art labels for the brow/eye band, Tripo-texture labels elsewhere.
The art pass puts eyes and brows where the art has them, but its mouth lands off Tripo's sculpted lips
(bride_v2: red smeared above the upper lip, black blob at the corner). Tripo's own texture paints lips and
teeth exactly on the sculpt. Band = from just above the nose tip to just above the highest brow stroke.
python face_merge.py base.npy art.npy out.npy [--single]   (run inside print_<X>/)"""
import sys, numpy as np
from collections import deque
base, art = np.load(sys.argv[1]), np.load(sys.argv[2]); OUT = sys.argv[3]
WHITE, BLACK, RED, GREEN, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
out = base.copy()
changed = art != base
# heads: skin faces facing forward in the top half, split by x-cluster (same rule as face_from_art)
cand = (base == SKIN) & (cen[:,2] > 0.35*v[:,2].max()) & (fn[:,1] < -0.35)
xs = cen[cand, 0]; split = np.median(xs)
for _ in range(20): split = (xs[xs < split].mean() + xs[xs >= split].mean())/2
sides = [np.ones(len(f), bool)] if '--single' in sys.argv else [cen[:,0] < split, cen[:,0] >= split]
for side in sides:
    hk = cand & side
    if not hk.any(): continue
    xc = np.median(cen[hk,0]); wid = np.ptp(cen[hk,0]); zt = cen[hk,2].max()
    # nose tip: most forward vertex near the face midline, below the top of the face patch
    vm = (np.abs(v[:,0]-xc) < 0.15*wid) & (v[:,2] > cen[hk,2].min()) & (v[:,2] < zt)
    nose = v[vm][np.argmin(v[vm][:,1])]
    # brow top: highest art-added BLACK in the face box, from components bigger than 2 mm2
    box = side & (np.abs(cen[:,0]-xc) < 0.45*wid) & (cen[:,2] > nose[2]) & (cen[:,2] < zt)
    nb_black = box & changed & (art == BLACK)
    browz = np.percentile(cen[nb_black, 2], 98) if nb_black.sum() > 20 else nose[2] + 0.45*(zt-nose[2])
    lo, hi = nose[2] + 2.0, browz + 0.8
    band = side & (cen[:,2] >= lo) & (cen[:,2] <= hi) & (np.abs(cen[:,0]-xc) < 0.36*wid)
    take = band & np.isin(art, [BLACK, WHITE, SKIN]) & np.isin(base, [BLACK, WHITE, SKIN, RED])
    out[take] = art[take]
    # bindi / tilak from the art (red on the forehead midline above the band)
    mark = side & (art == RED) & (cen[:,2] > hi - 3) & (np.abs(cen[:,0]-xc) < 0.08*wid) & (base == SKIN)
    out[mark] = RED
    print('face x %.1f: nose z %.1f, brow top z %.1f -> art band %.1f..%.1f mm; %d faces from art, bindi %d'
          % (xc, nose[2], browz, lo, hi, int(take.sum()), int(mark.sum())))
np.save(OUT, out.astype(np.int32)); print('changed vs base:', int((out != base).sum()))
