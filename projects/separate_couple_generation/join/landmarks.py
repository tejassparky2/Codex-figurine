"""Find the kiss landmarks on the posed figures, by geometry and colour.

Groom: nose tip and lips. Bride: bindi and the forehead above it. The target
in the client art is his lips on her forehead, just below the hairline; v3 put
his NOSE there instead.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from colorspace import srgb_to_lab
from scipy.spatial import cKDTree

G = np.load(J/'groom_r.npz'); B = np.load(J/'bride_r.npz')
gv, gc = G['v'], G['c']; bv, bc = B['v'], B['c']
gL = srgb_to_lab(gc); bL = srgb_to_lab(bc)

ghead = gv[:,2] > 112; bhead = bv[:,2] > 100
gcen = gv[ghead].mean(0); bcen = bv[bhead].mean(0)
d = (bcen - gcen)[:2]; d /= np.linalg.norm(d)
fg = np.array([d[0], d[1], 0.0])            # groom faces the bride
fb = -fg
print('groom head centroid %s  bride head centroid %s' % (np.round(gcen,1), np.round(bcen,1)))
print('groom facing %s' % np.round(fg,3))

# --- groom nose tip: most forward skin point in the face band ---------------
skin_g = (gL[:,1] > 12) & (gL[:,2] > 15) & (gL[:,0] > 40)
band = ghead & (gv[:,2] > 118) & (gv[:,2] < 140)
proj = gv @ fg
cand = np.where(band & skin_g)[0]
nose = gv[cand[np.argmax(proj[cand])]]
print('groom nose tip %s' % np.round(nose,2))

# --- groom lips: pinkish-red, below the nose, in front --------------------
lipcol = (gL[:,1] > 18) & (gL[:,0] < 62) & (gL[:,0] > 30)
near = (np.linalg.norm(gv - nose, axis=1) < 9) & (gv[:,2] < nose[2] - 1.0) & (proj > proj[cand].max() - 6)
lips_i = np.where(near & lipcol)[0]
print('groom lip candidates %d' % len(lips_i))
lips = gv[lips_i]
lips_front = lips[np.argsort(-(lips @ fg))[:max(1, len(lips)//6)]].mean(0) if len(lips) else None
print('groom lips (front-most sixth) %s' % (np.round(lips_front,2) if lips_front is not None else None))

# --- bride bindi: small saturated red spot on the forehead -----------------
bproj = bv @ fb
red = (bL[:,1] > 35) & (bL[:,0] < 60) & (bL[:,0] > 25)
fband = bhead & (bv[:,2] > 112)
bi = np.where(fband & red)[0]
print('bride red candidates in head band %d' % len(bi))
# keep the cluster that is most forward (toward the groom): the bindi, not lips
if len(bi):
    front = bi[bproj[bi] > np.percentile(bproj[bi], 50)]
    # the bindi is the HIGHER red cluster (lips are lower)
    zsplit = np.percentile(bv[bi,2], 60)
    hi = bi[bv[bi,2] >= zsplit]
    bindi = bv[hi].mean(0)
    print('bride bindi %s  (n=%d)  red z range %.1f..%.1f' % (np.round(bindi,2), len(hi), bv[bi,2].min(), bv[bi,2].max()))
# --- bride hairline above the bindi along her face's centre line ----------
skin_b = (bL[:,1] > 10) & (bL[:,2] > 15) & (bL[:,0] > 45)
hair_b = (bL[:,0] < 30)
col = (np.abs((bv - bindi)[:,:2] @ np.array([-fb[1], fb[0]])) < 1.2) & (bv[:,2] > bindi[2]) & (bproj > bproj[hi].mean() - 4)
up_skin = np.where(col & skin_b)[0]; up_hair = np.where(col & hair_b)[0]
hairline_z = bv[up_hair,2].min() if len(up_hair) else None
print('bride: skin above bindi to z %.2f, hair starts z %s' % (bv[up_skin,2].max() if len(up_skin) else -1, hairline_z))
fore_z = (bindi[2] + hairline_z)/2 if hairline_z else bindi[2] + 3
fc = np.where(col & skin_b & (np.abs(bv[:,2] - fore_z) < 0.6))[0]
forehead = bv[fc[np.argmax(bproj[fc])]] if len(fc) else None
print('bride forehead kiss point %s' % np.round(forehead,2))

# --- current relationship -------------------------------------------------
tb = cKDTree(bv)
for nm, p in (('nose', nose), ('lips', lips_front)):
    dd, ii = tb.query(p)
    print('groom %-4s -> nearest bride surface %.2f mm at z %.2f  (inside bride? %s)' % (nm, dd, bv[ii,2],
          'n/a'))
print('lips minus forehead: %s mm  (dz %.2f)' % (np.round(lips_front - forehead, 2), lips_front[2] - forehead[2]))
json.dump({'groom_facing': fg.tolist(), 'nose': nose.tolist(), 'lips': lips_front.tolist(),
           'bindi': bindi.tolist(), 'hairline_z': float(hairline_z), 'forehead': forehead.tolist(),
           'groom_head_centroid': gcen.tolist(), 'bride_head_centroid': bcen.tolist()},
          open(J/'landmarks.json','w'), indent=2)
