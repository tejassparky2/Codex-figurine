"""Front + back label renders of materials.npy (or argv[1] .npy) in filament colours: renders/<argv[2]>.png"""
import sys, numpy as np, moderngl as gl
from PIL import Image
import os
z = np.load(os.environ.get('MESH', 'printable.npz')); V, F = z['v'], z['f']
lab = (z['l'] if sys.argv[1] == '-' else np.load(sys.argv[1])).astype(int)
PAL = np.array([[222, 164, 133], [20, 20, 22], [245, 245, 240], [75, 83, 32], [255, 204, 51]], 'f4') / 255
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; uniform float s; in vec3 pos; in vec3 col; in vec3 nrm; out vec3 c;
void main(){vec3 q=vec3(pos.x*s,pos.y*s,pos.z); gl_Position=vec4((q.x-B.x)/(B.y-B.x)*2.-1.,(q.z-B.z)/(B.w-B.z)*2.-1.,(q.y+80.)/160.,1);
 vec3 n=vec3(nrm.x*s,nrm.y*s,nrm.z); float l=0.55+0.45*max(dot(normalize(n),normalize(vec3(0.3,-1.,0.5))),0.); c=col*l;}""",
fragment_shader="""#version 330
in vec3 c; out vec4 o; void main(){o=vec4(c,1);}""")
T = V[F]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
buf = np.concatenate([T.reshape(-1, 3), np.repeat(PAL[lab], 3, 0), np.repeat(N, 3, 0)], 1).astype('f4')
vao = ctx.vertex_array(p, [(ctx.buffer(buf.tobytes()), '3f 3f 3f', 'pos', 'col', 'nrm')])
out = []
BB = tuple(float(t) for t in sys.argv[3].split(',')) if len(sys.argv) > 3 else (-50, 50, -2, 122)
PX = float(sys.argv[4]) if len(sys.argv) > 4 else 10.0
SIDES = [float(t) for t in sys.argv[5].split(',')] if len(sys.argv) > 5 else [1.0, -1.0]
for s in SIDES:
    W, H = int((BB[1] - BB[0]) * PX), int((BB[3] - BB[2]) * PX); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(1, 1, 1, 1)
    p['B'].value = BB; p['s'].value = s; vao.render()
    out.append(np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1])
Image.fromarray(np.concatenate(out, 1)).save('renders/%s.png' % (sys.argv[2] if len(sys.argv) > 2 else 'labels'))
print('ok')
