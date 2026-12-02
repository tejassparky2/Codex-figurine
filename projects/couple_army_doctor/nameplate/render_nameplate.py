"""Flat-lit, anti-aliased previews of the name plate (assembled: plaque glued in the pocket).
out/Nameplate-front.png (straight front, desk eye level ~20 deg above), out/Nameplate-3q.png, out/Nameplate-4-sides.png."""
import numpy as np, trimesh, moderngl as gl
from PIL import Image, ImageDraw
A = np.load('out/assembled.npz')
COLS = {'body': '#1E4FA8', 'plq': ['#1E4FA8', '#F1ECE1', '#BB1E10']}
hx = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def part(V, F, rgb):
    m = trimesh.Trimesh(V, F, process=False)
    fn = m.face_normals.astype('f4')
    return V[F].reshape(-1, 3).astype('f4'), np.repeat(fn, 3, 0), np.repeat(rgb, 3, 0).astype('f4')


plc = np.array([hx(h) for h in COLS['plq']], 'f4')
parts = [part(A['bv'], A['bf'], np.tile(hx(COLS['body']), (len(A['bf']), 1))), part(A['pv'], A['pf'], plc[A['pl']])]
P = np.concatenate([p[0] for p in parts]); N = np.concatenate([p[1] for p in parts]); C = np.concatenate([p[2] for p in parts])
ctx = gl.create_standalone_context(backend='egl')
pr = ctx.program(vertex_shader="""#version 330
uniform vec3 r; uniform vec3 u; uniform vec3 d; uniform vec3 Cn; uniform float h; uniform float asp;
in vec3 pos; in vec3 nrm; in vec3 col; out vec3 c;
void main(){vec3 q=pos-Cn; gl_Position=vec4(dot(q,r)/(h*asp),dot(q,u)/h,dot(q,d)/400.,1);
 vec3 L=normalize(-d*0.9+u*0.45+r*0.25); float k=0.62+0.40*max(dot(nrm,L),0.); c=col*min(k,1.08);}""",
                 fragment_shader="""#version 330
in vec3 c; out vec4 o; void main(){o=vec4(c,1);}""")
vao = ctx.vertex_array(pr, [(ctx.buffer(P.tobytes()), '3f', 'pos'), (ctx.buffer(N.tobytes()), '3f', 'nrm'), (ctx.buffer(C.tobytes()), '3f', 'col')])


def view(yaw, elev, half, W=1400, H=700, ss=3, cen=(0, 0, 22)):
    a, e = np.radians(yaw), np.radians(elev)
    right = np.array([np.cos(a), -np.sin(a), 0]); fwd = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]); up = np.cross(right, fwd)
    fb = ctx.simple_framebuffer((W * ss, H * ss)); fb.use(); ctx.enable(gl.DEPTH_TEST); fb.clear(0.95, 0.95, 0.95, 1, depth=1)
    pr['r'].value = tuple(right); pr['u'].value = tuple(up); pr['d'].value = tuple(fwd); pr['Cn'].value = tuple(cen); pr['h'].value = half; pr['asp'].value = W / H
    vao.render(); im = Image.frombytes('RGB', (W * ss, H * ss), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM); fb.release()
    return im.resize((W, H), Image.Resampling.LANCZOS)


view(0, 22, 52).save('out/Nameplate-front.png')
view(-30, 25, 58).save('out/Nameplate-3q.png')
sh = Image.new('RGB', (1400, 1400), 'white'); d = ImageDraw.Draw(sh)
for i, (nm, yaw) in enumerate([('Front', 0), ('Right', -90), ('Back', 180), ('Left', 90)]):
    sh.paste(view(yaw, 15, 100, 700, 700), ((i % 2) * 700, (i // 2) * 700)); d.text(((i % 2) * 700 + 10, (i // 2) * 700 + 10), nm, fill='black')
sh.save('out/Nameplate-4-sides.png'); print('ok')
