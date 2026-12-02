"""Her eyes drawn in HER FACE FRAME (faceframe.py) as an identical mirrored pair (owner 2026-11-28: "why her eye and pupil
sizes are still different" - front-view design + her 34 deg head turn made them differ on the real face).
Sockets traced on the sculpt in the face frame (ffg_R.png / ffg_L.png): both ~2.7 mm wide.
Semi-realistic rule: white opening, ONE round black iris size for both, centred (looking straight ahead), clipped by the
lids, thin tapered upper lash line, no catchlight. Exact corner-snapped cuts. fixed12.npz -> fixed13.npz"""
import numpy as np, trimesh, moderngl as gl, cv2
from scipy.ndimage import map_coordinates
from scipy.interpolate import PchipInterpolator as PI
from faceframe import to_ff, from_ff
SKIN, BLACK, WHITE = 0, 1, 2; PPM = 100; TSNAP = 0.08
z = np.load('fixed12.npz'); Vw, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(Vw, F, process=False).area
Q = to_ff(Vw); V = np.c_[Q[:, 0], Q[:, 2], Q[:, 1]]        # x = u (screen right), y = depth (into the face), z = w (up)

# ---- design (face frame, 100 px/mm)
X0, X1, Z0, Z1 = -5.0, 5.0, -1.2, 1.2
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
yy, xx = np.mgrid[0:H, 0:W]; xm = X0 + (xx + 0.5) / PPM; zm = Z1 - (yy + 0.5) / PPM
HALF, UP, DOWN, CZ = 1.36, 0.31, 0.30, -0.06       # almond half-width, upper apex, lower depth, corner height
R_IRIS, LASH = 0.50, 0.12
# t = -1 inner corner (toward the nose) .. +1 outer corner; same profile for both eyes
tp = np.linspace(-1, 1, 9)
up_p = CZ + UP * (1 - tp ** 2) ** 0.75 + 0.03 * tp          # slight lift toward the outer corner
lo_p = CZ - DOWN * (1 - tp ** 2) ** 0.9 + 0.03 * tp
fu, fl = PI(tp, up_p), PI(tp, lo_p)
cls = np.full((H, W), -1, np.int8)
for cx, inner_sign in [(-2.88, +1), (2.78, -1)]:            # her RIGHT eye (inner corner toward +u), her LEFT eye (toward -u)
    t = (xm - cx) / HALF * (-inner_sign)                     # t = -1 at the inner corner
    inx = np.abs(t) < 1
    zt = np.where(inx, fu(np.clip(t, -1, 1)), -9); zb = np.where(inx, fl(np.clip(t, -1, 1)), 9)
    op = inx & (zm < zt) & (zm > zb)
    iz = (float(fu(0)) + float(fl(0))) / 2
    iris = op & ((xm - cx) ** 2 + (zm - iz) ** 2 < R_IRIS ** 2)
    th = 0.03 + LASH * np.clip(1 - t ** 2, 0, 1) ** 0.6
    lash = inx & (zm >= zt - 0.02) & (zm < zt + th)
    region = cv2.dilate((op | lash).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(bool)
    cls[region] = 0; cls[op] = 2; cls[iris | lash] = 1
    print('eye at u %+.2f: %.2f x %.2f mm opening, iris r %.2f (visible height %.2f)' % (cx, 2 * HALF, UP + DOWN, R_IRIS, float(fu(0) - fl(0))))

# ---- front camera in the face frame: depth for visibility
ctx = gl.create_standalone_context(backend='egl')
prog = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; out float yy;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+60.)/120.,1); yy=pos.y;}""",
fragment_shader="""#version 330
in float yy; out float o; void main(){o=yy;}""")
fd = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 1, dtype='f4')], depth_attachment=ctx.depth_renderbuffer((W, H)))
fd.use(); ctx.enable(gl.DEPTH_TEST); prog['B'].value = (X0, X1, Z0, Z1); fd.clear(1e9)
ctx.vertex_array(prog, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')]).render()
depth = np.frombuffer(fd.color_attachments[0].read(), dtype='f4').reshape(H, W)[::-1]
def sample(img, P): return map_coordinates(img, [(Z1 - P[:, 2]) * PPM - 0.5, (P[:, 0] - X0) * PPM - 0.5], order=1, mode='nearest')
def sdist(mask):
    m8 = mask.astype(np.uint8); return (cv2.distanceTransform(1 - m8, cv2.DIST_L2, 5) - cv2.distanceTransform(m8, cv2.DIST_L2, 5)) / PPM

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

def elig():
    c = V[F].mean(1); inwin = (c[:, 0] > X0 + 0.05) & (c[:, 0] < X1 - 0.05) & (c[:, 2] > Z0 + 0.05) & (c[:, 2] < Z1 - 0.05)
    idx = np.flatnonzero(inwin & np.isin(L, [SKIN, BLACK, WHITE]))
    reg = np.zeros(len(F), bool); reg[idx] = sample((cls >= 0).astype(np.float32), c[idx]) > 0.5
    P = V[F[idx].ravel()]; dv = np.abs(P[:, 1] - sample(depth, P)).reshape(-1, 3).min(1)
    vis = np.zeros(len(F), bool); vis[idx] = dv < 0.45
    return reg & vis
e = elig(); L[e] = SKIN; print('eye regions reset: %d faces' % e.sum())
print('white cut through %d' % snap_cut(sample(sdist((cls == WHITE) | (cls == BLACK)), V), WHITE, elig()))
print('black cut through %d' % snap_cut(sample(sdist(cls == BLACK), V), BLACK, elig()))
Vw = from_ff(np.c_[V[:, 0], V[:, 2], V[:, 1]])
e_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e_, axis=0, return_counts=True)
nu = len(np.unique(np.round(Vw, 6), axis=0)); mm = trimesh.Trimesh(Vw, F, process=False)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d, coincident at 6 dp: %d, bodies %d' % (len(F), A0, mm.area, (ce != 2).sum(), len(Vw) - nu, mm.body_count))
assert (ce != 2).sum() == 0 and len(Vw) == nu and abs(mm.area - A0) < 1e-5 * A0
np.savez('fixed13.npz', v=Vw, f=F.astype(np.int32), l=L.astype('u1'))
