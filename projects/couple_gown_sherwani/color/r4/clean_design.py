"""Couple round 4: remove unprintable white slivers from the eye designs (r4/NAME/cls.npy, in place; backup cls_raw.npy).
Why (r4c leak check): the round iris leaves thin white wedges where it pulls away from the lash line (upper corners of
the iris); they print as strands. In each eye box, white thinner than 2*R mm (a morphological opening of radius R,
done with distance transforms) takes the label of its nearest non-white pixel. The catchlight (~1 mm) survives.
usage: clean_design.py NAME [R=0.3]"""
import json, shutil, sys, numpy as np
from pathlib import Path
from scipy.ndimage import distance_transform_edt as edt
name = sys.argv[1]; R = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
p = Path('r4/%s/cls.npy' % name); raw = p.with_name('cls_raw.npy')
if not raw.exists():
    shutil.copy(p, raw)
c = np.load(raw); fr = json.load(open('r4/%s/frame.json' % name)); X0, X1, Z0, Z1 = fr['win']; PPM = fr['ppm']
D = json.load(open('r4/design.json'))[name]; WHITE = 2; rp = R * PPM
tot = 0
for k, (x0, x1, z0, z1) in D['eyes'].items():
    r0, r1 = int((Z1 - z1) * PPM), int((Z1 - z0) * PPM); c0, c1 = int((x0 - X0) * PPM), int((x1 - X0) * PPM)
    a = c[r0:r1, c0:c1]
    w = a == WHITE
    op = edt(~(edt(w) > rp)) <= rp                     # opening: erode by R, dilate by R
    thin = w & ~op
    _, (ii, jj) = edt(w | (a < 0), return_indices=True)  # nearest pixel that is not white (and is designed)
    a2 = a.copy(); a2[thin] = a[ii[thin], jj[thin]]
    c[r0:r1, c0:c1] = a2; tot += thin.sum()
    print('%s eye %s: %d thin white px -> %s' % (name, k, thin.sum(), np.bincount(a2[thin].clip(0), minlength=5)))
np.save(p, c)
print('%s: %.2f mm2 of thin white removed' % (name, tot / PPM ** 2))
