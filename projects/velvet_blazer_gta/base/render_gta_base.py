"""Preview renders of out/assembled.npz (finish colours): front, 3/4, and the panel close-up."""
import numpy as np, moderngl as gl
from PIL import Image
A = np.load('out/assembled.npz'); V, F, C = A['v'].astype('f4'), A['f'], A['rgb'].astype('f4')/255
ctx = gl.create_standalone_context(backend='egl')
prog = ctx.program(vertex_shader="""#version 330
uniform mat4 M; in vec3 p; in vec3 n; in vec3 c; out vec3 col; out vec3 nn;
void main(){gl_Position=M*vec4(p,1); nn=n; col=c;}""", fragment_shader="""#version 330
uniform vec3 L; uniform mat3 R; in vec3 col; in vec3 nn; out vec4 o;
void main(){vec3 n=normalize(R*nn); float d=max(dot(n,normalize(L)),0.); o=vec4(col*(0.45+0.6*d),1);}""")
P = V[F].reshape(-1, 3); e1 = V[F[:, 1]] - V[F[:, 0]]; e2 = V[F[:, 2]] - V[F[:, 0]]
N = np.cross(e1, e2); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
vao = ctx.vertex_array(prog, [(ctx.buffer(P.tobytes()), '3f', 'p'), (ctx.buffer(np.repeat(N, 3, 0).astype('f4').tobytes()), '3f', 'n'),
                              (ctx.buffer(np.repeat(C, 3, 0).astype('f4').tobytes()), '3f', 'c')])
def rot(yaw, pitch):
    a, b = np.radians(yaw), np.radians(pitch)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    view = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])          # look along +y: screen x = x, screen y = z
    return Rx @ view @ Rz
def shot(yaw, pitch, size, box=None, ss=2):
    w, h = size; fb = ctx.simple_framebuffer((w*ss, h*ss), samples=0); fb.use(); ctx.enable(gl.DEPTH_TEST)
    Rm = rot(yaw, pitch); Q = V @ Rm.T
    if box is None:
        lo, hi = Q.min(0), Q.max(0); cx, cy = (lo[:2] + hi[:2])/2; half = max((hi[0] - lo[0])/w, (hi[1] - lo[1])/h)*0.56
    else: cx, cy, half = box
    sx, sy = 1/(half*w), 1/(half*h); zr = np.abs(Q[:, 2]).max() + 1
    M = np.eye(4); M[:3, :3] = np.diag([sx, sy, -1/zr]) @ Rm; M[0, 3], M[1, 3] = -cx*sx, -cy*sy
    prog['M'].write(M.T.astype('f4').tobytes()); prog['R'].write(Rm.T.astype('f4').tobytes()); prog['L'].value = (-0.4, 0.6, 1.0)
    fb.clear(0.96, 0.96, 0.97, 1); vao.render()
    im = Image.frombytes('RGB', (w*ss, h*ss), fb.read()).transpose(Image.FLIP_TOP_BOTTOM)
    return im.resize((w, h), Image.Resampling.LANCZOS)
a = shot(0, 0, (900, 340)); b = shot(-30, 22, (900, 520))
c = shot(0, 0, (1100, 300), box=(0, 9.0, 33.0/550))
sheet = Image.new('RGB', (1100, 340 + 520 + 300), 'white'); sheet.paste(a, (100, 0)); sheet.paste(b, (100, 340)); sheet.paste(c, (0, 860))
sheet.save('out/GTA-base-preview.png'); print('ok')
