"""Textured orthographic render of a Tripo GLB (glTF Y-up, front +Z). usage: texfront.py in.glb out.png yaw_deg [cx cy half] [px]"""
import sys, numpy as np, trimesh, moderngl as gl
from PIL import Image
glb, out, yaw = sys.argv[1], sys.argv[2], float(sys.argv[3])
m = trimesh.load(glb, force='mesh', process=False); v = np.asarray(m.vertices, 'f4'); f = np.asarray(m.faces)
v = v - (v.max(0) + v.min(0)) / 2; s = 2.0 / (v[:, 1].max() - v[:, 1].min()); v = v * s     # height 2 units
a = np.deg2rad(yaw); R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]], 'f4'); v = v @ R.T
cx, cy, half = (map(float, sys.argv[4:7]) if len(sys.argv) > 6 else (0., 0., 1.05)); px = int(sys.argv[7]) if len(sys.argv) > 7 else 1600
uv = np.asarray(m.visual.uv, 'f4'); tex = m.visual.material.baseColorTexture.convert('RGB')
ctx = gl.create_standalone_context(); W = H = px; fb = ctx.simple_framebuffer((W, H)); fb.use(); ctx.enable(gl.DEPTH_TEST)
t = ctx.texture(tex.size, 3, tex.tobytes()); t.build_mipmaps(); t.use(0)
p = ctx.program(vertex_shader="""#version 330
uniform vec3 C; in vec3 pos; in vec2 uv; out vec2 tc; void main(){gl_Position=vec4((pos.x-C.x)/C.z,(pos.y-C.y)/C.z,-pos.z/3.,1); tc=uv;}""",
fragment_shader="""#version 330
uniform sampler2D tex; in vec2 tc; out vec4 o; void main(){o=vec4(texture(tex,vec2(tc.x,1.-tc.y)).rgb,1);}""")
p['C'].value = (cx, cy, half)
vao = ctx.vertex_array(p, [(ctx.buffer(v[f].reshape(-1, 3).tobytes()), '3f', 'pos'), (ctx.buffer(uv[f].reshape(-1, 2).tobytes()), '2f', 'uv')])
fb.clear(1, 1, 1, 1, depth=1); vao.render()
Image.frombytes('RGB', (W, H), fb.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(out)
