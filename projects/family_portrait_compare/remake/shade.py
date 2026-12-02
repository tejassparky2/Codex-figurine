"""Grey shaded orthographic close-up of a mesh npz (v, f) to see sculpted bumps.
usage: shade.py mesh.npz out.png cx cz half_mm ppm [yaw] [elev] [--mask mask.npy]"""
import sys, numpy as np, moderngl as gl
from PIL import Image
a = sys.argv; z = np.load(a[1]); V, F = z['v'], z['f']; out = a[2]; cx, cz, hw, ppm = map(float, a[3:7])
yaw = float(a[7]) if len(a) > 7 and not a[7].startswith('--') else 0; el = float(a[8]) if len(a) > 8 and not a[8].startswith('--') else 0
mask = np.load(a[a.index('--mask')+1]) if '--mask' in a else None
n = np.cross(V[F][:,1]-V[F][:,0], V[F][:,2]-V[F][:,0]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
yr, er = np.deg2rad([yaw, el]); right = np.array([np.cos(yr), -np.sin(yr), 0]); fwd = np.array([np.sin(yr)*np.cos(er), np.cos(yr)*np.cos(er), -np.sin(er)]); up = np.cross(right, fwd)
L1 = -(fwd*.6 - up*.6 + right*.5); L1 /= np.linalg.norm(L1)
shade = np.clip(.25 + .75*np.clip(n @ L1, 0, 1) + .15*np.clip(-(n @ fwd), 0, 1), 0, 1)
col = np.repeat(np.c_[shade, shade, shade], 1, 0)
if mask is not None: col[mask] = col[mask] * [1, .45, .2]
S = int(2*hw*ppm); C = np.array([cx, 0, cz]) - fwd*0
ctx = gl.create_standalone_context(); fb = ctx.simple_framebuffer((S, S)); fb.use(); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec3 r; uniform vec3 u; uniform vec3 d; uniform vec3 C; uniform float h; in vec3 pos; in vec3 col; out vec3 c;
void main(){vec3 q=pos-C; gl_Position=vec4(dot(q,r)/h,dot(q,u)/h,dot(q,d)/300.,1); c=col;}""", fragment_shader="""#version 330
in vec3 c; out vec4 o; void main(){o=vec4(c,1);}""")
p['r'].value = tuple(right); p['u'].value = tuple(up); p['d'].value = tuple(fwd); p['C'].value = (cx, 0, cz); p['h'].value = hw
fb.clear(1, 1, 1, 1, depth=1); ctx.vertex_array(p, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos'), (ctx.buffer(np.repeat(col, 3, 0).astype('f4').tobytes()), '3f', 'col')]).render()
Image.frombytes('RGB', (S, S), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(out)
