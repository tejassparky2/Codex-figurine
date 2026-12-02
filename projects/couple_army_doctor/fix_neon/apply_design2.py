"""Apply her_cls.npy (2-D eye + teeth design on the front camera) to fixed.npz with EXACT level-set cuts.
For each class the design mask's signed distance (mm, from distance transforms) is sampled bilinearly at every vertex;
only faces on the visible front surface (|y - front depth| < 0.35 mm) inside the design windows are eligible.
Order: region -> skin, then white (eye openings + teeth), then black (irises + lash lines). -> fixed2.npz"""
import numpy as np, trimesh, moderngl as gl, cv2
from scipy.ndimage import map_coordinates
SKIN, BLACK, WHITE = 0, 1, 2
X0, Z1, PPM = -2.0, 128.0, 80
cls = np.load('her_cls2.npy'); H, W = cls.shape
z = np.load('fixed.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area
# front depth map (smallest y seen per pixel)
ctx = gl.create_standalone_context(backend='egl'); fb = ctx.framebuffer(color_attachments=[ctx.texture((W, H), 1, dtype='f4')], depth_attachment=ctx.depth_renderbuffer((W, H)))
fb.use(); ctx.enable(gl.DEPTH_TEST)
p = ctx.program(vertex_shader="""#version 330
uniform vec4 B; in vec3 pos; out float yy;
void main(){gl_Position=vec4((pos.x-B.x)/(B.y-B.x)*2.-1.,(pos.z-B.z)/(B.w-B.z)*2.-1.,(pos.y+60.)/120.,1); yy=pos.y;}""",
fragment_shader="""#version 330
in float yy; out float o; void main(){o=yy;}""")
Z0 = Z1 - H / PPM; X1 = X0 + W / PPM; p['B'].value = (X0, X1, Z0, Z1)
fb.clear(1e9); ctx.vertex_array(p, [(ctx.buffer(V[F].astype('f4').tobytes()), '3f', 'pos')]).render()
depth = np.frombuffer(fb.color_attachments[0].read(), dtype='f4').reshape(H, W)[::-1]
def sample(img, P):
    col = (P[:, 0] - X0) * PPM - 0.5; row = (Z1 - P[:, 2]) * PPM - 0.5
    return map_coordinates(img, [row, col], order=1, mode='nearest')
def sdist(mask):
    m8 = mask.astype(np.uint8)
    return (cv2.distanceTransform(1 - m8, cv2.DIST_L2, 5) - cv2.distanceTransform(m8, cv2.DIST_L2, 5)) / PPM

def sdf_cut(s, label, elig):
    global V, F, L
    EPS = 0.002; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
    ins = s < 0; inF = ins[F]; cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1))
    L[full[elig[full]]] = label; newV, key = [], {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key: t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL = [], []
    for fi in cand:
        tri = F[fi]; iv = ins[tri]; lab_in = label if elig[fi] else L[fi]; keep[fi] = False
        lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
        for t3, inside in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
            addF.append(t3); addL.append(lab_in if inside else L[fi])
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]
    return len(cand)

VIS_TOL = 0.45   # deep eye corners (steep socket walls) are visible but their vertices sit off the front depth: 0.12 skipped them
def eligible(region_img):
    c = V[F].mean(1); inwin = (c[:, 0] > X0) & (c[:, 0] < X1) & (c[:, 2] > Z0) & (c[:, 2] < Z1)
    reg = np.zeros(len(F), bool); idx = np.flatnonzero(inwin)
    reg[idx] = sample(region_img.astype(np.float32), c[idx]) > 0.5
    # visible if ANY corner lies on the front surface (steep lid-edge faces have deep centroids)
    vis = np.zeros(len(F), bool); fi = F[idx]; P = V[fi.ravel()]
    dv = np.abs(P[:, 1] - sample(depth, P)).reshape(-1, 3).min(1); vis[idx] = dv < VIS_TOL
    return reg & vis & np.isin(L, [SKIN, BLACK, WHITE])
region = cls >= 0
# reset 0.6 mm round each EYE too (Gemini's old lash line sat ~0.3 mm above the lid); brows are >= 0.9 mm away
eyes_win = np.zeros_like(region); eyes_win[:int((Z1 - 120.4) * PPM), :] = True      # rows above z 120.4 = eye band
k6 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(0.6 * PPM) * 2 + 1,) * 2)
region = region | (cv2.dilate((region & eyes_win).astype(np.uint8), k6).astype(bool) & eyes_win)
el = eligible(region); L[el] = SKIN; print('design region: %d faces reset to skin' % el.sum())
s = np.ones(len(V)); s[:] = sample(sdist(cls == WHITE) if False else sdist((cls == WHITE) | (cls == BLACK)), V)   # white = opening + iris + lash area
el_w = eligible(region); VIS_TOL = 0.6; mw_ = np.zeros_like(region); mw_[int((Z1 - 118.8) * PPM):int((Z1 - 116.2) * PPM), :] = True
el_w |= eligible(region & mw_); VIS_TOL = 0.45
k1 = sdf_cut(s, WHITE, el_w); print('white (eye openings, teeth): exact cut through %d faces' % k1)
s = sample(sdist(cls == BLACK), V)
k2 = sdf_cut(s, BLACK, eligible(region)); print('black (irises, lash lines): exact cut through %d faces' % k2)
mm = trimesh.Trimesh(V, F, process=False); _, cnt = np.unique(np.sort(mm.edges, 1), axis=0, return_counts=True)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d' % (len(F), A0, mm.area, (cnt != 2).sum()))
assert abs(mm.area - A0) < 1e-6 * A0
np.savez('fixed2b.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
