"""Area-weighted tone clusters on the bust texture, with where each tone lives."""
import sys, json, numpy as np
sys.path.insert(0, '../../../scripts'); import meshutil
from colorspace import srgb_to_lab
d = np.load('bust_photo.npz'); v, f, c = d['v'], d['f'], d['c']
A = meshutil.face_areas(v, f); C = c[f].mean(1); L = srgb_to_lab(C); cen = v[f].mean(1)
rng = np.random.default_rng(5); K = 22
S = L[rng.choice(len(L), K, replace=False, p=A/A.sum())].copy()
for _ in range(60):
    g = ((L[:,None,:]-S[None])**2).sum(2).argmin(1)
    for q in range(K):
        s = g == q
        if s.any(): S[q] = (L[s]*A[s,None]).sum(0)/A[s].sum()
g = ((L[:,None,:]-S[None])**2).sum(2).argmin(1)
rows = []
print('%-8s %6s %6s %6s %6s  z p5..p95   x p5..p95' % ('hex','L','a','b','area%'))
for q in sorted(range(K), key=lambda q: -A[g==q].sum()):
    s = g == q; rgb = (C[s]*A[s,None]).sum(0)/A[s].sum(); hx = '#%02X%02X%02X' % tuple(int(x) for x in rgb)
    pct = 100*A[s].sum()/A.sum(); Z = cen[s][:,2]; X = cen[s][:,0]
    print('%s %6.1f %6.1f %6.1f %5.1f%%  %4.0f..%-4.0f %5.0f..%-5.0f' % (hx, *S[q], pct, np.percentile(Z,5), np.percentile(Z,95), np.percentile(X,5), np.percentile(X,95)))
    rows.append({'hex': hx, 'lab': S[q].tolist(), 'pct': pct})
json.dump(rows, open('tones_photo.json','w'), indent=1)
