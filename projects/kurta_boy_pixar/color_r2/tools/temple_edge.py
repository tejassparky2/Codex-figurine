"""kurta boy r2 (owner circle 1215, his R temple = viewer's left): the hair|skin edge on the clay crease.
Front ortho camera (along +y) at PPM; per image row the edge moves to the strongest CONCAVE crease (positive Laplacian
of the smoothed height) within SEARCH mm of the current edge (hair side = left, -x); edge positions smoothed along z
(gaussian SMOOTH_Z mm); black left of the edge, skin right, only where the label is skin/black.  Writes cls/ids for
scripts/decal_refine.py.   usage: temple_edge.py IN.npz OUTDIR"""
import sys, json
import numpy as np, cv2, moderngl as gl
from scipy import ndimage as ndi
X0, X1, Z0, Z1, PPM = -24.0, -15.5, 104.0, 126.0, 40
SEARCH, SMOOTH_Z, SIG, E_MIN = 0.9, 0.6, 0.12, 5.3
z = np.load(sys.argv[1]); V, F, L, PAR = z['v'], z['f'], z['l'].astype(np.int32), z['parent']; out = sys.argv[2]
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
T = V[F]
sel = np.where((T[:, :, 0].max(1) > X0 - 1) & (T[:, :, 0].min(1) < X1 + 1) & (T[:, :, 2].max(1) > Z0 - 1) & (T[:, :, 2].min(1) < Z1 + 1))[0]
vao = ctx.vertex_array(p, [(ctx.buffer(T[sel].astype('f4').tobytes()), '3f', 'pos')])
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(); p['B'].value = (X0, X1, Z0, Z1); vao.render()
loc = (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i8') @ np.array([1, 256, 65536])) - 1
ids = np.where(loc >= 0, sel[np.clip(loc, 0, None)], -1)
XX, ZZ = np.meshgrid((np.arange(W) + .5) / PPM + X0, Z1 - (np.arange(H) + .5) / PPM)
t = V[F[np.clip(ids, 0, None)]]; a, b, c = t[..., 0, :], t[..., 1, :], t[..., 2, :]
n = np.cross(b - a, c - a); ny = np.where(np.abs(n[..., 1]) < 1e-9, 1e-9, n[..., 1])
y = np.where(ids >= 0, a[..., 1] - (n[..., 0] * (XX - a[..., 0]) + n[..., 2] * (ZZ - a[..., 2])) / ny, np.nan)
h = -np.nan_to_num(y, nan=float(np.nanmax(y)))
sm = cv2.GaussianBlur(h.astype(np.float64), (0, 0), SIG * PPM)
crease = np.maximum(cv2.Laplacian(sm, cv2.CV_64F, ksize=3) * PPM * PPM / 4.0, 0)
lab = np.where(ids >= 0, L[np.clip(ids, 0, None)], -1)
# current edge per row: the right end of the hair body (largest black component touching the left border)
blk = lab == 1; lb, _ = ndi.label(blk); cand = np.unique(lb[:, 0]); cand = cand[cand > 0]
sz = np.bincount(lb.ravel()); body = np.isin(lb, cand[np.argsort(-sz[cand])[:1]]) if len(cand) else blk
e0 = np.full(H, np.nan); e1 = np.full(H, np.nan)
for r in range(H):
    cs = np.where(body[r])[0]
    if len(cs) == 0 or not np.any(lab[r] == 0): continue
    sk = np.where(lab[r] == 0)[0]; sk = sk[sk > cs.min()]
    if len(sk) == 0: continue
    e = sk.min()
    if e < E_MIN * PPM: continue      # rows where the first skin is the ear (left of the sideburn)
    e0[r] = e
    lo, hi = int(max(0, e - SEARCH * PPM)), int(min(W - 1, e + SEARCH * PPM))
    e1[r] = lo + int(np.argmax(crease[r, lo:hi + 1]))
ok = ~np.isnan(e1)
es = np.full(H, np.nan)
if ok.sum() > 3:
    idx = np.arange(H); f = np.interp(idx, idx[ok], e1[ok])
    es = ndi.gaussian_filter1d(f, SMOOTH_Z * PPM); es[~ok] = np.nan
cls = np.full((H, W), -1, np.int32)
for r in np.where(ok)[0]:
    m = np.isin(lab[r], [0, 1]); cols = np.arange(W)
    rr = m & (cols >= e0[r] - SEARCH * PPM * 1.5) & (cols <= e0[r] + SEARCH * PPM * 1.5)
    cls[r, rr & (cols < es[r])] = 1
    cls[r, rr & (cols >= es[r]) & ((lab[r] == 0) | body[r])] = 0   # loose black strand tips stay black
np.save(f'{out}/temple_cls.npy', cls); np.save(f'{out}/temple_ids.npy', np.where(ids >= 0, PAR[np.clip(ids, 0, None)], -1).astype('i4'))
pal = np.array([[222, 164, 133], [20, 20, 22], [244, 244, 244], [76, 44, 33]], 'u1')
def img(lb_):
    o = np.full((H, W, 3), 255, 'u1'); m = lb_ >= 0; o[m] = pal[np.clip(lb_[m], 0, 3)]; return o
cr = np.dstack([np.clip(crease / np.percentile(crease, 99) * 255, 0, 255).astype('u1')] * 3)
for r in np.where(ok)[0]:
    cr[r, int(e0[r])] = (255, 0, 0); cr[r, int(np.clip(es[r], 0, W - 1))] = (0, 255, 0)
both = np.concatenate([img(lab), img(np.where(cls >= 0, cls, lab)), cr], 1)
cv2.imwrite(f'{out}/temple_design.png', both[..., ::-1])
ch = (cls >= 0) & (cls != lab)
print(json.dumps({'rows': int(ok.sum()), 'shift_mm_p50': round(float(np.nanmedian(es - e0)) / PPM, 3),
                  'skin_to_black_mm2': round(float((ch & (cls == 1)).sum()) / PPM**2, 2),
                  'black_to_skin_mm2': round(float((ch & (cls == 0)).sum()) / PPM**2, 2), 'cam': [X0, Z1, PPM]}))
