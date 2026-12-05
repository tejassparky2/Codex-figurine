import numpy as np, r6
d = r6.load('../fast_b0/parts130/groom.npz'); V,F,L = d['v'],d['f'],d['l']
cen = V[F].mean(1); N, A = r6.normals(V,F)
for R in (6, 9, 12):
    sel = r6.ball(V,F,(32.5,-19,44),R,cen)
    comp, n = r6.label_components(F, L, sel)
    idx = np.flatnonzero(sel)
    ar = np.bincount(comp[idx], A[idx], n)
    print('R', R, 'faces', sel.sum(), 'comps', n)
    for k in np.argsort(-ar)[:12]:
        m = idx[comp[idx]==k]
        print('  comp', k, 'lab', L[m[0]], 'area %.2f'%ar[k], 'n', len(m), 'cmin', cen[m].min(0).round(1), 'cmax', cen[m].max(0).round(1))
