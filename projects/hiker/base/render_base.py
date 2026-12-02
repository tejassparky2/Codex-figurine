"""Flat-lit previews (no AO) of the base: the cap bust (decoded from its U1 3MF) in the top pocket,
the plaque installed. Writes out/Hiker-base-front.png (hero, straight front), out/Hiker-base-4-sides.png
(Front/Right/Back/Left, one locked lens), out/Hiker-base-plaque.png (plaque close-up) and out/Hiker-base-print-layout.png."""
import re, zipfile, json, numpy as np, trimesh, moderngl as gl
from PIL import Image, ImageDraw, ImageFont
import os; OUT = os.environ.get('OUT', 'out')
A = np.load(OUT + '/assembled.npz')
with zipfile.ZipFile(r'C:/Users/tejas/Documents/Codex-figurine/claude works/hiker/out/Hiker-130mm-finish-guide.3mf') as z:   # finish colours, not start spools
    s = z.read('3D/3dmodel.model'); pal = json.loads(z.read('Metadata/project_settings.config'))['filament_colour']
fv = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s), 'f4')
ff = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', s), 'i4')
fc = re.findall(rb'paint_color="([^"]+)"', s); codes = {c: i for i, c in enumerate([b'4', b'8', b'0C', b'1C', b'2C', b'3C', b'4C', b'5C'])}
fl = np.array([codes[c] for c in fc]); fv = fv + A['fig_off'].astype('f4')
prev = list(pal); prev[0] = '#DEA485'   # Apricot prints darker than its swatch
prev[2] = '#3A5FB0'; prev[3] = '#7EC3E6'   # what prints: Royal blue jacket, Light blue straps (no navy on the shelf)
def hexs(h): return [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
fam_cols = np.array([hexs(h) for h in prev], 'f4')
BASE = np.array(hexs('#1C1C1E'), 'f4')
plq = np.array([hexs('#1C1C1E'), hexs('#F1ECE1'), hexs('#BB1E10')], 'f4')

def part(V, F, rgb, smooth=True):
    m = trimesh.Trimesh(V, F, process=False); fn = m.face_normals.astype('f4')
    cn = m.vertex_normals.astype('f4')[F] if smooth else np.repeat(fn[:, None], 3, 1)
    if smooth:
        flat = np.einsum('fkj,fj->fk', cn, fn) < np.cos(np.deg2rad(35)); cn[flat] = np.repeat(fn[:, None, :], 3, 1)[flat]
    return V[F].reshape(-1, 3).astype('f4'), cn.reshape(-1, 3), np.repeat(rgb, 3, 0).astype('f4')
parts = [part(fv, ff, fam_cols[fl]),
         part(A['bv'], A['bf'], np.tile(BASE, (len(A['bf']), 1)), smooth=False),
         part(A['pv'], A['pf'], plq[A['pl']], smooth=False)]
P = np.concatenate([p[0] for p in parts]); N = np.concatenate([p[1] for p in parts]); C = np.concatenate([p[2] for p in parts])
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
pr = ctx.program(vertex_shader="""#version 330
uniform mat2 R; uniform vec4 B; uniform float tilt; in vec3 pos; in vec3 normal; in vec3 rgb; out vec3 co; out vec3 N;
void main(){vec2 xy=R*pos.xy; float c=cos(tilt), s=sin(tilt); float y2=xy.y*c+pos.z*s; float z2=-xy.y*s+pos.z*c;
gl_Position=vec4((xy.x-B.x)/B.z,(z2-B.y)/B.w,y2/300.,1); vec2 nxy=R*normal.xy; N=vec3(nxy.x, nxy.y*c+normal.z*s, -nxy.y*s+normal.z*c); co=rgb;}""",
fragment_shader="""#version 330
in vec3 co; in vec3 N; out vec4 o; void main(){vec3 n=normalize(N); vec3 L=normalize(vec3(-.35,-.85,.45)); vec3 H=normalize(L+vec3(0,-1,0));
float d=.74+.30*max(0.,dot(n,L)); float sp=.05*pow(max(0.,dot(n,H)),30.); o=vec4(co*d+sp,1);}""")
vao = ctx.vertex_array(pr, [(ctx.buffer(P.tobytes()), '3f', 'pos'), (ctx.buffer(np.ascontiguousarray(N).tobytes()), '3f', 'normal'),
                            (ctx.buffer(C.tobytes()), '3f', 'rgb')])
try: font = ImageFont.truetype('arial.ttf', 30)
except Exception: font = None
def shot(a, B, size, tilt=0.0):
    t = np.deg2rad(a); pr['R'].value = (np.cos(t), np.sin(t), -np.sin(t), np.cos(t)); pr['B'].value = B; pr['tilt'].value = np.deg2rad(tilt)
    fb = ctx.simple_framebuffer(size); fb.use(); fb.clear(.93, .92, .90, 1, depth=1); vao.render()
    return Image.frombytes('RGB', size, fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
zt = 18 + 130
W2 = np.ptp(A['bv'][:, 0])/2 + 6; B = (0, zt/2 - 2, max(W2, (zt + 14)/2*0.75), (zt + 14)/2*1.0); asp = B[3]/B[2]
shot(0, B, (1600, int(1600*asp))).resize((800, int(800*asp)), Image.Resampling.LANCZOS).save(OUT + '/Hiker-base-front.png')
views = []
for nm, a in [('Front', 0), ('Right', 90), ('Back', 180), ('Left', 270)]:
    views.append((nm, shot(a, B, (1200, int(1200*asp))).resize((600, int(600*asp)), Image.Resampling.LANCZOS)))
sheet = Image.new('RGB', (2400, views[0][1].height + 60), (237, 235, 230)); d = ImageDraw.Draw(sheet)
for i, (nm, im) in enumerate(views): sheet.paste(im, (i*600, 60)); d.text((i*600 + 20, 15), nm, fill='black', font=font)
sheet.save(OUT + '/Hiker-base-4-sides.png')
# plaque close-up: look square-on to the slope (camera tilted down by the slope's complement)
slope = np.degrees(np.arctan2(18, 12))
tt = np.deg2rad(-(90 - slope)); yc = -A['bv'][:, 1].max()  # base is centred: front edge at -D/2
yc = -(A['bv'][:, 1].max() - A['bv'][:, 1].min())/2 + 6; zc = -yc*np.sin(tt) + 9*np.cos(tt)
shot(0, (0, zc, W2 - 4, 30*(W2 - 4)/98), (2400, 735), tilt=-(90 - slope)).save(OUT + '/Hiker-base-plaque.png')
print('ok')
