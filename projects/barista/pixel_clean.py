"""Pixel-grounded clean-up (user, 2026-11-17: "check pixel by pixel before sending").
Renders the head from 7 yaws (orthographic, z-buffered face-id maps, 0.015 mm pixels). Every small dark blob
(< 2000 px) whose surrounding ring is >= 70% skin pixels is a speck in the skin. Its faces become skin if they
are in the hair (silver) slot. Only faces on the FACE (y < 8) are changed: the first run without that limit punched skin holes through the
side and back hair, where skin-coloured grooves fool the ring test. Repeats until no view finds any. Dark-brown specks are only reported (eyes and
mouth use dark brown on purpose).
Run after fix_eye.py and face_lines.py; then variants.py."""
import os, sys, subprocess, numpy as np
from pathlib import Path
from scipy import ndimage
JOB = Path(__file__).resolve().parent; EV = sys.argv[1]; TMP = Path(sys.argv[2])
d = np.load(JOB/'mesh_tripo_fixed.npz'); cen = d['v'][d['f']].mean(1)
# hair-zone guard: area-weighted silver share within 1.0 mm, on the labels as they arrive. Sideburns have
# skin-coloured grooves that fool the ring test (a y-limit alone still punched holes in them); there the
# silver share is high, while a crease speck on the cheek sits in > 65% skin.
import sys as _s; _s.path.insert(0, str(JOB.parents[1]/'scripts')); import meshutil
from scipy.spatial import cKDTree
_lab0 = np.load(JOB/'labels.npy'); _area = meshutil.face_areas(d['v'], d['f'])
_hd = np.nonzero((cen[:,2] > 117) & (cen[:,1] < 8))[0]; _tr = cKDTree(cen[_hd])
_sil = np.nonzero((_lab0 == 5) & (cen[:,2] > 117) & (cen[:,1] < 8))[0]
_share = np.zeros(len(cen))
for _i in range(0, len(_sil), 20000):
    _q = _sil[_i:_i+20000]
    for _f, _nb in zip(_q, _tr.query_ball_point(cen[_q], 1.0)):
        _nb = _hd[_nb]; _share[_f] = _area[_nb][_lab0[_nb] == 5].sum() / _area[_nb].sum()
HAIRZONE = _share > 0.35
print('hair-zone guard: %d of %d face-area silver faces protected' % (int(HAIRZONE[_sil].sum()), len(_sil)), flush=True)
VIEWS = [(0,'-14,18'), (26,'-12,18'), (-26,'-16,14'), (55,'-8,24'), (-55,'-24,8')]
for it in range(6):
    lab = np.load(JOB/'labels.npy'); show = lab.copy()
    show[(lab == 5) & (cen[:,2] > 117)] = 3; show[show == 2] = 3; show[show == 5] = 0
    np.save(TMP/'pc.npy', show); total = set(); brown = 0
    for yaw, xw in VIEWS:
        env = dict(os.environ, YAW=str(yaw), WIN=xw+',118,146', PX='0.015', K='100')
        subprocess.run([sys.executable, '-E', EV, str(JOB/'mesh_tripo_fixed.npz'), str(TMP/'pc.png'), str(TMP/'pc.npy')], env=env, check=True, capture_output=True)
        fm = np.load(TMP/'pc.png.fmap.npy'); L = np.where(fm >= 0, show[np.maximum(fm, 0)], -1)
        for k in (3, 1):
            cc, n = ndimage.label(L == k)
            if n == 0: continue
            sz = ndimage.sum(np.ones_like(cc), cc, range(1, n+1))
            for bi in np.nonzero(sz < 2000)[0] + 1:
                sl = ndimage.find_objects(cc == bi)[0] if False else None
            objs = ndimage.find_objects(cc)
            for bi, ob in enumerate(objs, 1):
                if ob is None or sz[bi-1] >= 2000: continue
                y0, y1 = max(ob[0].start-3, 0), ob[0].stop+3; x0, x1 = max(ob[1].start-3, 0), ob[1].stop+3
                m = cc[y0:y1, x0:x1] == bi; ring = ndimage.binary_dilation(m, iterations=3) & ~m
                r = L[y0:y1, x0:x1][ring]; r = r[r >= 0]
                if len(r) and (r == 4).mean() >= 0.7:
                    fs = np.unique(fm[y0:y1, x0:x1][m])
                    if k == 3: total.update(fs[(lab[fs] == 5) & (cen[fs,1] < 8) & ~HAIRZONE[fs]].tolist())
                    else: brown += len(fs)
    total = np.array(sorted(total), int)
    print('pass %d: %d hair-slot faces seen as specks in skin -> skin; dark-brown speck faces (reported): %d' % (it+1, len(total), brown), flush=True)
    if len(total) == 0: break
    lab[total] = 4; np.save(JOB/'labels.npy', lab)
