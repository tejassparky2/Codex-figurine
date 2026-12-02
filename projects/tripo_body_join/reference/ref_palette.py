"""Area-weighted palette of the reference art, to compare against the filaments."""
import sys, numpy as np
from pathlib import Path
from PIL import Image
sys.path.insert(0, 'scripts')
from colorspace import srgb_to_lab
REF = Path('projects/tripo_body_join/reference')

px = []
for n in ('ref1.jpg','ref2.png','ref3.png','ref4.png','ref5.png','ref6.png'):
    im = Image.open(REF/n).convert('RGB')
    im.thumbnail((400,400))
    a = np.asarray(im).reshape(-1,3).astype(float)
    a = a[a.min(1) < 236]                      # drop the white background
    px.append(a)
px = np.vstack(px)
print('sampled %d non-background pixels across 6 views' % len(px))

lab = srgb_to_lab(px)
rng = np.random.default_rng(7); K = 9
C = lab[rng.choice(len(lab), K, replace=False)].copy()
for _ in range(80):
    g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in range(K):
        m = g == k
        if m.any(): C[k] = lab[m].mean(0)
g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)

rows = []
for k in range(K):
    m = g == k
    rgb = px[m].mean(0)
    rows.append((100*m.mean(), rgb, C[k]))
rows.sort(key=lambda r: -r[0])
print('\nREFERENCE ART palette:')
for pct, rgb, c in rows:
    print('   #%02X%02X%02X  L %5.1f a %6.1f b %6.1f   %5.1f%%'
          % (int(rgb[0]),int(rgb[1]),int(rgb[2]), c[0],c[1],c[2], pct))

pal = ['#C82020','#123C9C','#D8A13B','#FFFFFF','#E9AC70','#211913']
names = ['red','blue','gold','white','skin','dark']
hx = lambda h: np.array([int(h[j:j+2],16) for j in (1,3,5)], float)
P = srgb_to_lab(np.array([hx(h) for h in pal]))
print('\nnearest filament to each reference tone (dE):')
for pct, rgb, c in rows:
    d = np.linalg.norm(P - c, axis=1)
    j = int(d.argmin())
    flag = '' if d[j] < 18 else ('  <-- OFF' if d[j] < 30 else '  <-- WAY OFF')
    print('   #%02X%02X%02X %5.1f%%  ->  %-5s %s   dE %5.1f%s'
          % (int(rgb[0]),int(rgb[1]),int(rgb[2]), pct, names[j], pal[j], d[j], flag))
