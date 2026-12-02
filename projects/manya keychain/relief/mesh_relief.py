"""Mesh the relief height field into a watertight, flat-backed 4-colour 3MF.

Top surface, flat back at z=0, and vertical side walls, all sharing the same
node grid so the result closes exactly. Wall winding is not guessed: every wall
quad knows which way is "outward" (towards the empty neighbour that created it),
and any triangle whose normal disagrees is flipped.
"""
import numpy as np, sys
sys.path.insert(0, "scripts")
import mesh3mf

PALETTE = ["#1A1A1A", "#D42026", "#E79D6B", "#F2E7DE"]
BLACK = 0
OUT = "projects/manya keychain/models/manya_keychain_4col.3mf"

d = np.load("projects/manya keychain/relief/field.npz")
obj, z, col, mm = d["obj"], d["z"], d["col"], float(d["mm"])
H, W = obj.shape
NN = (H + 1) * (W + 1)

# ---- node heights: mean over the inside cells touching each node -----------
acc = np.zeros((H + 1, W + 1), np.float64)
cnt = np.zeros((H + 1, W + 1), np.float64)
for di in (0, 1):
    for dj in (0, 1):
        acc[di:di + H, dj:dj + W] += z * obj
        cnt[di:di + H, dj:dj + W] += obj
node_h = np.where(cnt > 0, acc / np.maximum(cnt, 1), 0.0)

gi, gj = np.mgrid[0:H + 1, 0:W + 1]
X = (gj * mm).ravel()
Y = ((H - gi) * mm).ravel()
verts = np.empty((2 * NN, 3), np.float64)
verts[:NN, 0] = X; verts[:NN, 1] = Y; verts[:NN, 2] = node_h.ravel()   # top
verts[NN:, 0] = X; verts[NN:, 1] = Y; verts[NN:, 2] = 0.0              # back

ci, cj = np.nonzero(obj)
def nid(i, j): return i * (W + 1) + j
tl, tr = nid(ci, cj), nid(ci, cj + 1)
bl, br = nid(ci + 1, cj), nid(ci + 1, cj + 1)

faces, fcol = [], []
# top (normal +z)
faces.append(np.stack([bl, br, tr], 1)); faces.append(np.stack([bl, tr, tl], 1))
cc = col[ci, cj]; fcol += [cc, cc]
# back (normal -z), reversed
faces.append(np.stack([bl + NN, tr + NN, br + NN], 1))
faces.append(np.stack([bl + NN, tl + NN, tr + NN], 1))
fcol += [np.full(len(ci), BLACK), np.full(len(ci), BLACK)]

# ---- side walls -------------------------------------------------------------
pad = np.zeros((H + 2, W + 2), bool); pad[1:-1, 1:-1] = obj
dirs = {           # (di, dj) : the two shared nodes, and the outward vector
    (0, -1): ((ci, cj),     (ci + 1, cj),     (-1.0, 0.0)),
    (0,  1): ((ci, cj + 1), (ci + 1, cj + 1), ( 1.0, 0.0)),
    (-1, 0): ((ci, cj),     (ci, cj + 1),     ( 0.0, 1.0)),
    ( 1, 0): ((ci + 1, cj), (ci + 1, cj + 1), ( 0.0,-1.0)),
}
nwall = 0
for (di, dj), (na, nb, out) in dirs.items():
    exposed = ~pad[ci + 1 + di, cj + 1 + dj]
    if not exposed.any():
        continue
    a = nid(na[0][exposed], na[1][exposed])
    b = nid(nb[0][exposed], nb[1][exposed])
    t1 = np.stack([a, b, b + NN], 1)
    t2 = np.stack([a, b + NN, a + NN], 1)
    for t in (t1, t2):
        p0, p1, p2 = verts[t[:, 0]], verts[t[:, 1]], verts[t[:, 2]]
        n = np.cross(p1 - p0, p2 - p0)
        bad = (n[:, 0] * out[0] + n[:, 1] * out[1]) < 0
        t[bad] = t[bad][:, ::-1]
        faces.append(t); fcol.append(np.full(len(t), BLACK))
    nwall += 2 * exposed.sum()

f = np.concatenate(faces).astype(np.int64)
fc = np.concatenate(fcol).astype(np.int32)
print("faces: %d top, %d back, %d wall  = %d" % (2*len(ci), 2*len(ci), nwall, len(f)))

# ---- drop unused nodes ------------------------------------------------------
used = np.zeros(len(verts), bool); used[f.ravel()] = True
remap = np.full(len(verts), -1, np.int64); remap[used] = np.arange(used.sum())
v = verts[used]; f = remap[f]
ext = v.max(0) - v.min(0)
print("verts %d, bbox %.2f x %.2f x %.2f mm" % (len(v), *ext))

mesh3mf.write_colorgroup_3mf(OUT, v, f, fc, PALETTE)
print("-> " + OUT)
