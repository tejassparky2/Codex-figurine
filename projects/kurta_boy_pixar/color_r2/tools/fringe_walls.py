"""kurta boy r2: hidden strand walls in the fringe take the fringe design (skin -> black only).
Faces the front camera does not see (sides of the sculpted strands) keep their old skin and show as light slivers
between the strands at yaw +-35.  A skin face whose centroid projects onto a black design pixel and lies within
BEHIND mm behind the visible surface there turns black.   usage: fringe_walls.py IN.npz OUT.npz  (reads fringe_cls.npy)"""
import sys, numpy as np, moderngl as gl
X0, Z1, PPM, ZMIN, BEHIND = -14.0, 132.0, 40, 121.3, 1.2
z = np.load(sys.argv[1]); d = {k: z[k] for k in z.files}; V, F, L = d['v'], d['f'], d['l'].copy()
cls = np.load('fringe_cls.npy'); H, W = cls.shape
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; out float yy;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); yy=pos.y;}""",
fragment_shader="""#version 330
in float yy; out vec4 o; void main(){o=vec4(yy,0,0,1);}""")
X1, Z0 = X0 + W / PPM, Z1 - H / PPM
T = V[F]; c = T.mean(1)
sel = np.where((T[:, :, 0].max(1) > X0 - 1) & (T[:, :, 0].min(1) < X1 + 1) & (T[:, :, 2].max(1) > Z0 - 1) & (T[:, :, 2].min(1) < Z1 + 1))[0]
vao = ctx.vertex_array(p, [(ctx.buffer(T[sel].astype('f4').tobytes()), '3f', 'pos')])
fb = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 4, dtype='f4')], depth_attachment=ctx.depth_renderbuffer((W, H)))
fb.use(); fb.clear(0, 0, 0, 0); p['B'].value = (X0, X1, Z0, Z1); vao.render()
yv = np.frombuffer(fb.read(components=4, dtype='f4'), dtype='f4').reshape(H, W, 4)[::-1, :, 0]
cand = sel[(L[sel] == 0) & (c[sel, 2] >= ZMIN) & (c[sel, 0] > X0) & (c[sel, 0] < X1)]
col = ((c[cand, 0] - X0) * PPM).astype(int).clip(0, W - 1); row = ((Z1 - c[cand, 2]) * PPM).astype(int).clip(0, H - 1)
behind = c[cand, 1] - yv[row, col]
m = (cls[row, col] == 1) & (behind > 0.02) & (behind < BEHIND)
A = np.linalg.norm(np.cross(T[cand, 1] - T[cand, 0], T[cand, 2] - T[cand, 0]), axis=1) / 2
L[cand[m]] = 1; d['l'] = L; np.savez(sys.argv[2], **d)
print(f'hidden strand walls skin -> black: {int(m.sum())} faces, {A[m].sum():.2f} mm2')
