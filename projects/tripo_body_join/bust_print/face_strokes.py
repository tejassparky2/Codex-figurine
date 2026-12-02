"""Redraw brows and lash lines on both faces from the art, locally registered.

The global silhouette fit puts the art's eyes 1-2 mm off the sculpted lids (the
art and the sculpt are two drawings of the same couple). Tripo's own texture is
aligned to the sculpt, so per view and per face the art's dark-stroke map is slid
(+-3 mm) onto Tripo's dark-stroke map by normalised cross-correlation, and only
then sampled. Lips stay as the clean pass had them (the art's skin flush would
otherwise paint red onto the groom's cheeks)."""
import numpy as np, trimesh, json, sys
from PIL import Image
from scipy import ndimage
from collections import deque
sys.path.insert(0, '../../../scripts'); import meshutil
from colorspace import srgb_to_lab
WHITE, DARK, RED, BLUE, SKIN, GOLD = range(6)
d = np.load('bust_r.npz'); v, f, c0 = d['v'], d['f'], d['c'].astype(float)
lab = np.load('labels.npy').astype(np.int32).copy(); FACE = np.load('face_mask.npy')
n = len(f); area = meshutil.face_areas(v, f); cen = v[f].mean(1)
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]])
vn = np.zeros_like(v); [np.add.at(vn, f[:,k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:,None] + 1e-12
P = json.load(open('projection.json'))
src = open('project_photos.py').read()
code = src.split('acc = np.zeros')[0].replace("d = np.load('bust_r.npz'); v, f, c0 = d['v'], d['f'], d['c'].astype(float)", "")
ns = {'v': v, 'f': f}; exec(code, ns)     # one dict = shared globals, so the helpers see each other
L0 = srgb_to_lab(c0)[:,0]                                   # Tripo texture lightness per vertex
# face zones per person (vertex level)
vf = np.zeros(len(v), bool); vf[f[FACE].ravel()] = True
who = np.where(v[:,2] < 75, 0, 1)                           # 0 bride, 1 groom (zones are split by height)
accD = np.zeros(len(v)); wsum = np.zeros(len(v))
for name, path in ns['VIEWS'].items():
    a, im = ns['img_mask'](path); cam = ns['DIRS'][P[name]['camera']]
    mm, geo = ns['mesh_mask'](cam, False); sc, s, tx, ty = ns['fit'](mm, im); x0, y0, W, H = geo
    r, u = ns['basis'](cam); X = v @ r; Y = v @ u; Z = v @ cam
    px = (X - x0)/ns['PX']; py = (H - 1) - (Y - y0)/ns['PX']; ix = px*s + tx; iy = py*s + ty
    zb = np.full((H, W), -1e9); pi, pj = py.astype(int).clip(0, H-1), px.astype(int).clip(0, W-1)
    np.maximum.at(zb, (pi, pj), Z); zb = ndimage.maximum_filter(zb, size=3)
    vis = Z >= zb[pi, pj] - 0.35; facing = vn @ cam
    Aart = srgb_to_lab(a.reshape(-1,3)).reshape(a.shape)[...,0]
    Hh, Ww = a.shape[:2]
    for w_ in (0, 1):
        sel = vf & (who == w_) & vis & (facing > 0.3)
        if sel.sum() < 500: continue
        xs, ys = ix[sel], iy[sel]
        bx0, bx1 = int(xs.min())-30, int(xs.max())+30; by0, by1 = int(ys.min())-30, int(ys.max())+30
        bx0, by0 = max(bx0, 0), max(by0, 0); bx1, by1 = min(bx1, Ww-1), min(by1, Hh-1)
        T = np.zeros((by1-by0, bx1-bx0)); cnt = np.zeros_like(T)
        jj = (xs - bx0).astype(int); ii = (ys - by0).astype(int); ok = (ii >= 0) & (ii < T.shape[0]) & (jj >= 0) & (jj < T.shape[1])
        np.add.at(T, (ii[ok], jj[ok]), (L0[sel][ok] < 42).astype(float)); np.add.at(cnt, (ii[ok], jj[ok]), 1)
        T = np.where(cnt > 0, T/np.maximum(cnt, 1), 0); T = ndimage.gaussian_filter(T, 1.5)
        Aw = ndimage.gaussian_filter((Aart[by0:by1, bx0:bx1] < 42).astype(float), 1.5)
        valid = ndimage.binary_dilation(cnt > 0, iterations=2)
        best = (-1, 0, 0)
        for dy in range(-30, 31, 1):
            for dx in range(-30, 31, 1):
                Sh = np.roll(np.roll(Aw, -dy, 0), -dx, 1)
                a1 = T[valid]; b1 = Sh[valid]
                if a1.std() < 1e-6 or b1.std() < 1e-6: continue
                ncc = np.corrcoef(a1, b1)[0, 1]
                if ncc > best[0]: best = (ncc, dx, dy)
        ncc, dx, dy = best
        print('%-5s %s: art shifted by (%+d, %+d) px = (%+.1f, %+.1f) mm, NCC %.2f' % (name, ('bride', 'groom')[w_], dx, dy, dx*ns['PX']/s, dy*ns['PX']/s, ncc))
        if ncc < 0.25: continue
        sx, sy = xs + dx, ys + dy
        ok2 = (sx >= 0) & (sx < Ww-1) & (sy >= 0) & (sy < Hh-1)
        idx = np.nonzero(sel)[0][ok2]
        darkv = (Aart[sy[ok2].astype(int), sx[ok2].astype(int)] < 42).astype(float)
        wv = np.clip(facing[idx], 0, 1)**4
        accD[idx] += darkv*wv; wsum[idx] += wv
vdark = np.where(wsum > 0, accD/np.maximum(wsum, 1e-9), np.nan)
fd = vdark[f].mean(1)
# erase Tripo strokes in the faces, then redraw from the registered art
ei, ej = trimesh.Trimesh(v, f, process=False).face_adjacency.T
nb = [[] for _ in range(n)]
for a_, b_ in zip(ei, ej): nb[a_].append(b_); nb[b_].append(a_)
def comps(mask):
    seen = np.zeros(n, bool)
    for st in np.nonzero(mask)[0]:
        if seen[st]: continue
        comp = [st]; seen[st] = True; q = deque([st])
        while q:
            x = q.popleft()
            for y in nb[x]:
                if mask[y] and not seen[y]: seen[y] = True; comp.append(y); q.append(y)
        yield np.array(comp)
have = FACE & ~np.isnan(fd)
erased = 0
for comp in comps((lab == DARK) & FACE):
    if area[comp].sum() < 60 and have[comp].mean() > 0.5: lab[comp] = SKIN; erased += len(comp)
paint = have & (lab == SKIN) & (fd > 0.5)
lab[paint] = DARK
dropped = 0
for comp in comps((lab == DARK) & FACE):
    if area[comp].sum() < 0.8: lab[comp] = SKIN; dropped += len(comp)   # nostril shadow dots; lash lines are > 1 mm2
print('erased %d Tripo stroke faces, painted %d art stroke faces, dropped %d specks' % (erased, paint.sum(), dropped))
np.save('labels_face.npy', lab)
PAL = json.load(open('color.json'))['palette']
pct = {PAL[i]: round(float(100*area[lab==i].sum()/area.sum()), 2) for i in range(6)}
C = json.load(open('color.json')); C['area_percent'] = pct; json.dump(C, open('color_face.json','w'), indent=2)
