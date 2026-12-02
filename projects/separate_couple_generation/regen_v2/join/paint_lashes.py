"""Paint the groom's closed-eye lash lines as a bold stroke like the bride's,
a little lighter (user, 2026-11-17: "same as bride's but little density").

His texture has thin dark lash arcs (z ~128.5, |y| 2.7..5.0) that the graph
cut smoothed away. The face triangles there are ~0.25 mm, too coarse for a
0.4 mm stroke, so the eye regions are first refined 1->4 twice with conforming
red-green closure (watertight by construction), then faces inside a tapered
crescent with an outer flick are set to dark brown.

usage: python paint_lashes.py [T_MAX_MM=0.40] [Y_IN=2.2] [Y_OUT=5.7]"""
import sys, json, numpy as np
sys.path.insert(0, '../../../../scripts'); import meshutil
from colorspace import srgb_to_lab
TMAX = float(sys.argv[1]) if len(sys.argv) > 1 else 0.40
Y_IN = float(sys.argv[2]) if len(sys.argv) > 2 else 2.2
Y_OUT = float(sys.argv[3]) if len(sys.argv) > 3 else 5.7
DARK = 1
d = np.load('couple_fused.npz'); v, f, c, who = d['v'].astype(np.float64), d['f'].astype(np.int64), d['c'].astype(np.float64), d['who']
lab = np.load('labels.npy').astype(np.int32)
fw = np.round(who[f].mean(1)).astype(int); cen = v[f].mean(1)
L = srgb_to_lab(c[f].mean(1))[:,0]
eyebox = (fw == 0) & (cen[:,2] > 126.8) & (cen[:,2] < 130.4) & (np.abs(cen[:,1]) > 1.2) & (np.abs(cen[:,1]) < 6.8) & (cen[:,0] < 51.8)
# lash centre line per side: quadratic z(|y|) fitted to the texture's dark arc
seeds = eyebox & (L < 50) & (cen[:,2] < 129.5)
fit = {}
P = cen[seeds]                                   # both eyes pooled on |y|: the lashes must mirror
pf = np.polyfit(np.abs(P[:,1]), P[:,2], 2)
for s in (-1, 1): fit[s] = pf
print('%d seed faces, symmetric z(|y|) = %s' % (len(P), np.round(pf, 4)))
def centre(s, ay):
    u = np.clip((ay - Y_IN)/(Y_OUT - Y_IN), 0, 1)
    z = np.polyval(fit[s], np.clip(ay, Y_IN, Y_OUT - 0.6))
    z = z + np.where(u > 0.82, 0.32*(np.clip(u - 0.82, 0, None)/0.18)**1.5, 0.0)     # outer flick, up and out
    return u, z
def half(u):                                                            # tapered crescent, fullest at ~2/3
    return 0.5*TMAX*np.clip(np.sin(np.pi*np.clip(u, 0, 1)**0.75), 0, 1)**0.8
# ---- local refinement around the strokes (conforming 1->4 / red-green) ----
def refine(v, f, lab, fw, c, mark):
    E = np.sort(np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), 1)
    key = E[:,0]*len(v) + E[:,1]
    split = np.zeros(len(key), bool); split[np.concatenate([np.nonzero(mark)[0] + k*len(f) for k in range(3)])] = True
    sk = np.unique(key[split])
    mid = {k: len(v) + i for i, k in enumerate(sk)}
    a, b = sk // len(v), sk % len(v)
    v = np.vstack([v, (v[a] + v[b])/2]); c = np.vstack([c, (c[a] + c[b])/2])
    nf, nl, nw = [], [], []
    for i, (p, q, r) in enumerate(f):
        ks = [min(p,q)*len(d['v']) if False else None]
        m = []
        for x, y in ((p,q),(q,r),(r,p)):
            k = min(x,y)*(len(v) - len(sk)) + max(x,y); m.append(mid.get(k))
        n = sum(x is not None for x in m)
        if n == 0: tris = [(p,q,r)]
        elif n == 3:
            a_, b_, c_ = m; tris = [(p,a_,c_), (a_,q,b_), (c_,b_,r), (a_,b_,c_)]
        elif n == 1:
            j = [x is not None for x in m].index(True); vv = [p,q,r]; x0, x1, x2 = vv[j], vv[(j+1)%3], vv[(j+2)%3]
            tris = [(x0, m[j], x2), (m[j], x1, x2)]
        else:
            j = [x is None for x in m].index(True); vv = [p,q,r]
            x0, x1, x2 = vv[j], vv[(j+1)%3], vv[(j+2)%3]; m1, m2 = m[(j+1)%3], m[(j+2)%3]   # m1 on x1-x2, m2 on x2-x0
            tris = [(x0, x1, m1), (x0, m1, m2), (m2, m1, x2)]
        nf += tris; nl += [lab[i]]*len(tris); nw += [fw[i]]*len(tris)
    return v, np.array(nf, np.int64), np.array(nl, np.int32), np.array(nw), c
region = np.zeros(len(f), bool)
for s in (-1, 1):
    side = eyebox & (np.sign(cen[:,1]) == s)
    ay = np.abs(cen[:,1]); u, zc = centre(s, ay)
    region |= side & (np.abs(cen[:,2] - zc) < 0.9) & (ay > Y_IN - 0.6) & (ay < Y_OUT + 0.9)
print('refining %d faces' % region.sum())
idx = np.nonzero(region)[0]
# refine only a sub-mesh view for speed: operate on full arrays but loop is per face -> restrict loop
def refine_fast(v, f, lab, fw, c, mark):
    # faces touching a split edge are the only ones that change; split the rest off untouched
    E = np.sort(np.stack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]], 1), 2)          # (F,3,2)
    nv = len(v); key = E[...,0]*nv + E[...,1]
    sk = np.unique(key[mark].ravel())
    touched = np.isin(key, sk).any(1)
    mid = dict(zip(sk.tolist(), range(nv, nv + len(sk))))
    a, b = sk // nv, sk % nv
    v2 = np.vstack([v, (v[a] + v[b])/2]); c2 = np.vstack([c, (c[a] + c[b])/2])
    nf, nl, nw = [f[~touched]], [lab[~touched]], [fw[~touched]]
    tf, tl, tw = [], [], []
    for i in np.nonzero(touched)[0]:
        p, q, r = f[i]; m = [mid.get(int(k)) for k in key[i]]
        n = sum(x is not None for x in m)
        if n == 3:
            a_, b_, c_ = m; tris = [(p,a_,c_), (a_,q,b_), (c_,b_,r), (a_,b_,c_)]
        elif n == 1:
            j = [x is not None for x in m].index(True); vv = [p,q,r]; x0, x1, x2 = vv[j], vv[(j+1)%3], vv[(j+2)%3]
            tris = [(x0, m[j], x2), (m[j], x1, x2)]
        else:
            j = [x is None for x in m].index(True); vv = [p,q,r]
            x0, x1, x2 = vv[j], vv[(j+1)%3], vv[(j+2)%3]; m1, m2 = m[(j+1)%3], m[(j+2)%3]
            tris = [(x0, x1, m1), (x0, m1, m2), (m2, m1, x2)]
        tf += tris; tl += [lab[i]]*len(tris); tw += [fw[i]]*len(tris)
    return (v2, np.vstack(nf + [np.array(tf, np.int64)]), np.concatenate(nl + [np.array(tl, np.int32)]),
            np.concatenate(nw + [np.array(tw)]), c2)
# 2 = edge (x2-x0) etc: key columns are edges (0-1),(1-2),(2-0) -> m[0] on p-q, m[1] on q-r, m[2] on r-p
for lvl in range(2):
    v, f, lab, fw, c = refine_fast(v, f, lab, fw, c, region)
    cen = v[f].mean(1)
    eyebox = (fw == 0) & (cen[:,2] > 126.8) & (cen[:,2] < 130.4) & (np.abs(cen[:,1]) > 1.2) & (np.abs(cen[:,1]) < 6.8) & (cen[:,0] < 51.8)
    region = np.zeros(len(f), bool)
    for s in (-1, 1):
        ay = np.abs(cen[:,1]); u, zc = centre(s, ay)
        region |= eyebox & (np.sign(cen[:,1]) == s) & (np.abs(cen[:,2] - zc) < 0.7) & (ay > Y_IN - 0.4) & (ay < Y_OUT + 0.7)
    print('level %d: %d faces' % (lvl + 1, len(f)))
# ---- paint ----
paint = np.zeros(len(f), bool)
for s in (-1, 1):
    ay = np.abs(cen[:,1]); u, zc = centre(s, ay)
    inside = (ay >= Y_IN) & (ay <= Y_OUT)
    # crescent: lower edge follows the arc, the body sits above it
    dz = cen[:,2] - zc
    paint |= eyebox & (np.sign(cen[:,1]) == s) & inside & (dz > -0.5*half(u)) & (dz < 1.8*half(u))
before = (lab == DARK).sum(); lab[paint] = DARK
area = meshutil.face_areas(v, f)
print('painted %d faces, %.2f mm2 per eye ~%.2f' % (paint.sum(), area[paint].sum(), area[paint].sum()/2))
print(meshutil.topology_report(v, f))
np.savez_compressed('couple_fused_l.npz', v=v, f=f, c=c, who=d['who'] if len(d['who']) == len(v) else np.concatenate([d['who'], np.zeros(len(v) - len(d['who']), d['who'].dtype)]))
np.save('labels_l.npy', lab); np.save('fw_l.npy', fw)
json.dump({'t_max_mm': TMAX, 'y_in': Y_IN, 'y_out': Y_OUT, 'fit': {str(k): v_.tolist() for k, v_ in fit.items()}}, open('lashes.json', 'w'), indent=1)
