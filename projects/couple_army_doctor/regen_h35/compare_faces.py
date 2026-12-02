"""H3.1 vs H3.5 heads: Tripo texture and plain grey sculpt, same orthographic front camera and scale, beside the art.
Each GLB is placed like make_printable: glTF Y-up -> Z-up (front -Y), centred in X/Y, feet at 0, height 150 mm."""
import numpy as np, trimesh, moderngl as gl
from PIL import Image, ImageDraw, ImageFont
GLBS = [('H3.1 (Nov 20)', 'tripo/couple_3d964c6f_textured.glb'), ('H3.5 Preview (today)', 'regen_h35/couple_71d140fb_textured.glb')]
X0, X1, Z0, Z1 = -15.5, 15.5, 104, 148          # both heads
S = 40                                          # px per mm
W, H = int((X1 - X0)*S), int((Z1 - Z0)*S)
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
VS = """#version 330
uniform vec4 B; in vec3 pos; in vec3 nrm; in vec2 uv; out vec2 tc; out vec3 N;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+80.)/160.,1); tc=uv; N=nrm;}"""
ptex = ctx.program(vertex_shader=VS, fragment_shader="""#version 330
uniform sampler2D tex; in vec2 tc; in vec3 N; out vec4 o; void main(){o=vec4(texture(tex,vec2(tc.x,1.-tc.y)).rgb,1);}""")
pgry = ctx.program(vertex_shader=VS, fragment_shader="""#version 330
in vec2 tc; in vec3 N; out vec4 o; void main(){vec3 n=normalize(N); vec3 L=normalize(vec3(-.4,-.8,.45));
float d=.25+.75*max(0.,dot(n,L)); o=vec4(vec3(.82)*d,1);}""")
tiles = []
for name, path in GLBS:
    m = trimesh.load(path, force='mesh', process=False)
    v = np.asarray(m.vertices, float); v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
    v -= [(v[:, 0].max() + v[:, 0].min())/2, (v[:, 1].max() + v[:, 1].min())/2, v[:, 2].min()]; v *= 150/v[:, 2].max()
    f = np.asarray(m.faces); uv = np.asarray(m.visual.uv, 'f4')
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    nrm = np.repeat(fn[:, None, :], 3, 1).astype('f4')            # flat shading: shows the real sculpt, no smoothing
    img = m.visual.material.baseColorTexture.convert('RGB'); t = ctx.texture(img.size, 3, img.tobytes()); t.build_mipmaps(); t.use(0)
    bufs = [(ctx.buffer(v[f].astype('f4').tobytes()), '3f', 'pos'), (ctx.buffer(nrm.tobytes()), '3f', 'nrm'), (ctx.buffer(uv[f].tobytes()), '2f', 'uv')]
    row = []
    for pr in (ptex, pgry):
        pr['B'].value = (X0, X1, Z0, Z1)
        vao = ctx.vertex_array(pr, [b for b in bufs if b[2] in pr]) if False else ctx.vertex_array(pr, bufs, skip_errors=True)
        fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(1, 1, 1, 1, depth=1); vao.render()
        row.append(Image.frombytes('RGB', (W, H), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM))
    tiles.append((name, row)); print(name, len(f), 'faces rendered')
art = Image.open('approved/front_approved.jpg').convert('RGB').crop((300, 30, 720, 450)).resize((H, H), Image.Resampling.LANCZOS)
try: font = ImageFont.truetype('arial.ttf', 34)
except Exception: font = None
sheet = Image.new('RGB', (H + 2*W + 40, 2*H + 120), 'white'); d = ImageDraw.Draw(sheet)
sheet.paste(art, (0, 60)); d.text((10, 10), 'Approved art', fill='black', font=font)
for i, (name, (tx, gy)) in enumerate(tiles):
    x = H + 20 + i*(W + 20); sheet.paste(tx, (x, 60)); sheet.paste(gy, (x, H + 100))
    d.text((x + 10, 10), name + ' - texture', fill='black', font=font); d.text((x + 10, H + 65), name + ' - sculpt (plain grey)', fill='black', font=font)
sheet.save('regen_h35/h31_vs_h35_faces.png'); print('saved', sheet.size)
