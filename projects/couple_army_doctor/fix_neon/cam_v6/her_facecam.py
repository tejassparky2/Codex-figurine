"""Front orthographic camera over HER face at design resolution (Codex method, after claude works/.../facecam2.py).
Window x[X0,X1] z[Z0,Z1] mm at PPM px/mm; col = (x - X0)*PPM, row = (Z1 - z)*PPM.
Writes: her_tex.png (Tripo texture, from Gemini's g_textured.npz), her_ids.npy (face IDs of OUR mesh fixed.npz, -1 none),
her_lab.png (our current labels), her_tex_grid.png (texture with a 1 mm grid)."""
import numpy as np, moderngl as gl, os
from PIL import Image, ImageDraw
X0, X1, Z0, Z1, PPM = -2.0, 12.0, 112.0, 128.0, 80
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
ctx = gl.create_standalone_context(backend='egl'); fb = ctx.simple_framebuffer((W, H)); fb.use(); ctx.enable(gl.DEPTH_TEST)
pid = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+60.)/120.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
pid['B'].value = (X0, X1, Z0, Z1)
def idmap(V, F):
    vao = ctx.vertex_array(pid, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')]); fb.clear(); vao.render()
    return (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i4') @ np.array([1, 256, 65536])) - 1
t = np.load('C:/Users/tejas/Documents/Codex-figurine/neon works/g_couples/neon_build/g_textured.npz')
# g_textured is in Gemini's frame: align it to ours by matching bounding boxes (same surface, same scale expected)
z = np.load(os.environ.get('SRC', 'fixed.npz')); V, F, L = z['v'], z['f'], z['l'].astype(int)
Vt = t['v'].astype(float); print('extents ours', np.ptp(V, 0).round(2), 'textured', np.ptp(Vt, 0).round(2))
off = V.min(0) - Vt.min(0); Vt = Vt + off
tid = idmap(Vt, t['f']); tex = np.where(tid[..., None] >= 0, t['rgb'][np.clip(tid, 0, None)], 255).astype('u1')
Image.fromarray(tex).save('her_tex.png')
ids = idmap(V, F); np.save('her_ids.npy', ids.astype('i4'))
P = np.array([[226,170,150],[14,14,16],[241,236,225],[46,74,44],[255,204,51],[187,30,16],[156,166,172]], 'u1')
lab = np.where(ids[..., None] >= 0, P[L[np.clip(ids, 0, None)]], 255).astype('u1'); Image.fromarray(lab).save('her_lab.png')
im = Image.fromarray(tex); d = ImageDraw.Draw(im)
for x in range(int(X0), int(X1) + 1):
    px = (x - X0) * PPM; d.line([(px, 0), (px, H)], fill=(0, 170, 255) if x % 5 == 0 else (170, 210, 255)); d.text((px + 2, 2), str(x), fill='blue')
for zz in range(int(Z0), int(Z1) + 1):
    py = (Z1 - zz) * PPM; d.line([(0, py), (W, py)], fill=(0, 170, 255) if zz % 5 == 0 else (170, 210, 255)); d.text((2, py + 2), str(zz), fill='blue')
im.save('her_tex_grid.png'); print('camera', W, 'x', H)
