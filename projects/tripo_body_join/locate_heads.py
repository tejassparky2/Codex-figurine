"""Find each head's centre and its chin height, so the blend never touches a face."""
from pathlib import Path
import numpy as np
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv = a['tripo_v']; tc = a['tripo_c']

# Two heads: cluster the upper region in x.
hi = tv[tv[:,2] > 128]
print('upper region z>128: %d verts  x %.1f..%.1f' % (len(hi), hi[:,0].min(), hi[:,0].max()))
h, e = np.histogram(hi[:,0], bins=60)
gap = np.argmin(h[15:45]) + 15
split = (e[gap]+e[gap+1])/2
print('x histogram minimum -> split at x = %.2f' % split)

# Skin: Lab-classify against the tuned skin tones.
import sys; sys.path.insert(0, 'scripts')
from colorspace import srgb_to_lab
tones = {'skin': ['#C58956','#E8B275','#A76F43'],
         'lip':  ['#C52620'],
         'dark': ['#2C1E1A','#593B25']}
hx = lambda hs: np.array([[int(h[j:j+2],16) for j in (1,3,5)] for h in hs], float)
lab = srgb_to_lab(tc)
allh = sum(tones.values(), []); seeds = srgb_to_lab(hx(allh))
owner = np.concatenate([[k]*len(v) for k,v in tones.items()])
g = ((lab[:,None,:]-seeds[None])**2).sum(2).argmin(1)
cls = owner[g]
d = np.sqrt(((lab[:,None,:]-seeds[None])**2).sum(2)).min(1)
good = d < 26

for name, sel in (('bride', tv[:,0] < split), ('groom', tv[:,0] >= split)):
    m = sel & good & (cls == 'skin')
    z = tv[m][:,2]
    # the face is the upper connected lump of skin; the neck continues below
    print('\n%s: %d skin verts  z %.1f..%.1f' % (name, m.sum(), z.min(), z.max()))
    hist, ed = np.histogram(z, bins=np.arange(z.min(), z.max()+1, 2.0))
    for i, n in enumerate(hist):
        if n: print('    z %6.1f  %5d  %s' % (ed[i], n, '#'*int(n/120)))
    lm = sel & good & (cls == 'lip')
    if lm.sum() > 30:
        lz = tv[lm][:,2]
        print('    lips z %.1f..%.1f (median %.1f)' % (lz.min(), lz.max(), np.median(lz)))
