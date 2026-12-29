"""pics.py : the cut couple put together again (heads standing on the springs), whole / leaning, and the loose parts -> heads/w/*.png"""
import sys, math; sys.path[:0] = ['scripts', 'projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q, npz_store, seat, trimesh
D = 'projects/couple_remote_bag/heads/w/'; pal = '#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11,#B9BDC4'.split(','); Q.shine(.35); Q.whiten(); S = {k: q[:3] for k, q in seat.SEATS.items()}
def L(n): z = np.load(D + n + '.npz'); return z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
def coil(x, y, zt, R=np.eye(3)):                       # the spring, both ends 3.5 mm in; bends with the head
    n = 700; t = np.linspace(0, 1, n); a = t * 2 * math.pi * 4.6; z = -3.5 + 22 * t; r = 4.675; c = np.c_[r * np.cos(a), r * np.sin(a), z - 7.5]; k = np.clip((z) / 15, 0, 1); k = k * k * (3 - 2 * k); c = (1 - k)[:, None] * c + k[:, None] * (c @ R.T); c += [x, y, zt + 7.5]; T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T, [0, 0, 1.]); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(T, u); m = 10; b = np.arange(m) * 2 * math.pi / m; v = (c[:, None] + .3 * (np.cos(b)[None, :, None] * u[:, None] + np.sin(b)[None, :, None] * w[:, None])).reshape(-1, 3); i = np.arange((n - 1) * m); j = i // m * m + (i + 1) % m; return v, np.r_[np.c_[i, j, i + m], np.c_[j, j + m, i + m]], np.full(2 * len(i), 5)
def plug(x, y, zt): u = seat.plug(x, y, zt).to_mesh(); f = np.asarray(u.tri_verts).astype(np.int64); return np.asarray(u.vert_properties)[:, :3].astype(float), f, np.ones(len(f), int)
def join(P):
    V, F, C, n = [], [], [], 0
    for v, f, l in P: V.append(v); F.append(f + n); C.append(l); n += len(v)
    return np.vstack(V), np.vstack(F), np.concatenate(C)
def couple(aw=0, am=0, axw=(0, 1, 0), axm=(0, 1, 0), lift=0, spring=True):
    P = []
    for k, a, ax in (('w', aw, axw), ('m', am, axm)):
        x, y, zt = S[k]; R = trimesh.transformations.rotation_matrix(math.radians(a), ax)[:3, :3]; pv = np.array([x, y, zt + 7.5]); P.append(L(k + '_body')); P.append(L(k + '_neck'))
        for v, f, l in (L(k + '_head'), plug(x, y, zt)): P.append(((v - pv) @ R.T + pv + [0, 0, lift], f, l))
        if spring: P.append(coil(x, y, zt, R))
    return join(P)
def studio(M): return Q.Studio(M[0].astype('f4'), M[1], M[2], pal, -1)
if __name__ == '__main__':
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('arialbd.ttf', 34)
    def sheet(I, n, w):
        o = Image.new('RGB', (len(I) * w, I[0][1].height + 60), 'white'); d = ImageDraw.Draw(o)
        for k, (t, im) in enumerate(I): o.paste(im, (k * w, 60)); d.text((k * w + 20, 12), t, fill='black', font=f)
        o.save(D + n + '.jpg', quality=93); print(n, o.size)
    s = studio(couple()); sheet([(t, s.shot(y, None, 800, 1050, fast=True)) for t, y in (('Front', 0), ('Left side', 90), ('Back', 180), ('Right side', -90))], 'p_4sides', 800)
    sheet([(t, s.shot(y, b, 800, 800, margin=-.02, elev=e, fast=True)) for t, y, e, b in (('Her neck, front', 0, 5, [-36, -6, -20, 20, 62, 86]), ('Her side', 60, 0, [-42, 2, -20, 20, 50, 90]), ('Her back', 180, 0, [-42, 2, -20, 20, 45, 90]), ('Him, front', 0, 5, [12, 42, -14, 14, 82, 108]), ('Him, side', -80, 0, [12, 46, -14, 26, 82, 112]), ('Him, back', 180, -8, [10, 46, -14, 26, 82, 112]))], 'p_necks', 800)
