"""Eyes print as solid black ovals: Tripo's texture has no bright sclera (eye islands peak at L~48).
Inside each EYE island (a black island with a brow stroke just above it), faces lighter than the
island's 60th percentile become white; the dark centre stays black as the iris.
Run inside print_<X>/ after face_features.py:  python ../eye_whites.py [--pct 60] [--diag x.3mf]"""
import sys, json, argparse, numpy as np
from collections import deque
sys.path.insert(0, '../../../scripts'); import colorspace, mesh3mf
ap = argparse.ArgumentParser(); ap.add_argument('--pct', type=float, default=60); ap.add_argument('--diag'); a = ap.parse_args()
d = np.load('bust_r.npz'); v, f, c = d['v'], d['f'], d['c'].astype(float); lab = np.load('labels.npy'); cen = v[f].mean(1)
area = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)/2
L = colorspace.srgb_to_lab(c[f].mean(1))[:, 0]
e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); key = np.sort(e,1); fid = np.tile(np.arange(len(f)),3)
o = np.lexsort((key[:,1], key[:,0])); k2 = key[o]; same = (k2[1:]==k2[:-1]).all(1)
nb = [[] for _ in range(len(f))]
for p, q in zip(fid[o][:-1][same], fid[o][1:][same]): nb[p].append(q); nb[q].append(p)
WHITE, BLACK, SKIN = 0, 1, 4
isl = []; seen = np.zeros(len(f), bool)
for st in np.nonzero((lab == BLACK) & (cen[:,1] < -6))[0]:
    if seen[st]: continue
    comp = [st]; seen[st] = True; dq = deque([st]); b = []
    while dq:
        x = dq.popleft()
        for y in nb[x]:
            if lab[y] == BLACK:
                if not seen[y]: seen[y] = True; comp.append(y); dq.append(y)
            else: b.append(lab[y])
    comp = np.array(comp)
    if 1.5 < area[comp].sum() < 40 and len(b) and (np.array(b) == SKIN).mean() > 0.6: isl.append(comp)
out = lab.copy(); n = 0
for comp in isl:
    cc = cen[comp].mean(0)
    # an eye has another stroke (the brow) 1.5-5 mm above it at about the same x
    above = [k for k in isl if k is not comp and 1.5 < cen[k,2].mean() - cc[2] < 5 and abs(cen[k,0].mean() - cc[0]) < 4]
    if not above: continue
    thr = np.percentile(L[comp], a.pct)
    w = comp[L[comp] > thr]
    out[w] = WHITE; n += 1
    print('eye at %s: %.1f mm2, white %.1f mm2' % (cc.round(1), area[comp].sum(), area[w].sum()))
# a brow merged with its eye forms one big island with no stroke above it: take the band of it at the
# height of the matching eye on the same face and split that
done = [cen[k].mean(0) for k in isl if (out[k] == WHITE).any()]
for comp in isl:
    if (out[comp] == WHITE).any() or area[comp].sum() < 18: continue
    cc = cen[comp].mean(0)
    mates = [m for m in done if abs(m[2] - cc[2]) < 3 and 6 < abs(m[0] - cc[0]) < 22]
    if not mates: continue
    ez = mates[0][2]
    band = comp[np.abs(cen[comp, 2] - ez) < 1.4]
    if area[band].sum() < 2: continue
    thr = np.percentile(L[band], a.pct); w = band[L[band] > thr]
    out[w] = WHITE; n += 1
    print('merged brow+eye at %s: eye band %.1f mm2, white %.1f mm2' % (cc.round(1), area[band].sum(), area[w].sum()))
print('eyes:', n)
np.save('labels_eyes.npy', out.astype(np.int32))
if a.diag:
    mesh3mf.write_colorgroup_3mf(a.diag, v, f, out, json.load(open('color.json'))['palette'])
