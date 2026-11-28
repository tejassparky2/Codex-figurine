"""Owner 2026-11-28: "It's round neck" -> the mother's V (skin wedge down her chest) becomes a round neckline.
Boundary = a tilted plane through her two side neckline points (Lp, Rp, where the old neckline meets the back part)
and a front point Fp on the chest just below the throat: on her neck within RAD mm of the neck axis (horizontal) and in
front of y YMAX, skin above the plane, navy below. The cut is exact (corner-snapped, conforming), so the edge is smooth.
IN OUT"""
import os, numpy as np, trimesh
E = os.environ.get
z = np.load(E('IN')); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
AX = np.array(list(map(float, E('AXIS', '27,2').split(',')))); RAD = float(E('RAD', '17')); YMAX = float(E('YMAX', '12.5'))
Lp, Rp, Fp = [np.array(list(map(float, E(k).split(',')))) for k in ('LP', 'RP', 'FP')]
nrm = np.cross(Rp - Lp, Fp - Lp); nrm /= np.linalg.norm(nrm)
if nrm[2] < 0: nrm = -nrm
s = (V - Lp) @ nrm                                     # > 0 above the neckline
if E('MODE') == 'cyl':     # neckline height by direction round the neck axis: front ZF, back ZB (cosine blend), smooth
    ZF, ZB = float(E('ZF', '80.5')), float(E('ZB', '90')); u = (V[:, 1] - AX[1]) / np.maximum(np.hypot(V[:, 0] - AX[0], V[:, 1] - AX[1]), 1e-6)
    s = V[:, 2] - ((ZF + ZB) / 2 + (ZB - ZF) / 2 * u)
if E('MODE') == 'u':       # U in the FRONT view (round from the front), blending into a level back neckline ZB behind
    ZC, XC, HW, ZS, ZB = [float(E(k)) for k in ('ZC', 'XC', 'HW', 'ZS', 'ZB')]
    zu = ZC + (ZS - ZC) * np.clip((V[:, 0] - XC) / HW, -1, 1) ** 2          # flat at ZS beyond the neck sides
    w = np.clip((V[:, 1] - float(E('YB0', '6'))) / float(E('YBW', '10')), 0, 1)
    s = V[:, 2] - ((1 - w) * zu + w * ZB)
c = V[F].mean(1)
zone = np.isin(L, [0, 3]) & (np.hypot(c[:, 0] - AX[0], c[:, 1] - AX[1]) < RAD) & (c[:, 1] < YMAX) & (c[:, 1] > -6) & (c[:, 2] > 60) & (c[:, 2] < float(E('ZTOP', '92')))
TSNAP = 0.08
def snap_cut(sv, elig):
    global V, F, L
    sv = np.where(sv == 0, 1e-9, sv); ins = sv < 0; inF = ins[F]
    cand = np.flatnonzero(inF.any(1) & ~inF.all(1) & elig)
    newV, key = [], {}
    other = np.flatnonzero(inF.any(1) & ~inF.all(1) & ~elig)         # crossing faces we do not split
    oe = set(map(tuple, np.sort(np.r_[F[other][:, [0, 1]], F[other][:, [1, 2]], F[other][:, [2, 0]]], 1).tolist()))
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = sv[i] / (sv[i] - sv[j])
            if k in oe: key[k] = i if t < 0.5 else j                     # shared with an unsplit face: snap, no new vertex
            elif t < TSNAP: key[k] = i
            elif t > 1 - TSNAP: key[k] = j
            else: key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL = [], []; nV = len(V)
    # also split neighbours that share a cut edge but are outside elig, to stay conforming
    for fi in cand:
        tri = F[fi]; iv = ins[tri]; keep[fi] = False
        lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
        for poly, inside in [([v0, p01, p02], lone_in), ([p01, v1, v2, p02], not lone_in)]:
            q = []
            for x in poly:
                x = int(x)
                if not q or q[-1] != x: q.append(x)
            if len(q) > 1 and q[0] == q[-1]: q.pop()
            if len(q) < 3: continue
            ap = next((i for i, x in enumerate(q) if x >= nV), 0); q = q[ap:] + q[:ap]
            for i in range(1, len(q) - 1): addF.append((q[0], q[i], q[i + 1])); addL.append(3 if inside else 0)
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]
    return cand, len(newV)
# faces fully on one side
inz = zone & (s[F] < 0).all(1); L[inz] = 3; abz = zone & (s[F] > 0).all(1); L[abz] = 0
cand, nn = snap_cut(s, zone)
# edges cut inside the zone may border faces outside it (T-junctions): split those too, keeping their labels
E2 = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(E2, axis=0, return_counts=True)
print('plane normal', nrm.round(3), '| zone %d faces, cut %d, new vertices %d, edges not shared by 2: %d' % (zone.sum(), len(cand), nn, (cnt != 2).sum()))
m = trimesh.Trimesh(V, F, process=False)
print('watertight', m.is_watertight, 'bodies', m.body_count)
np.savez(E('OUT'), v=V, f=F.astype(np.int32), l=L.astype('u1'))
