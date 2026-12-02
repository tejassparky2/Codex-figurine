"""(header borrowed from brows_hair.py) Brows + forehead hairlines, both faces (owner 2026-11-28: "eyebrows for both and jagged edges not smooth").
fixed8.npz -> fixed9.npz. Front camera per face (80 px/mm): the brow blobs and the hair mass are taken from the current
colours, their OUTLINES are smoothed in 2-D (brows: Gaussian 0.10 mm, hairline: 0.25 mm, then the 0.5 level), and cut back
exactly into the surface (signed distance at the vertices, corner-snapped cuts -> no micro edges). Eyes and mouth are
left alone (her eye/teeth design region, his eye box)."""
import numpy as np, trimesh, moderngl as gl, cv2, time
from scipy.ndimage import map_coordinates
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5); PPM = 80; TSNAP = 0.08
t0 = time.time()
z = np.load('fixed9.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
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


# ---------------------------------------------------------------------------------------------------------------
# Mouth + lipstick + his collar strip (owner 2026-11-28: "teeth top looks worst", "add lipstick to her", circled the
# skin strip on his collar).  fixed9.npz -> fixed10.npz.  Label 5 = LIPSTICK (prints skin T1, hand-painted).
LIP = 5
from scipy.interpolate import PchipInterpolator as PI
win = (-2.0, 14.0, 112.0, 131.0); X0, X1, Z0, Z1 = win
ids, depth = render(win); H, W = ids.shape
yy, xx = np.mgrid[0:H, 0:W]; xmm = X0 + (xx + 0.5) / PPM; zmm = Z1 - (yy + 0.5) / PPM
def band(top, bot, xa, xb):
    fu, fl = PI(*np.array(top).T), PI(*np.array(bot).T); inx = (xmm > xa) & (xmm < xb)
    return inx & (zmm < fu(np.clip(xmm, xa, xb))) & (zmm > fl(np.clip(xmm, xa, xb)))
# outer lip outline traced on the texture (her_tex.png, lips are rose there); corners at x 1.98 and 6.98
LU = [(1.98, 117.13), (2.54, 117.66), (3.48, 118.13), (4.6, 118.38), (5.48, 118.34), (6.48, 118.28), (6.98, 118.11)]
LD = [(1.98, 117.13), (2.54, 116.66), (3.48, 116.42), (4.41, 116.38), (5.35, 116.58), (6.1, 117.05), (6.98, 118.11)]   # owner reference: natural, thinner lower lip
lips = band(LU, LD, 1.98, 6.98)
# teeth: top = the texture's teeth/upper-lip line, bottom = the sculpted lower-lip crease (straight, from the sculpt)
TX = np.array([2.54, 2.8, 3.16, 3.6, 4.1, 4.6, 5.04, 5.4, 5.66, 5.86])
TT = list(zip(TX, [117.0, 117.17, 117.34, 117.5, 117.66, 117.79, 117.88, 117.95, 117.97, 117.92]))
TB = list(zip(TX, np.minimum(116.74 + 0.364 * (TX - 3.0), [117.0, 117.17, 117.34, 117.5, 117.66, 117.79, 117.88, 117.95, 117.97, 117.92])))
TB[0] = (2.54, 117.0)
teeth = band(TT, TB, 2.54, 5.86) & lips
teeth = cv2.GaussianBlur(teeth.astype(np.float32), (0, 0), 0.04 * PPM) > 0.5
lips = cv2.GaussianBlur(lips.astype(np.float32), (0, 0), 0.05 * PPM) > 0.5
region = cv2.dilate(lips.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(0.5 * PPM) | 1,) * 2)).astype(bool)
print('lips %.2f mm2 (teeth inside %.2f mm2)' % (lips.sum() / PPM ** 2, teeth.sum() / PPM ** 2))
Image_ok = True
def mouth_elig():
    c = V[F].mean(1); inwin = (c[:, 0] > 1.2) & (c[:, 0] < 7.8) & (c[:, 2] > 115.4) & (c[:, 2] < 119.2) & (c[:, 1] < -4)
    idx = np.flatnonzero(inwin & np.isin(L, [SKIN, BLACK, WHITE, LIP]))
    reg = np.zeros(len(F), bool); reg[idx] = sample(region.astype(np.float32), c[idx], win) > 0.5
    P = V[F[idx].ravel()]; dv = np.abs(P[:, 1] - sample(depth, P, win)).reshape(-1, 3).min(1)
    vis = np.zeros(len(F), bool); vis[idx] = dv < 0.6
    return reg & vis
e = mouth_elig(); L[e] = SKIN; print('mouth region reset: %d faces' % e.sum())
k1 = snap_cut(sample(sdist(lips), V, win), LIP, mouth_elig())
k2 = snap_cut(sample(sdist(teeth), V, win), WHITE, mouth_elig())
print('lips cut through %d faces, teeth through %d' % (k1, k2))

# his collar: the raised side band of the shirt collar (x -4.3 .. -3.85, z 123.3 .. 125.9 in front view) was skin -> white
def left_edge(zv): return np.interp(zv, [123.3, 124.5, 125.5, 125.9], [-4.32, -4.2, -4.05, -4.0])
s = np.maximum.reduce([left_edge(V[:, 2]) - V[:, 0], V[:, 2] - 125.9, 123.3 - V[:, 2], V[:, 0] + 3.5])
c = V[F].mean(1); ec = (L == SKIN) & (c[:, 0] > -4.6) & (c[:, 0] < -3.4) & (c[:, 2] > 123.2) & (c[:, 2] < 126.0) & (c[:, 1] < -6)
print('collar strip: %d skin faces eligible, cut through %d' % (ec.sum(), snap_cut(s, WHITE, ec)))
# any skin left between the collar band and the green lapel there -> white
c = V[F].mean(1); m_ = (L == SKIN) & (c[:, 0] > -3.95) & (c[:, 0] < -3.4) & (c[:, 2] > 123.3) & (c[:, 2] < 125.9) & (c[:, 1] < -6)
L[m_] = WHITE; print('   + %d skin faces right of the band -> white' % m_.sum())

e_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e_, axis=0, return_counts=True)
nu = len(np.unique(np.round(V, 6), axis=0)); mm = trimesh.Trimesh(V, F, process=False)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d, coincident vertices at 6 dp: %d, bodies %d' % (len(F), A0, mm.area, (ce != 2).sum(), len(V) - nu, mm.body_count))
assert (ce != 2).sum() == 0 and len(V) == nu and abs(mm.area - A0) < 1e-5 * A0
np.savez('fixed10.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
