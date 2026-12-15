"""s2: split the one Tripo piece into the 4 owner-approved parts (owner 2026-12-14): serpent fan | pot | saint | seat-base.
Serpent and pot: Voronoi partition of space by the nearest labelled surface (phi = d_other - d_part, 0.4 mm grid,
marching cubes, padded closed) = region R; part = M n R, rest = M - R with manifold3d (exact, the two parts share the
same cut surface -> 0 overlap). The seam on the outer surface lands on the colour/shape boundary (black|saint colours
at the back; pot|cushion at the pot foot). Seat-base: horizontal plane cut at ZC just under the lowest robe hem.
Seeds: serpent = black components >= 20 mm2 + orange/white components whose border is >= 70 % black;
pot = faces within 9.0 mm of the pot axis (x -37.5, y 11.5), z 35.3..61, normal pointing away from the axis (or up/down
at the top/bottom); the rest of the surface farther than 1 mm from the pot seeds = other.
out: work/part_{serpent,pot,saint,base}.npz (v, f, fid = raw face id or -1 for cut faces, cap bool), work/s2.json"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
t0 = time.time(); rep = {}
z = np.load("raw.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64); L = np.load("lab_seed.npy")
n = len(F); c = V[F].mean(1); nrm, A = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V)); EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
ZC = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0

def comps(mask):
    s = mask[fa] & mask[fb]
    nc, cp = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(n, n)), directed=False)
    cp = np.where(mask, cp, -1); return nc, cp
# serpent seeds
nc, cp = comps(L == pal.BLACK)
ca = np.bincount(cp[cp >= 0], weights=A[cp >= 0], minlength=nc)
serp = (cp >= 0) & (ca[np.maximum(cp, 0)] >= 20.0)
nc2, cp2 = comps((L == pal.ORANGE) | (L == pal.WHITE))
d = cp2[fa] != cp2[fb]
bl = np.zeros(nc2); bt = np.zeros(nc2)
for a_, b_ in ((fa, fb), (fb, fa)):
    k = d & (cp2[a_] >= 0)
    np.add.at(bt, cp2[a_][k], EL[k]); np.add.at(bl, cp2[a_][k], EL[k] * serp[b_][k])
stripe_c = (bt > 0) & (bl / np.maximum(bt, 1e-9) >= 0.7)
serp |= (cp2 >= 0) & stripe_c[np.maximum(cp2, 0)]
import os
if os.path.exists("serp_seed.npy"):   # v3: surface min-cut seeds (s2a_serp.py) replace the colour-component rule
    serp = np.load("serp_seed.npy")
rep["serpent_seed_mm2"] = round(float(A[serp].sum()), 1)
# pot seeds
ax = np.array([-35.6, -8.0]); r = c[:, :2] - ax; rr = np.linalg.norm(r, axis=1); rad = r / np.maximum(rr, 1e-9)[:, None]
outward = np.einsum("ij,ij->i", nrm[:, :2], rad)
pot = (rr < 8.0) & (c[:, 2] > 49.0) & (c[:, 2] < 64.5) & ((outward > 0.15) | ((c[:, 2] > 61) & (nrm[:, 2] > 0.5)))
rep["pot_seed_mm2"] = round(float(A[pot].sum()), 1)
print(rep, f"{time.time()-t0:.0f}s", flush=True)

def region(seed, other, lo, hi, h=0.4):
    xs = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]
    G = np.stack(np.meshgrid(*xs, indexing="ij"), -1).reshape(-1, 3)
    ds = cKDTree(c[seed]).query(G, workers=-1)[0]; do = cKDTree(c[other]).query(G, workers=-1)[0]
    phi = (do - ds).reshape(len(xs[0]), len(xs[1]), len(xs[2]))
    phi = np.pad(phi, 1, constant_values=-1.0)
    vv, ff, _, _ = marching_cubes(phi.astype(np.float32), 0.0, spacing=(h, h, h))
    vv = vv + np.array(lo) - h
    return mk(vv, ff[:, ::-1])

def mk(vv, ff, fid=None):
    vv = np.array(np.asarray(vv)[:, :3], np.float32, order="C", copy=True); ff = np.array(ff, np.uint32, order="C", copy=True)
    fid = np.full(len(ff), 2**31, np.uint32) if fid is None else np.ascontiguousarray(fid, np.uint32)
    return m3.Manifold(m3.Mesh(vert_properties=vv, tri_verts=ff, face_id=fid))

def to_np(Mf):
    o = Mf.to_mesh(); vv = np.asarray(o.vert_properties)[:, :3].astype(float); ff = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64)
    ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3) if ri[-1] == 3 * len(ff) else np.repeat(ro, np.diff(ri))
    fid[orig != MID] = -1
    return vv, ff, fid

Mm = mk(V, F, np.arange(n)); MID = int(np.asarray(Mm.to_mesh().run_original_id)[0])   # face_id kept (as_original() would reset it)
print("M status", Mm.status(), "vol", round(Mm.volume(), 1), flush=True)
Rs = region(serp, ~serp, (-54, -10, 9.0), (54, 34, 151.5), h=0.5)   # v3: coils wrap the sides down to the slab (z 9.15)
print("R serpent", Rs.status(), Rs.num_tri(), round(Rs.volume(), 1), f"{time.time()-t0:.0f}s", flush=True)
Serp = Mm ^ Rs; Rest = Mm - Rs
near_pot = cKDTree(c[pot]).query(c, distance_upper_bound=1.0, workers=-1)[0] < 1.0
Rp = region(pot, ~pot & ~near_pot & ~serp, (-47, -20, 46), (-24, 4, 66))
Pot = Rest ^ Rp; Rest = Rest - Rp
pb = sorted(Pot.decompose(), key=lambda p: -p.volume())   # v3: the pot region also caught a 26 mm3 robe piece -> back to the rest
rep["pot_extra_bodies_back"] = {"n": len(pb) - 1, "mm3": round(sum(p.volume() for p in pb[1:]), 2)}
if len(pb) > 1: Rest = m3.Manifold.batch_boolean([Rest] + pb[1:], m3.OpType.Add); Pot = pb[0]
box = m3.Manifold.cube([200, 200, ZC + 10], False).translate([-100, -100, -10])
bm = box.to_mesh(); box = mk(np.asarray(bm.vert_properties), np.asarray(bm.tri_verts))
Base = Rest ^ box; Saint = Rest - box
# the hood stripes / strand sides that the colour seeds missed end up as small free bodies of the saint (all at y > 17,
# behind him, inside the fan): they belong to the serpent -> union them back into it (they share the cut faces exactly)
bs = sorted(Saint.decompose(), key=lambda p: -p.volume())
rep["saint_bodies_moved_to_serpent"] = {"n": len(bs) - 1, "mm3": round(sum(p.volume() for p in bs[1:]), 1)}
Saint = bs[0]
Serp = m3.Manifold.batch_boolean([Serp] + bs[1:], m3.OpType.Add)
bs = sorted(Serp.decompose(), key=lambda p: -p.volume())
rep["serpent_slivers_dropped"] = {"n": len(bs) - 1, "mm3": round(sum(p.volume() for p in bs[1:]), 3)}
Serp = bs[0]
for name, P in (("serpent", Serp), ("pot", Pot), ("saint", Saint), ("base", Base)):
    parts = P.decompose(); vols = sorted([round(p.volume(), 2) for p in parts], reverse=True)
    vv, ff, fid = to_np(P); cap = fid < 0
    topo = meshops.topology(ff, len(vv))
    rep[name] = {"faces": len(ff), "volume_mm3": round(P.volume(), 1), "bodies_volumes": vols[:8], "n_bodies": len(vols),
                 "cap_faces": int(cap.sum()), "cap_mm2": round(float(meshops.face_areas(vv, ff[cap]).sum()), 1), "topology": topo,
                 "bbox": [[round(float(x), 2) for x in vv.min(0)], [round(float(x), 2) for x in vv.max(0)]]}
    np.savez(f"part_{name}.npz", v=vv, f=ff.astype(np.int32), fid=fid, cap=cap)
    print(name, json.dumps(rep[name]), flush=True)
rep["ZC"] = ZC; rep["sec"] = round(time.time() - t0, 1)
json.dump(rep, open("s2.json", "w"), indent=1)
