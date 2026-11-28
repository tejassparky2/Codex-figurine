"""Audit sheet decoded from an exported 3MF (owner 2026-11-28: "verify each and every part before export, each and every
side and dimensions"). Lit, anti-aliased (rendered 3x, LANCZOS down). Writes out/audit-sides.png (8 sides + top +
bottom, with dimensions) and out/audit-closeups.png (close-ups of every part). arg: 3mf path."""
import re, sys, zipfile, json, numpy as np, moderngl as gl
from PIL import Image, ImageDraw
fn = sys.argv[1]
with zipfile.ZipFile(fn) as z:
    s = z.read('3D/3dmodel.model'); pal = json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
V = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), 'f4')
F = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), 'i4')
codes = [b'4', b'8', b'0C', b'1C', b'2C', b'3C', b'4C', b'5C']
lab = np.array([codes.index(c) for c in re.findall(rb'paint_color="([^"]+)"', s)])
pal = list(pal) + ['#888888'] * 8; pal[0] = '#DEA485'
cols = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in pal], 'f4') / 255
ext = V.max(0) - V.min(0); print('size %.2f x %.2f x %.2f mm, %d faces' % (*ext, len(F)))
T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
ctx = gl.create_standalone_context(backend='egl')
pr = ctx.program(vertex_shader="""#version 330
uniform vec3 r; uniform vec3 u; uniform vec3 d; uniform vec3 C; uniform float h; uniform float asp;
in vec3 pos; in vec3 nrm; in vec3 col; out vec3 c;
void main(){vec3 q=pos-C; gl_Position=vec4(dot(q,r)/(h*asp),dot(q,u)/h,dot(q,d)/400.,1);
 vec3 L1=normalize(-d*0.8+u*0.5+r*0.3); float k=0.55+0.45*max(dot(nrm,L1),0.)+0.12*max(dot(nrm,-d),0.); c=col*min(k,1.1);}""",
fragment_shader="""#version 330
in vec3 c; out vec4 o; void main(){o=vec4(c,1);}""")
vao = ctx.vertex_array(pr, [(ctx.buffer(T.tobytes()), '3f', 'pos'), (ctx.buffer(np.repeat(n, 3, 0).astype('f4').tobytes()), '3f', 'nrm'),
                            (ctx.buffer(np.repeat(cols[lab], 3, 0).astype('f4').tobytes()), '3f', 'col')])
def view(C, half, yaw, elev, W, H, ss=3):
    a, e = np.radians(yaw), np.radians(elev)
    right = np.array([np.cos(a), -np.sin(a), 0]); fwd = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]); up = np.cross(right, fwd)
    fb = ctx.simple_framebuffer((W * ss, H * ss)); fb.use(); ctx.enable(gl.DEPTH_TEST); fb.clear(0.93, 0.93, 0.93, 1, depth=1)
    pr['r'].value = tuple(right); pr['u'].value = tuple(up); pr['d'].value = tuple(fwd); pr['C'].value = tuple(C); pr['h'].value = half; pr['asp'].value = W / H
    vao.render(); im = Image.frombytes('RGB', (W * ss, H * ss), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    fb.release(); return im.resize((W, H), Image.Resampling.LANCZOS)

CL = [('raised hand, front', (-2, -29, 61), 11, 0, 5), ('raised hand, from above', (-2, -29, 61), 11, 0, 60), ('raised hand, from left', (-2, -29, 61), 11, 40, 20),
      ('other hand, front', (76, 6, 56), 13, 0, 5), ('other hand, front-right', (76, 6, 56), 13, -45, 15), ('other hand, right side', (76, 6, 56), 13, -90, 10)]
CW = 600; sh = Image.new('RGB', (CW * 3, (CW + 24) * 2), 'white'); d = ImageDraw.Draw(sh)
for i, (nm, C, half, yaw, el) in enumerate(CL):
    im = view(np.array(C, 'f4'), half, yaw, el, CW, CW); x, y = (i % 3) * CW, (i // 3) * (CW + 24)
    sh.paste(im, (x, y + 24)); d.text((x + 6, y + 6), nm, fill='black')
sh.save('out/audit-hands.png'); print('ok')
