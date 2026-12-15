"""kurta boy r2 (owner circles 1215, fringe): one smooth hair edge along the sculpted lock tips.
Front ortho camera (looks along +y) on IN.npz at PPM px/mm; sculpted strands = relief (height minus a grey opening of
REL_R mm) > REL_T; new hair = black U strands next to the hair body, closed CLOSE_R mm (fills the skin notches between
lock tips), boundary gaussian SMOOTH mm; skin below stays skin.  Writes cls.npy + ids.npy (parent ids) for
scripts/decal_refine.py.   usage: fringe_fill.py IN.npz OUTDIR"""
import sys, json
import numpy as np, cv2, moderngl as gl
from scipy import ndimage as ndi
X0, X1, Z0, Z1, PPM = -14.0, 13.0, 120.0, 132.0, 40
ZMIN = 121.3                    # above both brows (tops 118.5 / 120.5)
REL_R, REL_T, CLOSE_R, SMOOTH, NEAR = 1.0, 0.05, 0.45, 0.2, 1.5
z = np.load(sys.argv[1]); V, F, L, PAR = z['v'], z['f'], z['l'].astype(np.int32), z['parent']; out = sys.argv[2]
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
sel = np.where((V[F][:, :, 0].max(1) > X0 - 1) & (V[F][:, :, 0].min(1) < X1 + 1) & (V[F][:, :, 2].max(1) > Z0 - 1) & (V[F][:, :, 2].min(1) < Z1 + 1))[0]
vao = ctx.vertex_array(p, [(ctx.buffer(V[F[sel]].astype('f4').tobytes()), '3f', 'pos')])
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(); p['B'].value = (X0, X1, Z0, Z1); vao.render()
loc = (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i8') @ np.array([1, 256, 65536])) - 1
ids = np.where(loc >= 0, sel[np.clip(loc, 0, None)], -1)
XX, ZZ = np.meshgrid((np.arange(W) + .5) / PPM + X0, Z1 - (np.arange(H) + .5) / PPM)
t = V[F[np.clip(ids, 0, None)]]; a, b, c = t[..., 0, :], t[..., 1, :], t[..., 2, :]
n = np.cross(b - a, c - a); ny = np.where(np.abs(n[..., 1]) < 1e-9, 1e-9, n[..., 1])
y = np.where(ids >= 0, a[..., 1] - (n[..., 0] * (XX - a[..., 0]) + n[..., 2] * (ZZ - a[..., 2])) / ny, np.nan)
h = -np.nan_to_num(y, nan=float(np.nanmax(y)))
k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * PPM) + 1,) * 2)
relief = h - cv2.morphologyEx(h.astype(np.float32), cv2.MORPH_OPEN, k(REL_R))
lab = np.where(ids >= 0, L[np.clip(ids, 0, None)], -1)
zone = (ZZ >= ZMIN) & np.isin(lab, [0, 1])
blk = lab == 1; lb, _ = ndi.label(blk); sz = np.bincount(lb.ravel()); sz[0] = 0; body = lb == sz.argmax()
near = cv2.dilate(body.astype('u1'), k(NEAR)) > 0
strands = (relief > REL_T) & near & zone
new = body | strands
new = cv2.morphologyEx(new.astype('u1'), cv2.MORPH_CLOSE, k(CLOSE_R)) > 0
new = ndi.gaussian_filter(new.astype(np.float32), SMOOTH * PPM) > 0.5
cls = np.full((H, W), -1, np.int32); cls[zone & new] = 1; cls[zone & ~new] = 0
np.save(f'{out}/fringe_cls.npy', cls); np.save(f'{out}/fringe_ids.npy', np.where(ids >= 0, PAR[np.clip(ids, 0, None)], -1).astype('i4'))
pal = np.array([[222, 164, 133], [20, 20, 22], [244, 244, 244], [76, 44, 33]], 'u1')
def img(lb_):
    o = np.full((H, W, 3), 255, 'u1'); m = lb_ >= 0; o[m] = pal[np.clip(lb_[m], 0, 3)]; return o
both = np.concatenate([img(lab), img(np.where(zone, cls, lab)), np.dstack([np.clip(relief * 2000, 0, 255).astype('u1')] * 3)], 0)
cv2.imwrite(f'{out}/fringe_design.png', both[..., ::-1])
ch = zone & (cls != lab)
print(json.dumps({'W': W, 'H': H, 'skin_to_black_mm2': round(float((ch & (cls == 1)).sum()) / PPM**2, 2),
                  'black_to_skin_mm2': round(float((ch & (cls == 0)).sum()) / PPM**2, 2), 'cam': [X0, Z1, PPM]}))
