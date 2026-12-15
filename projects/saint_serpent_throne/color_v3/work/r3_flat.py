"""r3 step 1 (owner rule flat-soles-for-gluing): flat plinth bottom, then the WHOLE assembly scaled back to 150.0 mm.
Cut height = the lowest z whose saint cross-section is >= 95 % of the plinth footprint (reference: the largest
cross-section between z 1.5 and 3.0), so >= 95 % of the footprint touches the plate flat. Exact manifold3d plane cut,
labels carried by face_id (cut face = brown), then saint + serpent + pot get ONE transform: z -> z - zc, then a
uniform scale about (0, 0, 0) to 150.0 mm total height. Runs BEFORE any pins (hole sizes stay exact).
usage: r3_flat.py SAINT SERPENT POT OUTPREFIX     (in: v f l cap; out: OUTPREFIX_{saint,serpent,pot}.npz + .json)
v3: r3_flat.py BASE SAINT SERPENT POT OUTPREFIX --names base,saint,serpent,pot  (the FIRST part is the one flattened:
in v3 the seat-base slab is its own part on the A1; the others get the same shift + scale)"""
import sys, json
import numpy as np, manifold3d as m3
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
if "--names" in sys.argv:
    NM = sys.argv[sys.argv.index("--names") + 1].split(","); args = [a for i, a in enumerate(sys.argv[1:], 1) if a != "--names" and sys.argv[i - 1] != "--names"]
    pre = args[-1]; P = {n: np.load(p) for n, p in zip(NM, args[:-1])}
else:
    NM = ["saint", "serpent", "pot"]; fs, fp, fpot, pre = sys.argv[1:5]
    P = {"saint": np.load(fs), "serpent": np.load(fp), "pot": np.load(fpot)}
FL = NM[0]
def mk(z, fid):
    return m3.Manifold(m3.Mesh(vert_properties=np.array(z["v"], np.float32, order="C", copy=True), tri_verts=np.array(z["f"], np.uint32, order="C", copy=True),
                               face_id=np.ascontiguousarray(fid, np.uint32)))
S = P[FL]; M = mk(S, np.arange(len(S["f"])))
zs = np.round(np.arange(0.0, 3.0001, 0.05), 3); area = np.array([M.slice(float(z)).area() for z in zs])
ref = float(area[(zs >= 1.5) & (zs <= 3.0)].max())
ok = np.flatnonzero((area >= 0.95 * ref) & (zs > 0))
zc = float(zs[ok[0]])
rep = {"footprint_ref_mm2": round(ref, 1), "cut_z_mm": zc, "contact_pct_at_cut": round(100 * float(area[ok[0]]) / ref, 2),
       "area_profile": {f"{z:.2f}": round(float(a), 1) for z, a in zip(zs[::2], area[::2])}}
Mc = M.trim_by_plane([0.0, 0.0, 1.0], zc)
o = Mc.to_mesh(); V = np.asarray(o.vert_properties)[:, :3].astype(float); F = np.asarray(o.tri_verts).astype(np.int64)
fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
orig = np.repeat(ro, np.diff(ri) // 3); mid = int(np.asarray(M.to_mesh().run_original_id)[0]); isorig = orig == mid
L = np.where(isorig, S["l"][np.clip(fid, 0, len(S["l"]) - 1)], pal.BROWN).astype(np.int8)
cap = np.where(isorig, S["cap"][np.clip(fid, 0, len(S["cap"]) - 1)], False)
rep[f"{FL}_volume_removed_mm3"] = round(M.volume() - Mc.volume(), 1)
rep["cut_face_mm2"] = round(float(meshops.face_areas(V, F)[~isorig].sum()), 1)
out = {FL: (V, F, L, cap)}
for k in NM[1:]:
    out[k] = (P[k]["v"].astype(float), P[k]["f"].astype(np.int64), P[k]["l"], P[k]["cap"].astype(bool))
zmax = max(float(v[:, 2].max()) for v, _, _, _ in out.values())
s = 150.0 / (zmax - zc); rep["scale"] = round(s, 6); rep["height_before_cut_mm"] = round(zmax, 3)
for k, (v, f, l, c) in out.items():
    v2 = (v - np.array([0, 0, zc])) * s
    np.savez(f"{pre}_{k}.npz", v=v2, f=f.astype(np.int32), l=l.astype(np.int8), cap=c)
    E = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1); _, cnt = np.unique(E, axis=0, return_counts=True)
    rep[k] = {"faces": int(len(f)), "open_edges": int((cnt == 1).sum()), "z": [round(float(v2[:, 2].min()), 3), round(float(v2[:, 2].max()), 3)],
              "bbox_mm": np.ptp(v2, 0).round(2).tolist()}
vs = out[FL][0]; c = (vs[F].mean(1) - [0, 0, zc]) * s
rep["flat_bottom_mm2"] = round(float(meshops.face_areas((vs - [0, 0, zc]) * s, F)[np.abs(c[:, 2]) < 0.05].sum()), 1)
print(json.dumps(rep, indent=1)); json.dump(rep, open(f"{pre}_flat.json", "w"), indent=1)
