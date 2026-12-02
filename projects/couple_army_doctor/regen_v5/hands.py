"""Army/doctor couple (Tripo H3.5 9760d61b, back_v5): mesh check + labelled 4-side Tripo-texture strip + flat-grey face close-up.
Placed like make_printable: glTF Y-up -> Z-up (front -Y), centred X/Y, base at 0, height 150 mm."""
import numpy as np, trimesh, moderngl as gl
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
m = trimesh.load('regen_v5/couple_9760d61b_textured.glb', force='mesh', process=False)
v = np.asarray(m.vertices, float); f = np.asarray(m.faces)
key = np.round(v*1e5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
F = inv[f]; F = F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
e = np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); n = inv.max()+1; _, cnt = np.unique(e[:,0]*n+e[:,1], return_counts=True)
nc, lab = connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)), directed=False)
print('faces', len(f), 'verts', len(v), '| welded: open edges', int((cnt==1).sum()), 'non-manifold', int((cnt>2).sum()), 'bodies', len(np.unique(lab[np.unique(F)])))
v = np.c_[v[:,0], -v[:,2], v[:,1]]; v -= [(v[:,0].max()+v[:,0].min())/2, (v[:,1].max()+v[:,1].min())/2, v[:,2].min()]; v *= 150/v[:,2].max()
print('size at 150 mm tall: W x D x H =', np.round(v.max(0)-v.min(0), 1))
uv = np.asarray(m.visual.uv, 'f4'); fn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); fn /= np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
vn = np.zeros_like(v); np.add.at(vn, f.ravel(), np.repeat(fn,3,0)); vn /= np.linalg.norm(vn,axis=1,keepdims=True)+1e-12
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
img = m.visual.material.baseColorTexture.convert('RGB'); t = ctx.texture(img.size, 3, img.tobytes()); t.build_mipmaps(); t.use(0)
VS = """#version 330
uniform mat2 R; uniform vec4 B; in vec3 pos; in vec3 nrm; in vec2 uv; out vec2 tc; out vec3 N;
void main(){vec2 xy=R*pos.xy; gl_Position=vec4((xy.x-B.x)/B.z,(pos.z-B.y)/B.w,xy.y/120.,1); tc=uv; N=vec3(R*nrm.xy,nrm.z);}"""
ptex = ctx.program(vertex_shader=VS, fragment_shader="""#version 330
uniform sampler2D tex; in vec2 tc; in vec3 N; out vec4 o; void main(){vec3 n=normalize(N); float d=.80+.25*max(0.,dot(n,normalize(vec3(-.3,-.8,.5))));
o=vec4(min(texture(tex,vec2(tc.x,1.-tc.y)).rgb*d,1.),1);}""")
pgry = ctx.program(vertex_shader=VS, fragment_shader="""#version 330
in vec2 tc; in vec3 N; out vec4 o; void main(){vec3 n=normalize(N); float d=.25+.75*max(0.,dot(n,normalize(vec3(-.4,-.8,.45)))); o=vec4(vec3(.82)*d,1);}""")
P = v[f].astype('f4')
def vao(pr, smooth):
    nn = (vn[f] if smooth else np.repeat(fn[:,None,:],3,1)).astype('f4')
    return ctx.vertex_array(pr, [(ctx.buffer(P.tobytes()),'3f','pos'),(ctx.buffer(nn.tobytes()),'3f','nrm'),(ctx.buffer(uv[f].tobytes()),'2f','uv')], skip_errors=True)
vt, vg = vao(ptex, True), vao(pgry, False)
try: font = ImageFont.truetype('arial.ttf', 30)
except Exception: font = None
W, H = 700, 900; fb = ctx.simple_framebuffer((W, H)); fb.use(); tiles = []
for name, a in [('Front', 0), ('Her front 3/4', 315), ('Her side', 270), ('Her back 3/4', 225), ('Back', 180), ('His side', 90)]:
    r = np.deg2rad(a); ptex['R'].value = (np.cos(r), np.sin(r), -np.sin(r), np.cos(r)); ptex['B'].value = (0, 88, 28, 36)
    fb.clear(.93,.92,.90,1,depth=1); vt.render(); tiles.append((name, Image.frombytes('RGB',(W,H),fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)))
sheet = Image.new('RGB', (3*W, 2*(H+50)), (237,235,230)); d = ImageDraw.Draw(sheet)
for i,(nm,im) in enumerate(tiles): x, y = (i%3)*W, (i//3)*(H+50); sheet.paste(im,(x,y+50)); d.text((x+20,y+10),nm,fill='black',font=font)
sheet.save('regen_v5/hands_check.png'); print('saved')
