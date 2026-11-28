"""Back-view region growing (owner 2026-11-28: "man hand got blue instead of white" -- the dad's left upper arm, seen
from the back, printed navy, plus a navy patch on the lower-left of his back). Renders an orthographic back view
(face id + depth), grows a region from a seed on the dad's arm through pixels whose depth changes smoothly
(|step| < STEP mm), stopping at the silhouette where the arm passes in front of the mother's back. Faces seen in the
region that are navy -> white. env IN OUT SEED "x,z" STEP. Writes renders/backgrow.png for checking."""
import os, numpy as np, moderngl as gl
from collections import deque
from PIL import Image
z = np.load(os.environ.get('IN', 'cs_r6b.npz')); V, F, L = z['v'].astype('f4'), z['f'].astype(np.int64), z['l'].astype(int).copy()
YAW = np.radians(float(os.environ.get('YAW', '0')))      # turn the model about z first (view the back from an angle)
RZ = np.array([[np.cos(YAW), -np.sin(YAW), 0], [np.sin(YAW), np.cos(YAW), 0], [0, 0, 1]], 'f4'); V = V @ RZ.T
X0, X1, Z0, Z1, PPM = [float(t) for t in os.environ.get('WIN', '-30,45,0,100').split(',')] + [10]
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
ctx = gl.create_standalone_context(backend='egl')
prog = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; in float fid; out float yy; flat out int id;
void main(){gl_Position=vec4(-((pos.x-B.x)/(B.y-B.x)*2.-1.),(pos.z-B.z)/(B.w-B.z)*2.-1.,(-pos.y+100.)/200.,1); yy=pos.y; id=int(fid);}""",
fragment_shader="""#version 330
in float yy; flat in int id; layout(location=0) out float o; layout(location=1) out int oi; void main(){o=yy; oi=id;}""")
fb = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 1, dtype='f4'), ctx.texture((W, H), 1, dtype='i4')], depth_attachment=ctx.depth_renderbuffer((W, H)))
fb.use(); ctx.enable(gl.DEPTH_TEST); prog['B'].value = (X0, X1, Z0, Z1)
fb.color_attachments[0].write(np.full((H, W), -1e9, 'f4').tobytes()); fb.color_attachments[1].write(np.full((H, W), -1, 'i4').tobytes())
fb.clear(depth=1.0, color=(-1e9, 0, 0, 0)); 
P = V[F].reshape(-1, 3); fid = np.repeat(np.arange(len(F), dtype='f4'), 3)
ctx.vertex_array(prog, [(ctx.buffer(P.tobytes()), '3f', 'pos'), (ctx.buffer(fid.tobytes()), '1f', 'fid')]).render()
dep = np.frombuffer(fb.color_attachments[0].read(), 'f4').reshape(H, W)[::-1].copy()
ids = np.frombuffer(fb.color_attachments[1].read(), 'i4').reshape(H, W)[::-1].copy()
bg = dep < -1e8; ids[bg] = -1
lab = np.where(ids >= 0, L[np.maximum(ids, 0)], -1)
sx, sy, sz = map(float, os.environ.get('SEED', '9,60,40').split(',')); sx, sy, sz = RZ @ np.array([sx, sy, sz], 'f4'); STEP = float(os.environ.get('STEP', '0.25'))
def px(x, zz): return int((Z1 - zz) * PPM), int((X1 - x) * PPM)     # back view: screen right = -x
from scipy.ndimage import gaussian_laplace
CREASE = float(os.environ.get('CREASE', '0'))
lap = gaussian_laplace(np.where(bg, np.nan_to_num(dep.min()), dep).astype('f8'), float(os.environ.get('SIG', '3')))
crease = (lap > CREASE) if CREASE > 0 else np.zeros_like(bg)   # depth = y toward the viewer is smaller... sign checked by image
Image.fromarray((np.clip(-lap / (3 * max(CREASE, 1e-3)), -1, 1) * 127 + 128).astype('u1')).save('renders/lap.png')
print('lap pct', np.percentile(lap[~bg], [5, 25, 50, 75, 95, 99]).round(4))
ok = np.isin(lab, [2, 3]) & ~crease; reg = np.zeros((H, W), bool); q = deque([px(sx, sz)]); reg[q[0]] = True
assert ok[q[0]], 'seed not on white/navy'
while q:
    i, j = q.popleft()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        u, v = i + di, j + dj
        if 0 <= u < H and 0 <= v < W and not reg[u, v] and ok[u, v] and abs(dep[u, v] - dep[i, j]) < STEP:
            reg[u, v] = True; q.append((u, v))
hit = np.zeros(len(F), bool); np.add.at(hit, ids[reg], True)
# a face counts if most of its visible pixels are in the region
cnt_in = np.bincount(ids[reg], minlength=len(F)); cnt_all = np.bincount(ids[ids >= 0], minlength=len(F))
FR, TO = int(os.environ.get('FROM', '3')), int(os.environ.get('TO', '2'))
sel = (cnt_in > 0.5 * cnt_all) & (L == FR)
print('region %d px; label %d faces in it -> %d: %d' % (reg.sum(), FR, TO, sel.sum()))
img = np.full((H, W, 3), 255, 'u1'); col = np.array([[225, 190, 165], [60, 60, 60], [235, 235, 225], [130, 145, 205]] + [[200, 50, 50]] * 4, 'u1')
img[~bg] = col[np.clip(lab[~bg], 0, 7)]; img[reg] = (img[reg] * 0.5 + np.array([60, 200, 60]) * 0.5).astype('u1')
Image.fromarray(img).save('renders/backgrow.png')
if os.environ.get('OUT'):
    L[sel] = TO; np.savez(os.environ['OUT'], v=z['v'], f=z['f'], l=L.astype('u1'))
