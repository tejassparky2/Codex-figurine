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


# His hair from the TEXTURE (owner 2026-11-28: reference colouring has his fade + sideburns black down to the ears).
# fixed10 -> fixed11. Dark texture (luminance < ~85) on his head = hair; smoothed on the surface (sigma 0.30 mm,
# normal-aware, area-weighted), exact corner-snapped cut. The front of his face (eyes, brows, nose, mouth) is untouched.
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
t = np.load('C:/Users/tejas/Documents/Codex-figurine/neon works/g_couples/neon_build/g_textured.npz')
Vt = t['v'].astype(float); Vt = Vt + (V.min(0) - Vt.min(0)); tree = cKDTree(Vt[t['f']].mean(1))
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; A = m.area_faces; vn = m.vertex_normals
head = (c[:, 2] > 129.0) & (c[:, 0] < 1.0) & (c[:, 0] > -19.0) & (c[:, 1] > -20)
face_front = (c[:, 0] > -13.2) & (c[:, 0] < -2.2) & (c[:, 2] < 139.3) & (c[:, 1] < -11.0)
elig = head & ~face_front & np.isin(L, [SKIN, BLACK])
_, nn = tree.query(c[elig]); lum = t['rgb'][nn].astype(float) @ [0.299, 0.587, 0.114]
ind = np.zeros(len(F)); ind[elig] = np.clip((125.0 - lum) / 30.0, 0, 1)        # fade: 0.5 at lum 110 (skin ~145) = reference: black to the ear top + sideburns
vids = np.unique(F[elig]); nV = len(V)
fa = np.zeros(nV); wa = np.zeros(nV)
for j in range(3): np.add.at(fa, F[elig, j], ind[elig] * A[elig]); np.add.at(wa, F[elig, j], A[elig])
P = V[vids]; N = vn[vids]; av = wa[vids]; f0 = fa[vids] / np.maximum(av, 1e-12); k_ = len(vids); sig = 0.30
pr = cKDTree(P).query_pairs(2.5 * sig, output_type='ndarray'); pr = pr[np.einsum('ij,ij->i', N[pr[:, 0]], N[pr[:, 1]]) > 0.4]
d = np.linalg.norm(P[pr[:, 0]] - P[pr[:, 1]], axis=1); w = np.exp(-d ** 2 / (2 * sig ** 2))
Wm = coo_matrix((np.r_[w, w, np.ones(k_)], (np.r_[pr[:, 0], pr[:, 1], np.arange(k_)], np.r_[pr[:, 1], pr[:, 0], np.arange(k_)])), shape=(k_, k_)).tocsr()
fs = (Wm @ (f0 * av)) / (Wm @ av)
s = np.ones(nV); s[vids] = 0.5 - fs
before = A[elig & (L == BLACK)].sum()
L[elig] = SKIN
print('his head: %d faces from the texture, cut through %d' % (elig.sum(), snap_cut(s, BLACK, elig)))
A2 = trimesh.Trimesh(V, F, process=False).area_faces; c2 = V[F].mean(1)
h2 = (c2[:, 2] > 129.0) & (c2[:, 0] < 1.0) & (c2[:, 0] > -19.0)
print('   hair on his head: %.1f -> %.1f mm2 (outside the face front)' % (before, A2[h2 & (L == BLACK)].sum() - 0))
# specks on his head (dark ear canals, skin dots in the hair) < 1 mm2 -> their neighbours
from scipy.sparse.csgraph import connected_components
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; cc = m.triangles_center; a_, b_ = m.face_adjacency.T; n = len(F)
for _ in range(3):
    same = L[a_] == L[b_]; nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a_[same], b_[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, A, nc); lab = np.zeros(nc, int); lab[comp] = L
    dd = ~same; vote = np.zeros((nc, 6)); np.add.at(vote, (comp[a_[dd]], L[b_[dd]]), 1); np.add.at(vote, (comp[b_[dd]], L[a_[dd]]), 1)
    cen = np.zeros((nc, 3)); np.add.at(cen, comp, cc * A[:, None]); cen /= np.maximum(ca, 1e-12)[:, None]
    hd = (cen[:, 2] > 129.0) & (cen[:, 0] < 1.0) & (cen[:, 0] > -19.0)
    ff = (cen[:, 0] > -13.2) & (cen[:, 0] < -2.2) & (cen[:, 2] < 139.3) & (cen[:, 1] < -11.0)
    merge = hd & ~ff & (ca < 1.0) & np.isin(lab, [SKIN, BLACK]) & (vote.sum(1) > 0)
    if not merge.any(): break
    fm = merge[comp]; L[fm] = vote.argmax(1)[comp][fm]; print('   head specks merged: %d patches' % merge.sum())
e_ = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e_, axis=0, return_counts=True)
nu = len(np.unique(np.round(V, 6), axis=0)); mm = trimesh.Trimesh(V, F, process=False)
print('edges not shared by 2: %d, coincident at 6 dp: %d, bodies %d, area ok %s' % ((ce != 2).sum(), len(V) - nu, mm.body_count, abs(mm.area - A0) < 1e-5 * A0))
assert (ce != 2).sum() == 0 and len(V) == nu
np.savez('fixed11.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
