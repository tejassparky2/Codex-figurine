"""design the r7 fixtures: snap each candidate onto the real boundary of the r7 file, check r6 vs r7.
usage: fxdesign.py R6_DIR R7_DIR OUT.json"""
import sys, json, copy
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, '.')
import fxq
from pipeline import fixtures as FX
from pipeline import boundary as B

r6d, r7d, outp = sys.argv[1], sys.argv[2], sys.argv[3]
circ0 = FX.load('../circles.json')
NAMES = {n: i for i, n in enumerate(circ0['palette'])}       # skin 0 black 1 white 2 gold 3 purple 4
P6 = {p: (V, F, L, c) for p, V, F, L, c in fxq.load_parts(r6d)}
P7 = {p: (V, F, L, c) for p, V, F, L, c in fxq.load_parts(r7d)}
HERO = [0.342, 0.9397, 0.0]


def boundary_points(part, a, b, c, r):
    V, F, L, cen = P7[part]
    ids = np.flatnonzero(np.linalg.norm(cen - np.asarray(c, float), axis=1) < r)
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), a, b)
    return (topo.V[topo.ev[eid, 0]] + topo.V[topo.ev[eid, 1]]) / 2


def snap(part, at, a, b, r=2.0):
    P = boundary_points(part, a, b, at, r)
    if not len(P):
        return at
    return np.round(P[cKDTree(P).query(np.asarray(at, float))[1]], 3).tolist()


def hairline(part, a, b, c, r, zmin, step):
    """points every `step` mm along the longest a|b chain in a ball"""
    V, F, L, cen = P7[part]
    ids = np.flatnonzero((np.linalg.norm(cen - np.asarray(c, float), axis=1) < r) & (cen[:, 2] > zmin))
    topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids].astype(np.int64), a, b)
    best = max(B._chains(topo.ev[eid], topo.V), key=len)
    Pc = topo.V[best]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pc, axis=0), axis=1))]
    t = np.arange(step / 2, s[-1], step)
    return [np.round([np.interp(q, s, Pc[:, k]) for k in range(3)], 3).tolist() for q in t], float(s[-1])


S, K, W, G, PU = 0, 1, 2, 3, 4
C = []
def fx(id_, part, note, at, radius, expect, view=HERO, snap_ab=None, more=None, snap_r=2.0):
    if snap_ab:
        at = snap(part, at, *snap_ab, r=snap_r)
    d = dict(id=id_, round=7, part=part, note=note, at=at, radius=radius, view_dir=view, expect=expect)
    if more:
        d['more_at'] = more
    C.append(d)

CB = lambda a, b, **k: dict(kind='clean_boundary', colours=[a, b], max_islands=0, **k)
NOT = lambda c, mm2: dict(kind='not', colour=c, max_mm2=mm2)

# bride-1: her left temple hairline beside the outer end of her left eye / brow
fx('r7.B1 bride L temple hairline', 'bride', 'owner r7 circle bride-1 "Hairs looks jagged": spiky hair edge at her left temple '
   'beside the eye; r7 = snap on the sculpt crease + designed smooth line', [4.0, -10.3, 96.2], 1.2, CB('skin', 'black'),
   view=[-0.6, 0.8, 0.0], snap_ab=(S, K))
# bride-2: inner end of her right upper lash (blunt, notched) + black dots between the white and the skin
fx('r7.B2 bride R lash inner end', 'bride', 'owner r7 circle bride-2: the inner end of her right upper lash was cut off '
   'square with a notch; r7 = tapered end (taper.py, designed)', [-8.36, -14.96, 92.58], 0.45,
   CB('skin', 'black', allow=['white']), view=[0, 1, 0], snap_ab=(S, K))
fx('r7.B2 bride R eye inner corner dots', 'bride', 'owner r7 circle bride-2: black dots on the white|skin edge of her right eye '
   'inner corner', [-8.6, -14.3, 91.75], 0.5, NOT('black', 0.001), view=[0, 1, 0])
# bride-3: right ear: the hanging hair lock (ragged tip) + gold specks off the earring
fx('r7.B3 bride R ear lock', 'bride', 'owner r7 circle bride-3: the sculpted hair lock in front of her right ear had a ragged '
   'part-skin tip; r7 = whole lock black on its crease outline', [-20.3, -11.8, 88.6], 0.9, CB('skin', 'black'),
   snap_ab=(S, K))
fx('r7.B3 bride R ear lock tip', 'bride', 'owner r7 circle bride-3: the lowest 1 mm of the sculpted lock was skin in r6 (the '
   'ragged tip); r7 = black down to the crease', [-20.35, -11.55, 88.9], 0.3, dict(kind='colour', colour='black', min_share=0.95),
   view=[0.45, 0.8, 0.4])
fx('r7.B3 bride R earring wing', 'bride', 'owner r7 circle bride-3: gold / black specks on the cheek beside the earring',
   [-20.35, -8.3, 87.05], 0.6, NOT('gold', 0.005))
# bride-4: her left armhole seam
fx('r7.B4 bride L armhole seam', 'bride', 'owner r7 circle bride-4: stair-stepped gold|skin seam at her left armpit (seen '
   'through the gap); r7 = designed smooth line (csmooth sigma 0.35) along the visible part of the seam, which already sits on '
   'the crease; judged square-on to the seam (view = minus its normal: from the hero view the 0.8 mm circle also takes in the '
   'arm behind and splits the edge into fragments)', [4.28, 2.9, 65.1], 0.8, CB('gold', 'skin'),
   snap_ab=(G, S), view=[-0.76, 0.62, -0.18])
# bride-5: skin patch on her right gown flank under the cape
fx('r7.B5 bride R gown flank', 'bride', 'owner r7 circle bride-5: skin (texture bleed) on her gown flank under the cape, '
   'seen between her arm and the cape edge; r7 = gold', [-18.19, -4.05, 55.71], 1.2, NOT('skin', 0.01))
# groom-1: the whole forehead hairline
pts, ln = hairline('groom', K, S, (27, -10, 114), 14, 109, 3.0)
print('groom hairline chain', round(ln, 1), 'mm,', len(pts), 'circles')
fx('r7.G1 groom forehead hairline', 'groom', f'owner r7 circle groom-1: notched forehead hairline; the whole hairline is the '
   f'target ({len(pts)} circles along {ln:.0f} mm); r7 = designed smooth line (csmooth sigma 0.5)', pts[0], 1.5,
   CB('skin', 'black'), view=[0, 1, 0], more=pts[1:])
# groom-2: his left cheek beard edge by the moustache end / ear
fx('r7.G2 groom L cheek beard edge', 'groom', 'owner r7 circle groom-2: ragged beard edge on his left cheek', [35.1, -16.1, 96.2],
   1.5, CB('skin', 'black'), snap_ab=(S, K), snap_r=4.0, view=[-0.5, 0.86, 0])
fx('r7.G2 groom L ear blot', 'groom', 'owner r7 circle groom-2: black blot behind his left ear (no sculpt)', [41.55, -2.9, 98.83],
   0.6, NOT('black', 0.005), view=[-0.95, 0.3, 0])
# groom-3: his right cheek beard edge
fx('r7.G3 groom R cheek beard edge', 'groom', 'owner r7 circle groom-3: ragged beard edge on his right cheek', [16.4, -8.3, 94.3],
   1.5, CB('skin', 'black'), snap_ab=(S, K), snap_r=4.0, view=[0.6, 0.8, 0])

circ = dict(job=circ0['job'], palette=circ0['palette'], fixtures=C)
for nm, P in (('r6', fxq.load_parts(r6d)), ('r7', fxq.load_parts(r7d))):
    rows, fail = fxq.check(P, circ)
    print(f'== {nm}: {len(rows) - fail} of {len(rows)} pass')
    for r in rows:
        print(f"   {r['status']:6s} {r['id']:<34s} {r['detail']}")
json.dump(circ, open(outp, 'w'), indent=1)
print('wrote', outp)
