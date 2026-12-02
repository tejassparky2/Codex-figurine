"""Before/after sheet of the largest label changes between two npz (same mesh): each spot rendered from its own normal,
only the surface within R mm of the spot (so nothing in front hides it). usage: chk_moves.py before.npz after.npz out.png [n]"""
import sys, os, subprocess, numpy as np, trimesh
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
N = ['skin', 'black', 'white', 'green', 'yellow']
P = np.array([[230, 186, 168], [20, 20, 22], [241, 236, 225], [46, 74, 44], [255, 204, 51]], 'u1')
b4, b5, out = sys.argv[1:4]; nshow = int(sys.argv[4]) if len(sys.argv) > 4 else 12
a4, a5 = np.load(b4), np.load(b5); V, F = a5['v'], a5['f'].astype(np.int64); L4, L5 = a4['l'].astype(int), a5['l'].astype(int)
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; c = m.triangles_center; nr = m.face_normals; a, b = m.face_adjacency.T
ch = L4 != L5; key = L4 * 5 + L5; ok = ch[a] & ch[b] & (key[a] == key[b])
nc, comp = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(comp, A * ch, nc); big = np.argsort(-ca)[:nshow]
tiles = []
for ci in big:
    f = comp == ci; k = key[f][0]; cc = np.average(c[f], 0, A[f]); nn = (nr[f] * A[f, None]).sum(0); nn /= np.linalg.norm(nn)
    yaw = np.degrees(np.arctan2(-nn[0], -nn[1])); el = np.degrees(np.arcsin(np.clip(-nn[2], -0.9, 0.9)))
    sub = np.linalg.norm(c - cc, axis=1) < 6.0
    # drop surfaces in FRONT of the spot along the view direction
    a_ = np.deg2rad(yaw); e_ = np.deg2rad(el); fwd = np.array([np.sin(a_) * np.cos(e_), np.cos(a_) * np.cos(e_), -np.sin(e_)])
    sub &= ((c - cc) @ fwd) > -1.5
    fs = np.flatnonzero(sub); vs, inv = np.unique(F[fs], return_inverse=True)
    np.savez('_sub.npz', v=V[vs], f=inv.reshape(-1, 3))
    row = []
    for L_, tag in [(L4, 'before'), (L5, 'after')]:
        np.save('_rgb.npy', P[L_[fs]])
        subprocess.run([sys.executable, 'zoomrgb.py', '_rgb.npy', '_t.png', *map(str, cc), '3.5', str(yaw), '60', str(el)], env={**os.environ, 'MESH': '_sub.npz'}, check=True)
        im = Image.open('_t.png').resize((260, 260)); ImageDraw.Draw(im).text((4, 4), tag, fill=(220, 0, 160)); row.append(im)
    t = Image.new('RGB', (530, 280), 'white'); t.paste(row[0], (0, 20)); t.paste(row[1], (270, 20))
    ImageDraw.Draw(t).text((4, 4), '%s -> %s %.1f mm2 (%.1f %.1f %.1f)' % (N[k // 5], N[k % 5], ca[ci], *cc), fill=(0, 0, 0)); tiles.append(t)
cols = 3; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (530 * cols, 280 * rows), 'white')
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * 530, (i // cols) * 280))
sheet.save(out); print('ok', len(tiles))
