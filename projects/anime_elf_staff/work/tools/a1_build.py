"""A1 strength build (one piece): designed 4.5 mm rod fused through both fists, orb neck to the crescent/rod,
3 mm tubes on the thin crescent ends, old ribbon replaced by two short 1.5 mm strips fused to the rod, blunt tip.
raw150.npz -> strong_a1.npz (v f l rgb parent kind). kind 0 Tripo, 1 rod, 2 orb neck, 3 crescent tube, 4 ribbon, 5 tip."""
import json, time, numpy as np, manifold3d as mf
from scipy.spatial import ConvexHull
t0 = time.time()
z = np.load("raw150.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
ROD_R, NECK_R, TUBE_R, RIB_T, RIB_W = 2.25, 1.75, 1.5, 1.5, 2.4
mf.set_circular_segments(48)
def frame(dd):
    a = np.cross(dd, [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(dd, a); return a, b
def seg_cyl(p, q, r, seg=48):
    p, q = np.asarray(p, float), np.asarray(q, float); dd = q - p; h = np.linalg.norm(dd); dd /= h
    a, b = frame(dd); M = np.c_[a, b, dd, p]                      # 3x4 column transform
    return mf.Manifold.cylinder(h, r, r, seg).transform(M)
def capsule(p, q, r, seg=24):
    s1 = mf.Manifold.sphere(r, seg).translate(tuple(np.asarray(p, float))); s2 = mf.Manifold.sphere(r, seg).translate(tuple(np.asarray(q, float)))
    return mf.Manifold.batch_hull([s1, s2])
P = lambda t: m + t * d
model = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32), face_id=np.arange(len(F), dtype=np.uint32)))
print("model status", model.status(), "bodies", len(model.decompose()))
parts = {}
# 1 rod: from inside the finial top to inside the collar
parts[1] = seg_cyl(P(-47.0), P(54.0), ROD_R).refine_to_length(0.6)
# 5 blunt tip
parts[5] = mf.Manifold.sphere(1.0, 24).translate(tuple(P(G["tip_t"] + 1.0)))
# 2 orb neck: orb centre -> axis inside the collar top
parts[2] = capsule(G["orb_c"], P(58.0), NECK_R)
# 3 crescent tubes on the thin ends (medial line of the measured bins)
C = np.array(G["circ_c"]); e1, e2, nrm = map(np.array, (G["e1"], G["e2"], G["nrm"])); pc = np.array(G["pc"])
def med_pt(q):
    rm = (q["r_in"] + q["r_out"]) / 2; hm = (q["h_lo"] + q["h_hi"]) / 2
    return C + rm * (np.cos(q["a"]) * e1 + np.sin(q["a"]) * e2) + hm * nrm
tubes = []
for lo, hi in ((np.radians(27), np.radians(80)), (np.radians(150), np.radians(180))):
    pts = [med_pt(q) for q in G["med"] if lo <= q["a"] <= hi]
    for p, q in zip(pts[:-1], pts[1:]): tubes.append(capsule(p, q, TUBE_R))
    print("crescent tube", len(pts), "pts", np.round(pts[0], 1), "->", np.round(pts[-1], 1))
parts[3] = mf.Manifold.batch_boolean(tubes, mf.OpType.Add)
# 4 ribbon: two strips 1.5 x 2.4 mm against the rod on the side the Tripo ribbon hung, t 40 -> 22
rib_dir = np.array([-0.6, 0.2, 0.0]); rib_dir -= (rib_dir @ d) * d; rib_dir /= np.linalg.norm(rib_dir); side = np.cross(d, rib_dir)
strips = []
for ang, tend in ((-0.55, 22.0), (0.55, 24.5)):
    rd = np.cos(ang) * rib_dir + np.sin(ang) * side; sd = np.cross(d, rd)
    rc = ROD_R - 0.4 + RIB_T / 2                                   # mid-surface: 0.4 mm into the rod
    hw = (RIB_W - RIB_T) / 2; sp_ = []
    for t, tilt in ((40.0, 0), (tend, 0)):
        for s in (-hw, hw):
            tt = t + (0.9 * np.sign(s) * np.sign(ang) if t == tend else 0)   # slanted ribbon end
            sp_.append(mf.Manifold.sphere(RIB_T / 2, 16).translate(tuple(P(tt) + rc * rd + s * sd)))
    strips.append(mf.Manifold.batch_hull(sp_))
parts[4] = mf.Manifold.batch_boolean(strips, mf.OpType.Add).refine_to_length(0.6)
# remove the Tripo ribbon: per 3 mm slab hull of its vertices (t 17..39.5, r 2.6..13, on the ribbon side), grown 0.3 mm
fc = V; w = V - m; tv = w @ d; pv = w - np.outer(tv, d); rv = np.linalg.norm(pv, axis=1)
red_v = np.zeros(len(V), bool); red_v[F[L == 5].ravel()] = True
ribv = red_v & (rv > 2.6) & (rv < 13) & (tv > 16) & (tv < 39.5) & ((pv @ rib_dir) > 0)
cuts = []; other = ~ribv & (rv < 16) & (tv > 10) & (tv < 45)
nonrib = np.where(other & ~red_v)[0]
for ta in np.arange(16, 39.5, 2.5):
    s = ribv & (tv >= ta) & (tv < ta + 3.0)
    if s.sum() < 20: continue
    Q = V[s]; off = np.vstack([Q + o for o in 0.3 * np.r_[np.eye(3), -np.eye(3)]])
    try: hcut = mf.Manifold.hull_points(off.astype(np.float32))
    except Exception as e: print("hull fail", ta, e); continue
    # safety: does this hull swallow non-ribbon, non-red vertices (hair, ear, skin)?
    H = ConvexHull(off); eq = H.equations; cand = V[nonrib]
    inside = np.all(cand @ eq[:, :3].T + eq[:, 3] <= 0, axis=1).sum()
    print(f"  ribbon cut slab t {ta:.1f}: {s.sum()} verts, other-colour verts inside {inside}")
    if inside > 30: print("   -> skipped (would cut hair/skin)"); continue
    cuts.append(hcut)
cut = mf.Manifold.batch_boolean(cuts, mf.OpType.Add).as_original() if cuts else None
cut_id = cut.original_id() if cut is not None else -99
base = model - cut if cut is not None else model
ids = {k: p.original_id() for k, p in parts.items()}
parts = {k: p.as_original() for k, p in parts.items()}; ids = {k: p.original_id() for k, p in parts.items()}
out = mf.Manifold.batch_boolean([base] + list(parts.values()), mf.OpType.Add)
bod = out.decompose(); vols = sorted([b.volume() for b in bod], reverse=True)
print("bodies after union", len(bod), [round(x, 2) for x in vols[:6]])
for b in bod:
    if b.volume() < vols[0]: bb = b.bounding_box(); print("  dropped body", round(b.volume(), 1), "mm3 bbox", np.round(bb, 1))
if len(bod) > 1: out = max(bod, key=lambda b: b.volume())
mg = out.to_mesh(); V2 = np.asarray(mg.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(mg.tri_verts).astype(np.int64)
ri, ro, fid = np.asarray(mg.run_index), np.asarray(mg.run_original_id), np.asarray(mg.face_id)
tri_run = np.searchsorted(ri[1:], np.arange(len(F2)) * 3, side="right"); oid = ro[tri_run]
from_model = ~np.isin(oid, list(ids.values()) + [cut_id])
kind = np.zeros(len(F2), np.int8); inv = {v_: k for k, v_ in ids.items()}
for k, i in ids.items(): kind[oid == i] = k
kind[oid == cut_id] = 9          # faces from the ribbon cut walls
parent = np.full(len(F2), -1, np.int32); parent[from_model] = fid[from_model]
rgb = np.zeros((len(F2), 3), np.uint8); rgb[from_model] = z["rgb"][fid[from_model]]
l2 = np.full(len(F2), 5, np.int16); l2[from_model] = L[fid[from_model]]
COL = {1: 5, 2: 3, 3: 3, 4: 5, 5: 3, 9: 5}
for k, c in COL.items(): l2[kind == k] = c
# rod faces inside the gold finial/collar zones read gold
tf = ((V2[F2].mean(1) - m) @ d)
l2[(kind == 1) & ((tf < -44.5) | (tf > 38.5))] = 3
for k, c in {1: (187, 29, 17), 2: (230, 175, 40), 3: (230, 175, 40), 4: (187, 29, 17), 5: (230, 175, 40), 9: (187, 29, 17)}.items():
    rgb[kind == k] = c
np.savez("strong_a1.npz", v=V2.astype(np.float32), f=F2.astype(np.int32), l=l2, rgb=rgb, parent=parent, kind=kind)
print(f"faces {len(F):,} -> {len(F2):,}; designed {(kind>0).sum():,} {np.bincount(kind, minlength=10)}; volume {model.volume():.0f} -> {out.volume():.0f} mm3; status {out.status()}; genus {out.genus()}; {time.time()-t0:.0f} s")
