"""Couple round 4: a head-frame front camera (the family-70th / jeans method on turned heads).
usage: headcam.py NAME  ->  r4/NAME/{frame.json, ids.npy, tex.png, lab.png, tex_grid.png}
Frame: x' = (p-o).right, y' = -(p-o).normal (face looks to -y'), z' = (p-o).up + 100.  Camera window WIN at PPM.
Renders printable.npz faces (ids = printable face index; final_r2v 'parent' maps to them)."""
import sys, json, os, numpy as np, moderngl as gl
from PIL import Image, ImageDraw
NAME = sys.argv[1]
FR = json.load(open('r4/frames.json'))[NAME]
o, r, u, n = (np.array(FR[k], float) for k in ('origin', 'right', 'up', 'normal'))
r /= np.linalg.norm(r); n = n - r*(n @ r); n /= np.linalg.norm(n); u = np.cross(n, r) if FR.get('derive_up') else u - r*(u @ r) - n*(u @ n); u /= np.linalg.norm(u)
M = np.stack([r, -n, u])                     # rows: new axes
def to_head(P): return (P - o) @ M.T + np.array([0, 0, 100.])
X0, X1, Z0, Z1 = FR['win']; PPM = FR.get('ppm', 80)
z = np.load('printable.npz'); V = to_head(z['v']); F = z['f']; rgb = z['rgb']
lab_src = np.load('whole/final_r2v.npz'); par = lab_src['parent']; L = lab_src['l']
# label of each printable face = majority of its children's labels
cnt = np.zeros((len(F), 5), np.int32); np.add.at(cnt, (par, L.astype(int)), 1); labp = cnt.argmax(1)
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+100.)/200.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
vao = ctx.vertex_array(p, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')])
W, H = int((X1-X0)*PPM), int((Z1-Z0)*PPM); fb = ctx.simple_framebuffer((W, H)); fb.use(); fb.clear(); p['B'].value = (X0, X1, Z0, Z1); vao.render()
ids = (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i4') @ np.array([1, 256, 65536])) - 1
d = 'r4/' + NAME; os.makedirs(d, exist_ok=True)
np.save(d + '/ids.npy', ids.astype('i4')); np.save(d + '/labp.npy', labp.astype('u1'))
json.dump(dict(origin=o.tolist(), M=M.tolist(), win=[X0, X1, Z0, Z1], ppm=PPM), open(d + '/frame.json', 'w'))
tex = np.where(ids[..., None] >= 0, rgb[np.clip(ids, 0, None)], 255).astype('u1'); Image.fromarray(tex).save(d + '/tex.png')
PAL = np.array([[230, 186, 168], [14, 14, 16], [250, 250, 250], [255, 204, 51], [133, 76, 131]], 'u1')
lab = np.where(ids[..., None] >= 0, PAL[labp[np.clip(ids, 0, None)]], 255).astype('u1'); Image.fromarray(lab).save(d + '/lab.png')
s = 20/PPM
for img, nm in ((tex, 'tex_grid'), (lab, 'lab_grid')):
    im = Image.fromarray(img).resize((int(W*s), int(H*s))); dr = ImageDraw.Draw(im)
    for x in range(int(np.ceil(X0)), int(X1)+1):
        px = (x-X0)*20; dr.line([(px, 0), (px, im.height)], fill=(0, 170, 255) if x % 5 else (255, 0, 0), width=1)
        if x % 5 == 0: dr.text((px+2, 2), str(x), fill='blue')
    for zz in range(int(np.ceil(Z0)), int(Z1)+1):
        py = (Z1-zz)*20; dr.line([(0, py), (im.width, py)], fill=(0, 170, 255) if zz % 5 else (255, 0, 0), width=1)
        if zz % 5 == 0: dr.text((2, py+2), str(zz), fill='blue')
    im.save(d + '/%s.png' % nm)
print(NAME, 'ids', ids.shape, 'seen faces', len(np.unique(ids[ids >= 0])))
