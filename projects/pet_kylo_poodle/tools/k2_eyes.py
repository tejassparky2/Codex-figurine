"""Kylo s2 eyes on the SCULPTED eyeballs. Ball = the smooth connected patch (max dihedral < 4 deg) at each eye, holes
filled. Ball = white; round black iris (radius from the texture iris area, centre at the texture iris centroid, round
as seen along the eye axis); one white catchlight 0.30 x iris at 0.42 iris radius toward the SAME side in both eyes
(the texture's average catchlight side); black rim RIM mm wide on the lid round the opening; other non-coat paint
on the lid within 1.5 x ball radius goes back to coat.  in work/lab_s1.npy -> work/lab_s2.npy, work/eyes.json"""
import json, sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/scripts"); import meshops
RIM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
z = np.load("intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); n = len(F)
FL = np.load("work/face_lab.npy"); lab = np.load("work/lab_s1.npy").astype(np.int8); mx = np.load("work/maxang.npy")
nrm, area = meshops.face_normals_areas(V, F); C = V[F].mean(1)
a = np.load("work/adj.npz"); ei, ej = a["ei"], a["ej"]
def comps(mask):
    e = mask[ei] & mask[ej]
    return connected_components(coo_matrix((np.ones(e.sum()), (ei[e], ej[e])), shape=(n, n)), directed=False)[1]
out = {}; new = lab.copy(); balls = {}
for name, g in (("viewer_left", [15.6, -25.3, 94.3]), ("viewer_right", [-4.5, -31.2, 99.5])):
    near = np.where(np.linalg.norm(C - g, axis=1) < 7)[0]
    m = np.zeros(n, bool); m[near[mx[near] < 4]] = True
    cc = comps(m); big = np.bincount(cc[m]).argmax(); ball = np.zeros(n, bool); ball[m & (cc == big)] = True
    # fill holes: non-ball components near the eye not touching the outside of the 7 mm zone
    zone = np.zeros(n, bool); zone[np.where(np.linalg.norm(C - g, axis=1) < 6.5)[0]] = True
    rest = zone & ~ball; cc2 = comps(rest)
    edge_ids = set(cc2[ei[rest[ei] & ~zone[ej]]]) | set(cc2[ej[rest[ej] & ~zone[ei]]])
    for k in np.unique(cc2[rest]):
        if k in edge_ids: continue
        f = rest & (cc2 == k)
        if area[f].sum() < 3.0: ball[f] = True
    b = np.where(ball)[0]; balls[name] = b
    cen = (area[b, None] * C[b]).sum(0) / area[b].sum()
    nax = (area[b, None] * nrm[b]).sum(0); nax /= np.linalg.norm(nax)       # eye axis = mean normal
    irisf = b[FL[b, 0] < 50]
    ic = (area[irisf, None] * C[irisf]).sum(0) / area[irisf].sum()
    ir = np.sqrt(area[irisf].sum() / np.pi)
    hi = irisf[:0]
    hi = b[(FL[b, 0] > 72) & (np.linalg.norm(C[b] - ic, axis=1) < ir)]
    hc = (area[hi, None] * C[hi]).sum(0) / max(area[hi].sum(), 1e-9) if len(hi) else ic
    out[name] = dict(ball_mm2=float(area[b].sum()), axis=nax.tolist(), iris_c=ic.tolist(), iris_r=float(ir),
                     hi_c=hc.tolist(), hi_faces=int(len(hi)))
# same catchlight side: average texture offset in the front view (x, z)
offs = np.array([np.array(e["hi_c"])[[0, 2]] - np.array(e["iris_c"])[[0, 2]] for e in out.values()])
off = offs.mean(0); off /= np.linalg.norm(off) + 1e-9
print("catchlight offsets x,z per eye", offs.round(2).tolist(), "-> side", off.round(2))
for name, e in out.items():
    b = balls[name]; nax = np.array(e["axis"]); ic = np.array(e["iris_c"]); ir = e["iris_r"]
    t = np.array([off[0], 0.0, off[1]]); t -= nax * (t @ nax); t /= np.linalg.norm(t)
    hcen = ic + 0.42 * ir * t
    def planar(p, q): d = p - q; return np.linalg.norm(d - np.outer(d @ nax, nax), axis=1)
    L = np.full(len(b), 2, np.int8)
    L[planar(C[b], ic) < ir] = 1
    L[planar(C[b], hcen) < 0.30 * ir] = 2
    new[b] = L
    inball = np.zeros(n, bool); inball[b] = True
    x = inball[ei] != inball[ej]; bnd = np.unique(np.r_[ei[x], ej[x]]); bnd = bnd[~inball[bnd]]
    cen = C[b].mean(0); R = np.sqrt(e["ball_mm2"] / np.pi)
    near = np.where(np.linalg.norm(C - cen, axis=1) < R * 1.8)[0]; near = near[~inball[near]]
    dd, _ = cKDTree(C[bnd]).query(C[near])
    new[near[dd < RIM]] = 1
    stray = near[(dd >= RIM) & (new[near] != 0)]; new[stray] = 0
    print(name, "ball %.1f mm2, iris r %.2f mm, catchlight r %.2f mm (%d bright faces), rim %.2f mm, strays->coat %d"
          % (e["ball_mm2"], ir, 0.3 * ir, e["hi_faces"], RIM, len(stray)))
bm = np.zeros(n, bool)
for b in balls.values(): bm[b] = True
np.save("work/ball.npy", bm)
np.save("work/lab_s2.npy", new); json.dump(out, open("work/eyes.json", "w"), indent=1)
