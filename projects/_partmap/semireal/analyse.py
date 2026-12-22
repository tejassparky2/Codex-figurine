"""Group part-map differences of one semi-real job (diff.npz from partmap_score --save) by place and colour pair.
  python analyse.py JOB   (reads projects/_partmap/semireal/JOB/{diff.npz,pm/views,heads.json}; writes analysis.json + show.npz)
Places: hidden (no part-map view sees the face), face features (eye/brow/lash/mouth ellipse of each head, which the face step
redoes), head other (rest of the head box: hairline, beard edge, ears, glasses, head jewellery), body (by colour pair).
Components: connected wrong faces (shared vertex), biggest first, with place and centre."""
import sys, json, glob
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
job = sys.argv[1]; D = Path('projects/_partmap/semireal') / job
z = np.load(D / 'diff.npz'); V = z['v'].astype(float); F = z['f'].astype(np.int64); p = z['pred'].astype(int); t = z['truth'].astype(int)
names = json.load(open(D / 'prompts.json'))['names']
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; C = V[F].mean(1)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
cmp_ = z['ok'].astype(bool) & (t >= 0); bad = cmp_ & (p != t)
seen = np.zeros(len(F), bool)
for f in glob.glob(str(D / 'pm/views/*_ids.npy')):
    i = np.load(f).ravel(); i = i[(i >= 0) & (i < len(F))]; seen[i] = True
heads = json.load(open(D / 'heads.json'))
face = np.zeros(len(F), bool); head = np.zeros(len(F), bool)
for h in heads:
    o = np.array(h['origin']); r = np.array(h['right']); u = np.array(h['up']); n = np.array(h['normal']); s = h['iod']
    q = C - o; a = q @ r; b = q @ u; c = q @ n
    head |= (np.abs(a) < 1.9 * s) & (b > -3.0 * s) & (b < 3.4 * s) & (c > -4.0 * s) & (c < 2.0 * s)   # whole head + neck top
    face |= (c > -0.8 * s) & (np.abs(a) < 1.35 * s) & (b > -1.75 * s) & (b < 1.05 * s)               # eyes, brows, lashes, nose, mouth
place = np.where(~seen, 'hidden', np.where(face, 'face features', np.where(head, 'head other', 'body')))
tot = A[cmp_].sum(); out = {'compared_mm2': round(float(tot), 1), 'left_out_mm2': round(float(A[~cmp_].sum()), 1),
                            'differs_pct': round(100 * A[bad].sum() / tot, 2)}
out['without_face_features_pct'] = round(100 * A[bad & ~face].sum() / A[cmp_ & ~face].sum(), 2)
out['without_head_zone_pct'] = round(100 * A[bad & ~head & ~face].sum() / A[cmp_ & ~head & ~face].sum(), 2)
out['seen_only_without_face_pct'] = round(100 * A[bad & ~face & seen].sum() / A[cmp_ & ~face & seen].sum(), 2)
out['by_place_mm2'] = {k: round(float(A[bad & (place == k)].sum()), 1) for k in ['face features', 'head other', 'body', 'hidden']}
pairs = {}
for k in ['face features', 'head other', 'body', 'hidden']:
    m = bad & (place == k); pr = {}
    for a_, b_ in set(zip(t[m], p[m])):
        pr[f'{names[a_]}->{names[b_]}'] = round(float(A[m & (t == a_) & (p == b_)].sum()), 1)
    pairs[k] = dict(sorted(pr.items(), key=lambda x: -x[1])[:8])
out['pairs_truth_to_pred_mm2'] = pairs
# connected wrong components (faces sharing a vertex, same truth->pred pair)
bi = np.flatnonzero(bad); key = t[bi] * 100 + p[bi]
fv = F[bi]; rows = np.repeat(np.arange(len(bi)), 3); M = coo_matrix((np.ones(len(rows)), (rows, fv.ravel())), shape=(len(bi), len(V))).tocsr()
G = (M @ M.T).tocoo(); keep = key[G.row] == key[G.col]
nc, lab = connected_components(coo_matrix((np.ones(keep.sum()), (G.row[keep], G.col[keep])), shape=(len(bi),) * 2), directed=False)
ca = np.bincount(lab, A[bi], nc)
out['n_components'] = int(nc)
for lo, hi in [(0, 3), (3, 20), (20, 1e9)]:
    m = (ca >= lo) & (ca < hi); out[f'components_{lo}_{int(min(hi, 9999))}_mm2'] = {'count': int(m.sum()), 'area': round(float(ca[m].sum()), 1)}
big = []
for c in np.argsort(-ca)[:15]:
    fi = bi[lab == c]; w = A[fi]; pl, cnt = np.unique(place[fi], return_counts=True)
    big.append({'mm2': round(float(ca[c]), 1), 'pair': f'{names[t[fi[0]]]}->{names[p[fi[0]]]}', 'place': str(pl[np.argmax(cnt)]),
                'centre': (C[fi] * w[:, None]).sum(0).__truediv__(w.sum()).round(1).tolist(),
                'size_mm': (C[fi].max(0) - C[fi].min(0)).round(1).tolist()})
out['biggest'] = big
# recall per colour (seen, outside face features)
rc = {}
for k, nm in enumerate(names):
    m = cmp_ & (t == k) & ~face
    if A[m].sum() > 0: rc[nm] = {'mm2': round(float(A[m].sum()), 0), 'recall': round(100 * A[m & (p == k)].sum() / A[m].sum(), 1),
                                 'precision': round(100 * A[~face & cmp_ & (p == k) & (t == k)].sum() / max(A[~face & cmp_ & (p == k)].sum(), 1e-9), 1)}
out['colour_outside_face'] = rc
json.dump(out, open(D / 'analysis.json', 'w'), indent=1); print(json.dumps(out, indent=1))
show = np.where(cmp_, t, p); show[bad] = len(names)
np.savez(D / 'show.npz', v=V.astype(np.float32), f=F.astype(np.int32), l=show.astype(np.int16))
np.save(D / 'place_face.npy', face); np.save(D / 'place_head.npy', head)
