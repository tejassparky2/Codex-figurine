"""Colour the bust from the four ChatGPT views it was generated from.

Each image is an orthographic-looking view. For each one: pick which side of the
mesh it shows (and whether it is mirrored) by silhouette IoU, register it to the
mesh silhouette (scale + shift, refined by IoU search), z-buffer the mesh from that
side, and sample the image at every vertex that is visible there. Views are blended
with weight (n . view)^4 so each point takes its colour from the view facing it most
squarely. Vertices no view sees keep Tripo's texture colour."""
import numpy as np
from PIL import Image
from scipy import ndimage
d = np.load('bust_r.npz'); v, f, c0 = d['v'], d['f'], d['c'].astype(float)
# vertex normals
fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]])
vn = np.zeros_like(v); [np.add.at(vn, f[:,k], fn) for k in range(3)]
vn /= np.linalg.norm(vn, axis=1)[:,None] + 1e-12
PX = 0.1                                    # mm per z-buffer pixel
VIEWS = {'front': '../regen/bust_cg/front.png', 'back': '../regen/bust_cg/back.png',
         'right': '../regen/bust_cg/right.png', 'left': '../regen/bust_cg/left.png'}
DIRS = {'-Y': np.array([0,-1,0.]), '+Y': np.array([0,1,0.]), '-X': np.array([-1,0,0.]), '+X': np.array([1,0,0.])}
def basis(cam):                             # camera at +cam looking -cam; returns (right, up)
    fwd = -cam; up = np.array([0,0,1.]); r = np.cross(fwd, up); return r/np.linalg.norm(r), up
def mesh_mask(cam, mirror):
    r, u = basis(cam); X = v @ r; Y = v @ u
    if mirror: X = -X
    x0, y0 = X.min(), Y.min(); W = int((X.max()-x0)/PX)+2; H = int((Y.max()-y0)/PX)+2
    m = np.zeros((H, W), bool); m[((Y-y0)/PX).astype(int), ((X-x0)/PX).astype(int)] = True
    m = ndimage.binary_closing(m, iterations=3); m = ndimage.binary_fill_holes(m)
    return m[::-1], (x0, y0, W, H)
def img_mask(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    m = a.min(2) < 236; m = ndimage.binary_opening(m, iterations=2); m = ndimage.binary_fill_holes(m)
    lab, n = ndimage.label(m); sizes = ndimage.sum(m, lab, range(1, n+1)); m = lab == (np.argmax(sizes)+1)
    return a, m
def fit(mm, im):
    """similarity (scale, shift) mapping mesh-mask pixels onto image pixels, by bbox then IoU search"""
    ys, xs = np.nonzero(mm); yi, xi = np.nonzero(im)
    s = (yi.max()-yi.min())/(ys.max()-ys.min())
    tx = xi.min() - s*xs.min(); ty = yi.min() - s*ys.min()
    def iou(s, tx, ty):
        H, W = im.shape; yy = (ys*s+ty).astype(int); xx = (xs*s+tx).astype(int)
        ok = (yy>=0)&(yy<H)&(xx>=0)&(xx<W); m = np.zeros_like(im); m[yy[ok], xx[ok]] = True
        m = ndimage.binary_closing(m, iterations=2)
        return (m & im).sum()/(m | im).sum()
    best = (iou(s, tx, ty), s, tx, ty)
    for step in (8, 4, 2, 1):
        improved = True
        while improved:
            improved = False
            for ds, dx, dy in ((1+0.004*step,0,0),(1-0.004*step,0,0),(1,step,0),(1,-step,0),(1,0,step),(1,0,-step)):
                cand = (best[1]*ds, best[2]+dx, best[3]+dy)
                sc = iou(*cand)
                if sc > best[0]: best = (sc, *cand); improved = True
    return best
acc = np.zeros((len(v), 3)); wsum = np.zeros(len(v)); report = {}
for name, path in VIEWS.items():
    a, im = img_mask(path)
    cands = []
    for dn, cam in DIRS.items():
        for mirror in (False,):          # a real camera never mirrors; mirrored fits alias front<->back
            mm, geo = mesh_mask(cam, mirror)
            sc = fit(mm, im); cands.append((sc[0], dn, mirror, sc, geo))
    cands.sort(key=lambda t: -t[0]); iou_, dn, mirror, (sc_, s, tx, ty), (x0, y0, W, H) = cands[0]
    print('%-5s -> camera %s%s  IoU %.3f  (next best %.3f %s%s)' % (name, dn, ' mirrored' if mirror else '', iou_, cands[1][0], cands[1][1], ' m' if cands[1][2] else ''))
    report[name] = {'camera': dn, 'mirror': mirror, 'iou': iou_}
    cam = DIRS[dn]; r, u = basis(cam); X = v @ r; Y = v @ u; Z = v @ cam      # Z: larger = nearer the camera
    if mirror: X = -X
    px = (X - x0)/PX; py = (H - 1) - (Y - y0)/PX                                 # mesh-mask pixel coords
    ix = px*s + tx; iy = py*s + ty                                              # image pixel coords
    # z-buffer in mesh-mask pixels
    zb = np.full((H, W), -1e9); pi, pj = py.astype(int).clip(0, H-1), px.astype(int).clip(0, W-1)
    np.maximum.at(zb, (pi, pj), Z); zb = ndimage.maximum_filter(zb, size=3)
    vis = Z >= zb[pi, pj] - 0.35
    facing = vn @ cam; w = np.where(facing > 0.35, np.clip(facing, 0, 1)**6, 0) * vis   # no grazing views: they smear
    inner = ndimage.binary_erosion(im, iterations=4)                                    # never sample the white background
    Hh, Ww = a.shape[:2]; ok = (ix >= 0) & (ix < Ww-1) & (iy >= 0) & (iy < Hh-1) & (w > 0)
    ok[ok] &= inner[iy[ok].astype(int), ix[ok].astype(int)]
    xi, yi = ix[ok], iy[ok]; x0i, y0i = xi.astype(int), yi.astype(int); fx, fy = (xi-x0i)[:,None], (yi-y0i)[:,None]
    col = (a[y0i, x0i]*(1-fx)*(1-fy) + a[y0i, x0i+1]*fx*(1-fy) + a[y0i+1, x0i]*(1-fx)*fy + a[y0i+1, x0i+1]*fx*fy)
    acc[ok] += col*w[ok,None]; wsum[ok] += w[ok]
    print('       %d vertices visible & facing (%.0f%%)' % ((w > 0).sum(), 100*(w > 0).mean()))
got = wsum > 1e-6
c = c0.copy(); c[got] = acc[got]/wsum[got,None]
print('coloured from photos: %.1f%% of vertices; rest keep the Tripo texture' % (100*got.mean()))
np.savez_compressed('bust_photo.npz', v=v, f=f, c=c, got=got)
import json; json.dump(report, open('projection.json','w'), indent=1)
