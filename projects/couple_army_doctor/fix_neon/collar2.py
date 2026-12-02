"""Brows + forehead hairlines, both faces (owner 2026-11-28: "eyebrows for both and jagged edges not smooth").
fixed8.npz -> fixed9.npz. Front camera per face (80 px/mm): the brow blobs and the hair mass are taken from the current
colours, their OUTLINES are smoothed in 2-D (brows: Gaussian 0.10 mm, hairline: 0.25 mm, then the 0.5 level), and cut back
exactly into the surface (signed distance at the vertices, corner-snapped cuts -> no micro edges). Eyes and mouth are
left alone (her eye/teeth design region, his eye box)."""
import numpy as np, trimesh, moderngl as gl, cv2, time
from scipy.ndimage import map_coordinates
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5); PPM = 80; TSNAP = 0.08
t0 = time.time()
z = np.load('fixed10.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area
ctx = gl.create_standalone_context(backend='egl')
prog_id = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; flat out int id;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+60.)/120.,1); id=gl_VertexID/3+1;}""",
fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float(id>>16),255)/255.;}""")
prog_d = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; out float yy;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+60.)/120.,1); yy=pos.y;}""",
fragment_shader="""#version 330
in float yy; out float o; void main(){o=yy;}""")

def render(win):
    X0, X1, Z0, Z1 = win; W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
    buf = ctx.buffer(V[F].astype('f4').tobytes())
    fb = ctx.simple_framebuffer((W, H)); fb.use(); ctx.enable(gl.DEPTH_TEST); prog_id['B'].value = win
    fb.clear(); ctx.vertex_array(prog_id, [(buf, '3f', 'pos')]).render()
    ids = (np.frombuffer(fb.read(), dtype='u1').reshape(H, W, 3)[::-1].astype('i8') @ np.array([1, 256, 65536])) - 1
    fd = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 1, dtype='f4')], depth_attachment=ctx.depth_renderbuffer((W, H)))
    fd.use(); prog_d['B'].value = win; fd.clear(1e9); ctx.vertex_array(prog_d, [(buf, '3f', 'pos')]).render()
    depth = np.frombuffer(fd.color_attachments[0].read(), dtype='f4').reshape(H, W)[::-1]
    return ids, depth

def sample(img, P, win):
    X0, X1, Z0, Z1 = win
    return map_coordinates(img, [(Z1 - P[:, 2]) * PPM - 0.5, (P[:, 0] - X0) * PPM - 0.5], order=1, mode='nearest')

def sdist(mask):
    m8 = mask.astype(np.uint8)
    return (cv2.distanceTransform(1 - m8, cv2.DIST_L2, 5) - cv2.distanceTransform(m8, cv2.DIST_L2, 5)) / PPM

def snap_cut(s, newlab, elig):
    global V, F, L
    s = np.where(s == 0, 1e-9, s); ins = s < 0; inF = ins[F]
    cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1) & elig)
    L[full] = newlab; newV, key = [], {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = s[i] / (s[i] - s[j])
            if t < TSNAP: key[k] = i
            elif t > 1 - TSNAP: key[k] = j
            else: key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL = [], []; nV = len(V)
    for fi in cand:
        tri = F[fi]; iv = ins[tri]; keep[fi] = False
        lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
        for poly, inside in [([v0, p01, p02], lone_in), ([p01, v1, v2, p02], not lone_in)]:
            q = []
            for x in poly:
                x = int(x)
                if not q or q[-1] != x: q.append(x)
            if len(q) > 1 and q[0] == q[-1]: q.pop()
            if len(q) < 3: continue
            ap = next((i for i, x in enumerate(q) if x >= nV), 0); q = q[ap:] + q[:ap]
            for i in range(1, len(q) - 1):
                addF.append((q[0], q[i], q[i + 1])); addL.append(newlab if (inside and elig[fi]) else L[fi])
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]
    return len(cand)


# his collar side band (owner circled it): front-visible skin between x = left(z) and the green lapel -> white
win = (-8.0, 0.0, 120.0, 128.0); ids, depth = render(win)
def left(zv): return np.interp(zv, [121.6, 123.35, 123.5, 124.5, 125.5, 125.95], [-3.85, -3.85, -4.2, -4.1, -3.97, -3.92])   # sculpt crease
c = V[F].mean(1); box = (L == SKIN) & (c[:, 0] > -4.3) & (c[:, 0] < -3.3) & (c[:, 2] > 121.6) & (c[:, 2] < 125.95)
idx = np.flatnonzero(box); P = V[F[idx].ravel()]; dv = np.abs(P[:, 1] - sample(depth, P, win)).reshape(-1, 3).min(1)
el = np.zeros(len(F), bool); el[idx] = dv < 0.25
s = np.maximum.reduce([left(V[:, 2]) - V[:, 0], V[:, 2] - 125.95, 121.6 - V[:, 2]])
print('collar band: %d visible skin faces, cut through %d' % (el.sum(), snap_cut(s, WHITE, el)))
e_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e_, axis=0, return_counts=True)
nu = len(np.unique(np.round(V, 6), axis=0)); mm = trimesh.Trimesh(V, F, process=False)
print('edges not shared by 2: %d, coincident at 6 dp: %d, bodies %d, area ok %s' % ((ce != 2).sum(), len(V) - nu, mm.body_count, abs(mm.area - A0) < 1e-5 * A0))
assert (ce != 2).sum() == 0 and len(V) == nu
np.savez('fixed10.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
