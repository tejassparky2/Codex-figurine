"""Brows + forehead hairlines, both faces (owner 2026-11-28: "eyebrows for both and jagged edges not smooth").
fixed8.npz -> fixed9.npz. Front camera per face (80 px/mm): the brow blobs and the hair mass are taken from the current
colours, their OUTLINES are smoothed in 2-D (brows: Gaussian 0.10 mm, hairline: 0.25 mm, then the 0.5 level), and cut back
exactly into the surface (signed distance at the vertices, corner-snapped cuts -> no micro edges). Eyes and mouth are
left alone (her eye/teeth design region, his eye box)."""
import numpy as np, trimesh, moderngl as gl, cv2, time
from scipy.ndimage import map_coordinates
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5); PPM = 80; TSNAP = 0.08
t0 = time.time()
z = np.load('fixed8.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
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

her_cls = np.load('her_cls2.npy')   # her eye + teeth design region (window -2..12 x 112..128)
FACES = [('her', (-2.0, 14.0, 112.0, 131.0)), ('his', (-16.0, 1.0, 128.0, 142.5))]
for nm, win in FACES:
    X0, X1, Z0, Z1 = win
    ids, depth = render(win); H, W = ids.shape
    lab = np.where(ids >= 0, L[np.clip(ids, 0, None)], -1)
    # protected pixels: eyes / mouth
    prot = np.zeros((H, W), bool)
    if nm == 'her':   # her_cls lives in the window -2..12 x 112..128: place it
        pc = cv2.dilate((her_cls >= 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool); r0 = int(round((Z1 - 128.0) * PPM))
        prot[r0:r0 + pc.shape[0], :pc.shape[1]] |= pc
    else:
        r0, r1 = int((Z1 - 136.8) * PPM), int((Z1 - 134.6) * PPM); c0, c1 = int((-13.6 - X0) * PPM), int((-1.4 - X0) * PPM)
        prot[r0:r1, c0:c1] = True
    black = (lab == BLACK) & ~prot; region = np.isin(lab, [SKIN, BLACK]) & ~prot
    n_, cc, st, _ = cv2.connectedComponentsWithStats(black.astype(np.uint8), connectivity=8)
    area = st[:, cv2.CC_STAT_AREA] / PPM ** 2
    hair = np.isin(cc, np.flatnonzero(area > 12.0)) & (cc > 0)
    brows = np.isin(cc, np.flatnonzero((area > 0.4) & (area <= 12.0))) & (cc > 0)
    print('%s: hair %.0f mm2, brows %s mm2' % (nm, hair.sum() / PPM ** 2, [round(a, 2) for a in area[(area > 0.4) & (area <= 12.0)]]))
    def smooth(m, sig): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), sig * PPM) > 0.5
    new_black = smooth(brows, 0.10) | smooth(hair, 0.25)
    # keep the smoothed hair only where it was hair or forehead skin (never paint into the eyes or past the window edge)
    new_black &= region
    s_img = sdist(new_black)
    # eligible faces: projected into the region, visible from the front (vertex within 0.30 mm of the front depth)
    c = V[F].mean(1); inwin = (c[:, 0] > X0 + 0.05) & (c[:, 0] < X1 - 0.05) & (c[:, 2] > Z0 + 0.05) & (c[:, 2] < Z1 - 0.05)
    idx = np.flatnonzero(inwin & np.isin(L, [SKIN, BLACK]))
    reg = np.zeros(len(F), bool); reg[idx] = sample(region.astype(np.float32), c[idx], win) > 0.99
    P = V[F[idx].ravel()]; dv = np.abs(P[:, 1] - sample(depth, P, win)).reshape(-1, 3).max(1)
    vis = np.zeros(len(F), bool); vis[idx] = dv < 0.30
    elig = reg & vis
    before = L[elig].copy(); L[elig] = SKIN
    s = np.ones(len(V)); s[:] = sample(s_img, V, win)
    k = snap_cut(s, BLACK, np.r_[elig, np.zeros(len(F) - len(elig), bool)])
    print('   %d faces redrawn, exact cut through %d faces (%.0f s)' % (elig.sum(), k, time.time() - t0))
    if nm == 'his':
        # his eyes: smooth the white / black / skin edges inside the eye box (multi-label blur 0.06 mm, argmax), exact cuts
        ids, depth = render(win); lab = np.where(ids >= 0, L[np.clip(ids, 0, None)], -1)
        box = prot & np.isin(lab, [SKIN, BLACK, WHITE])
        oh = np.stack([cv2.GaussianBlur(((lab == k_) & box).astype(np.float32), (0, 0), 0.06 * PPM) for k_ in (SKIN, BLACK, WHITE)], -1)
        newl = np.array([SKIN, BLACK, WHITE])[oh.argmax(-1)]
        def eye_elig():
            c = V[F].mean(1); inwin = (c[:, 0] > -13.6) & (c[:, 0] < -1.4) & (c[:, 2] > 134.6) & (c[:, 2] < 136.8)
            idx = np.flatnonzero(inwin & np.isin(L, [SKIN, BLACK, WHITE]))
            P = V[F[idx].ravel()]; dv = np.abs(P[:, 1] - sample(depth, P, win)).reshape(-1, 3).max(1)
            e = np.zeros(len(F), bool); e[idx] = dv < 0.30; return e
        e2 = eye_elig(); L[e2] = SKIN
        for k_ in (WHITE, BLACK):
            s = sample(sdist((newl == k_) & box), V, win)
            kk = snap_cut(s, k_, eye_elig())
            print('   his eyes: %s edge cut through %d faces' % (['skin', 'black', 'white'][k_], kk))

# no new islands of skin inside the hair / brow specks
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; cc3 = m.triangles_center; a, b = m.face_adjacency.T; n = len(F)
for _ in range(3):
    same = L[a] == L[b]; nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, A, nc); lab_ = np.zeros(nc, int); lab_[comp] = L
    d = ~same; vote = np.zeros((nc, 5)); np.add.at(vote, (comp[a[d]], L[b[d]]), 1); np.add.at(vote, (comp[b[d]], L[a[d]]), 1)
    cen = np.zeros((nc, 3)); np.add.at(cen, comp, cc3 * A[:, None]); cen /= np.maximum(ca, 1e-12)[:, None]
    face = ((cen[:, 0] > -16) & (cen[:, 0] < 12) & (cen[:, 2] > 120) & (cen[:, 2] < 142.5))
    eyes = ((cen[:, 0] > -0.8) & (cen[:, 0] < 7.6) & (cen[:, 2] > 120.6) & (cen[:, 2] < 123.2)) | ((cen[:, 0] > -13.6) & (cen[:, 0] < -1.4) & (cen[:, 2] > 134.6) & (cen[:, 2] < 136.8))
    merge = face & ~eyes & (ca < 0.6) & np.isin(lab_, [SKIN, BLACK]) & (vote.sum(1) > 0)
    if not merge.any(): break
    fm = merge[comp]; L[fm] = vote.argmax(1)[comp][fm]
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e, axis=0, return_counts=True)
nu = len(np.unique(np.round(V, 6), axis=0)); mm = trimesh.Trimesh(V, F, process=False)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d, coincident vertices at 6 dp: %d, bodies %d' % (len(F), A0, mm.area, (ce != 2).sum(), len(V) - nu, mm.body_count))
assert (ce != 2).sum() == 0 and len(V) == nu and abs(mm.area - A0) < 1e-5 * A0
np.savez('fixed9.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
