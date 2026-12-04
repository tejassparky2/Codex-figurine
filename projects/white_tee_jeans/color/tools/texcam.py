"""Front (or back with --back) texture render of printable.npz/face_rgb.npy in a window with a mm grid.
texcam.py out.png X0 X1 Z0 Z1 PPM STEP [--back]"""
import sys, numpy as np, moderngl as gl
from PIL import Image, ImageDraw
out, X0, X1, Z0, Z1, PPM, STEP = sys.argv[1], *map(float, sys.argv[2:8]); back = '--back' in sys.argv
z = np.load('printable.npz'); V, F = z['v'].copy(), z['f']; rgb = np.load('face_rgb.npy')
if back: V[:, 0] *= -1; V[:, 1] *= -1
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
vao = ctx.vertex_array(p, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')])
W, H = int((X1-X0)*PPM), int((Z1-Z0)*PPM); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(); p['B'].value = (X0, X1, Z0, Z1); vao.render()
ids = (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i4') @ np.array([1, 256, 65536])) - 1
im = Image.fromarray(np.where(ids[..., None] >= 0, rgb[np.clip(ids, 0, None)], 255).astype('u1')); d = ImageDraw.Draw(im)
for x in np.arange(np.ceil(X0/STEP)*STEP, X1+1e-6, STEP):
    px = (x-X0)*PPM; d.line([(px, 0), (px, H)], fill=(0,170,255)); d.text((px+2, 2), '%g' % (-x if back else x), fill='blue')
for zz in np.arange(np.ceil(Z0/STEP)*STEP, Z1+1e-6, STEP):
    py = (Z1-zz)*PPM; d.line([(0, py), (W, py)], fill=(0,170,255)); d.text((2, py+2), '%g' % zz, fill='blue')
im.save(out); print('ok')
