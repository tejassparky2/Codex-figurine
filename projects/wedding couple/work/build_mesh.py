"""Weld the supplied couple GLB into printable geometry and close its holes.

Per EXP-070 the textured GLB is taken as the geometry source rather than buying
convert_model. This one welds to 10 open edges and 7 non-manifold out of
1,161,231 -- a handful of pinholes, not a broken mesh. The holes are closed by
fanning each boundary loop from its own centroid, which needs no library and
cannot move any existing vertex.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf
from glbread import load_colored

GLB    = "projects/wedding couple/models/wedding_couple_textured.glb"
HEIGHT = 140.0

v, f, col = load_colored(GLB)[:3]
v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
if col.max() <= 1.001:
    col = col * 255.0

# ---- weld, averaging colour over merged positions --------------------------
key = np.round(v, 6)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
nv = len(uniq)
acc = np.zeros((nv,3)); cnt = np.zeros(nv)
np.add.at(acc, inv, col); np.add.at(cnt, inv, 1.0)
vcol = acc / cnt[:,None]
v = uniq; f = inv[f]
f = f[(f[:,0]!=f[:,1]) & (f[:,1]!=f[:,2]) & (f[:,0]!=f[:,2])]
print("welded: %d verts, %d faces" % (len(v), len(f)))

# ---- close boundary loops ---------------------------------------------------
def boundary_edges(f):
    E = np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), axis=1)
    u, c = np.unique(E, axis=0, return_counts=True)
    return u[c == 1]

be = boundary_edges(f)
print("open edges: %d" % len(be))
if len(be):
    # walk the boundary edges into loops
    adj = {}
    for a, b in be:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    seen = set(); loops = []
    for start in adj:
        if start in seen: continue
        loop = [start]; seen.add(start); cur = start; prev = None
        while True:
            nxt = [x for x in adj[cur] if x != prev and x not in seen]
            if not nxt: break
            prev, cur = cur, nxt[0]
            loop.append(cur); seen.add(cur)
        if len(loop) >= 3: loops.append(loop)
    print("  -> %d loop(s): %s" % (len(loops), [len(l) for l in loops]))
    newv, newf, newc = [], [], []
    for loop in loops:
        c0 = v[loop].mean(0)
        ci_ = len(v) + len(newv)
        newv.append(c0); newc.append(vcol[loop].mean(0))
        for k in range(len(loop)):
            newf.append([loop[k], loop[(k+1) % len(loop)], ci_])
    if newv:
        v = np.vstack([v, np.array(newv)])
        vcol = np.vstack([vcol, np.array(newc)])
        f = np.vstack([f, np.array(newf, int)])
    print("  capped with %d fan triangle(s); open edges now %d"
          % (len(newf), len(boundary_edges(f))))

# ---- orient upright (proper rotation) and scale -----------------------------
e = v.max(0) - v.min(0); up = int(np.argmax(e))
if up != 2:
    order = [i for i in range(3) if i != up] + [up]
    M = np.zeros((3,3))
    for i, j in enumerate(order): M[i, j] = 1.0
    if np.linalg.det(M) < 0: M[0] *= -1.0      # never mirror the couple
    v = v @ M.T
v -= v.min(0); v *= HEIGHT / v[:,2].max()
print("oriented+scaled: %.2f x %.2f x %.2f mm" % tuple(v.max(0)))

np.savez_compressed("projects/wedding couple/work/mesh.npz", v=v, f=f, vcol=vcol)
mesh3mf.write_colorgroup_3mf("projects/wedding couple/work/geom.3mf",
                             v, f, np.zeros(len(f), np.int32), ["#999999"])
print("-> work/geom.3mf")
