"""Make the groom's closed eyes as unmistakable as the bride's.

Tripo kept the bride's eyes closed and opened the groom's twice from the same
kind of input. The difference in the inputs: her closed eyes carry a thick dark
eyeliner line, his only a thin lash line. So his lash lines are thickened to her
weight, inside small boxes found on a 4x grid (images/groom_eye_grids.png).
Only pixels inside those boxes change; registration is untouched.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
BOXES = {'front': [(465, 316, 512, 340), (526, 316, 574, 340)],
         'left':  [(404, 313, 438, 331)],
         'right': [(579, 313, 613, 332)]}
INK = np.array([38, 27, 24], float)
out = Path('tripo_v2/groom'); out.mkdir(parents=True, exist_ok=True)
for v in ('front', 'left', 'right', 'back'):
    a = np.asarray(Image.open('tripo/groom/%s.png' % v).convert('RGB')).astype(float)
    for (x0, y0, x1, y1) in BOXES.get(v, []):
        sub = a[y0:y1, x0:x1]
        dark = (sub.min(2) < 115) & ((sub[...,0] - sub[...,2]) < 70)
        dark = ndi.binary_opening(dark, structure=np.ones((1,2)))
        lab, n = ndi.label(dark)
        if n == 0: print(v, 'no lash found in', (x0,y0,x1,y1)); continue
        sizes = ndi.sum(dark, lab, range(1, n+1)); keep = np.isin(lab, 1 + np.argsort(sizes)[-1:])  # the lash line itself
        thick = ndi.binary_dilation(keep, structure=np.ones((3,3)), iterations=1)
        thick = thick | ndi.binary_dilation(keep, structure=np.array([[0],[1],[1]]), iterations=1)     # a little extra below, like eyeliner
        soft = ndi.gaussian_filter(thick.astype(float), 0.7)
        sub[:] = sub*(1 - soft[...,None]) + INK*soft[...,None]
        print('%-5s box %s: lash %d px -> line %d px' % (v, (x0,y0,x1,y1), keep.sum(), thick.sum()))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out/('%s.png' % v))
