"""Unlit label views (front, right, back, left) + face crop at 40 px/mm. usage: labview.py labels.npy|mesh.npz out.png"""
import sys, numpy as np, moderngl as gl
from PIL import Image, ImageDraw
src = sys.argv[1]
if src.endswith('.npz'): z = np.load(src); v, f, l = z['v'].astype('f4'), z['f'].astype('i4'), z['l'].astype(int)
else: z = np.load('printable.npz'); v, f = z['v'].astype('f4'), z['f'].astype('i4'); l = np.load(src).astype(int)
PAL = ['#DEA485', '#0E0E10', '#F1ECE1', '#01387B']
cols = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in PAL], 'f4')/255
ctx = gl.create_standalone_context(backend='egl'); ctx.enable(gl.DEPTH_TEST)
pr = ctx.program(vertex_shader="""#version 330
uniform mat2 R; uniform vec4 B; in vec3 pos; in vec3 rgb; out vec3 co;
void main(){vec2 xy=R*pos.xy; gl_Position=vec4((xy.x-B.x)/B.z,(pos.z-B.y)/B.w,xy.y/120.,1); co=rgb;}""",
fragment_shader="""#version 330
in vec3 co; out vec4 o; void main(){o=vec4(co,1);}""")
vao = ctx.vertex_array(pr, [(ctx.buffer(v[f].tobytes()), '3f', 'pos'), (ctx.buffer(np.repeat(cols[l], 3, 0).tobytes()), '3f', 'rgb')])
ims = []
fb = ctx.simple_framebuffer((600, 640)); fb.use()
for a in (0, 90, 180, 270):
    t = np.deg2rad(a); pr['R'].value = (np.cos(t), np.sin(t), -np.sin(t), np.cos(t)); pr['B'].value = (0, 60.5, 58, 62)
    fb.clear(1, 1, 1, 1, depth=1); vao.render(); ims.append(Image.frombytes('RGB', (600, 640), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM))
fb2 = ctx.simple_framebuffer((1600, 1600)); fb2.use(); pr['R'].value = (1, 0, 0, 1); pr['B'].value = (-1, 86, 20, 20)
fb2.clear(1, 1, 1, 1, depth=1); vao.render(); face = Image.frombytes('RGB', (1600, 1600), fb2.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((800, 800), Image.Resampling.LANCZOS)
s = Image.new('RGB', (2400 + 800, 800), 'white')
for i, im in enumerate(ims): s.paste(im, (i*600, 80))
s.paste(face, (2400, 0)); s.save(sys.argv[2]); print('saved', sys.argv[2])
