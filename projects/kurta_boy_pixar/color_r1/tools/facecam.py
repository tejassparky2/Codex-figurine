"""kurta_boy_pixar copy of white_tee_jeans/color/tools/facecam.py (windows changed only).
Front orthographic cameras on printable.npz: whole figure at 8 px/mm and the face at 80 px/mm.
Writes r2/face_id.npy (printable face IDs) for the face window, r2/face-tex*.png and renders/bust-tex-grid.png."""
import numpy as np, moderngl as gl, sys
from PIL import Image, ImageDraw
z = np.load('printable.npz'); V, F = z['v'], z['f']; rgb = np.load('face_rgb.npy')
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
vao = ctx.vertex_array(p, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')])
def cam(X0, X1, Z0, Z1, PPM):
    W, H = int((X1-X0)*PPM), int((Z1-Z0)*PPM); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(); p['B'].value = (X0, X1, Z0, Z1); vao.render()
    return (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i4') @ np.array([1, 256, 65536])) - 1
def grid(im, X0, X1, Z0, Z1, PPM, step, path):
    d = ImageDraw.Draw(im); H = im.height
    for x in np.arange(np.ceil(X0/step)*step, X1+1e-6, step):
        px = (x-X0)*PPM; d.line([(px, 0), (px, H)], fill=(0,170,255), width=1); d.text((px+2, 2), '%g' % x, fill='blue')
    for zz in np.arange(np.ceil(Z0/step)*step, Z1+1e-6, step):
        py = (Z1-zz)*PPM; d.line([(0, py), (im.width, py)], fill=(0,170,255), width=1); d.text((2, py+2), '%g' % zz, fill='blue')
    im.save(path)
ids = cam(-32, 32, -1, 151, 8); tex = np.where(ids[..., None] >= 0, rgb[np.clip(ids, 0, None)], 255).astype('u1')
grid(Image.fromarray(tex), -32, 32, -1, 151, 8, 5, 'renders/fig-tex-grid.png')
X0, X1, Z0, Z1, PPM = -26, 24, 88, 126, 80
ids = cam(X0, X1, Z0, Z1, PPM); np.save('r2/face_id.npy', ids.astype('i4'))
tex = np.where(ids[..., None] >= 0, rgb[np.clip(ids, 0, None)], 255).astype('u1'); Image.fromarray(tex).save('r2/face-tex.png')
grid(Image.fromarray(tex).resize(((X1-X0)*20, (Z1-Z0)*20)), X0, X1, Z0, Z1, 20, 1, 'r2/face-tex-grid.png')
print('ok')
