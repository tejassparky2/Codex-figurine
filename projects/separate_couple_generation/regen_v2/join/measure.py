"""Area-weighted tone clusters per figure on the fused mesh, with where each
tone lives (z range, and how far out from the figure's own axis)."""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[4]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
from colorspace import srgb_to_lab
d = np.load(J/'couple_fused.npz'); v, f, c, who = d['v'], d['f'], d['c'], d['who']
area = meshutil.face_areas(v, f); fc = c[f].mean(1); fw = np.round(who[f].mean(1)).astype(int)
cen = v[f].mean(1); lab = srgb_to_lab(fc)
out = {}
for k, name in ((0, 'groom'), (1, 'bride')):
    m = fw == k; A = area[m]; L = lab[m]; C = fc[m]; Z = cen[m][:,2]
    rng = np.random.default_rng(5); K = 22
    S = L[rng.choice(len(L), K, replace=False, p=A/A.sum())].copy()
    for _ in range(80):
        g = ((L[:,None,:]-S[None])**2).sum(2).argmin(1)
        for q in range(K):
            s = g == q
            if s.any(): S[q] = (L[s]*A[s,None]).sum(0)/A[s].sum()
    g = ((L[:,None,:]-S[None])**2).sum(2).argmin(1)
    print('\n%s  (%.1f%% of surface)' % (name.upper(), 100*A.sum()/area.sum()))
    print('  %-8s %6s %6s %6s %6s   %s' % ('hex','L','a','b','area%','z p5..p95'))
    rows = []
    for q in sorted(range(K), key=lambda q: -A[g==q].sum()):
        s = g == q; rgb = (C[s]*A[s,None]).sum(0)/A[s].sum()
        hx = '#%02X%02X%02X' % tuple(int(x) for x in rgb)
        pct = 100*A[s].sum()/A.sum()
        print('  %s %6.1f %6.1f %6.1f %5.1f%%   %5.0f..%-5.0f' % (hx, S[q,0], S[q,1], S[q,2], pct, np.percentile(Z[s],5), np.percentile(Z[s],95)))
        rows.append({'hex': hx, 'lab': S[q].tolist(), 'pct': pct, 'z5': float(np.percentile(Z[s],5)), 'z95': float(np.percentile(Z[s],95))})
    out[name] = rows
json.dump(out, open(J/'tones.json','w'), indent=2)
