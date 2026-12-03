"""Renders decoded from the exported U1 3MF (flat-lit, no AO): 4-side turnaround with one locked lens
(Front / Right / Back / Left), straight-front hero, and a straight-front face close-up. Apricot shown #DEA485."""
import re, zipfile, json, numpy as np, trimesh, moderngl as gl
from PIL import Image, ImageDraw, ImageFont
with zipfile.ZipFile('out/Cap-bust-U1-120mm.3mf') as z:
    s = z.read('3D/3dmodel.model'); pal = json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
v = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), 'f4')
f = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), 'i4')
codes = {c: i for i, c in enumerate([b'4', b'8', b'0C', b'1C'])}
l = np.array([codes[c] for c in re.findall(rb'paint_color="([^"]+)"', s)])
prev = list(pal); prev[0] = '#DEA485'
cols = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in prev], 'f4')/255
m = trimesh.Trimesh(v, f, process=False); fn = m.face_normals.astype('f4'); cn = m.vertex_normals.astype('f4')[f]
flat = np.einsum('fkj,fj->fk', cn, fn) < np.cos(np.deg2rad(35)); cn[flat] = np.repeat(fn[:, None, :], 3, 1)[flat]
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
pr = ctx.program(vertex_shader="""#version 330
uniform mat2 R; uniform vec4 B; in vec3 pos; in vec3 normal; in vec3 rgb; out vec3 co; out vec3 N;
void main(){vec2 xy=R*pos.xy; gl_Position=vec4((xy.x-B.x)/B.z,(pos.z-B.y)/B.w,xy.y/120.,1); N=vec3(R*normal.xy,normal.z); co=rgb;}""",
fragment_shader="""#version 330
in vec3 co; in vec3 N; out vec4 o; void main(){vec3 n=normalize(N); vec3 L=normalize(vec3(-.35,-.85,.45)); vec3 H=normalize(L+vec3(0,-1,0));
float d=.74+.30*max(0.,dot(n,L)); float sp=.05*pow(max(0.,dot(n,H)),30.); o=vec4(co*d+sp,1);}""")
vao = ctx.vertex_array(pr, [(ctx.buffer(v[f].tobytes()), '3f', 'pos'), (ctx.buffer(np.ascontiguousarray(cn).tobytes()), '3f', 'normal'),
                            (ctx.buffer(np.repeat(cols[l], 3, 0).tobytes()), '3f', 'rgb')])
try: font = ImageFont.truetype('arial.ttf', 30)
except Exception: font = None
def shot(a, B, size):
    t = np.deg2rad(a); pr['R'].value = (np.cos(t), np.sin(t), -np.sin(t), np.cos(t)); pr['B'].value = B
    fb = ctx.simple_framebuffer(size); fb.use(); fb.clear(.93, .92, .90, 1, depth=1); vao.render()
    return Image.frombytes('RGB', size, fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
B = (0, 61, 60, 63); size = (1200, int(1200*63/60))
views = [(nm, shot(a, B, size).resize((600, size[1]//2), Image.Resampling.LANCZOS)) for nm, a in [('Front', 0), ('Right', 90), ('Back', 180), ('Left', 270)]]
sheet = Image.new('RGB', (2400, views[0][1].height + 60), (237, 235, 230)); d = ImageDraw.Draw(sheet)
for i, (nm, im) in enumerate(views): sheet.paste(im, (i*600, 60)); d.text((i*600 + 20, 15), nm, fill='black', font=font)
sheet.save('out/Cap-bust-4-sides.png')
shot(0, B, (1600, 1680)).resize((800, 840), Image.Resampling.LANCZOS).save('out/Cap-bust-front.png')
shot(0, (-1, 86, 21, 21), (2000, 2000)).resize((1000, 1000), Image.Resampling.LANCZOS).save('out/Cap-bust-front-face.png')
print('ok', len(f), 'faces decoded')
