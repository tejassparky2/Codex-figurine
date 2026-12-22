"""color_r1 stage 0: the nath (Maharashtrian beaded nose ring) as DESIGNED geometry fused to her LEFT nostril wing
(viewer's right), README "nath plan" + owner 2026-12-07 ("stronger and deeper so it won't break while removing supports").

Path: an elliptic arc in her head frame (u right, v up, mm from the frame origin), opening toward the nose like the
customer photo's crescent, from the side of the nose above the wing, round the alar crease, to just below the wing.
Each path point is projected onto the sculpt (ray along -normal of the head frame).  Solid = union of
  - BEADS: NB spheres r RB, centres RB*OFF_B above the surface along the local normal (sunk 40 % of the diameter),
    overlapping their neighbours, and
  - a CORE tube r RT along the dense path, centre on the surface (fills the necks between beads, half sunk),
then the union with the body (manifold3d), so the mesh stays one watertight body.
Output npz: v, f, src (base face index per output face, -1 = nath face), nath (bool) + json with the bead centres.
usage: s0_nath.py out.npz [out.json]"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, job
import manifold3d as mf
import trimesh

CU, CV, RU, RV = 1.8, -3.55, 0.62, 0.95       # arc centre + radii (mm, head frame)
A0, A1 = 110.0, -100.0                          # arc angles (deg, 0 = outward / viewer's right)
NB, RB, OFF_B = 7, 0.5, 0.2                    # beads; centre height above surface = OFF_B * RB (0.2 r = 0.1 d)
RT, OFF_T = 0.38, 0.0                           # core tube

V, F, _ = job.base()
B = job.heads()["bride"]
o, R, U, N = (np.asarray(B[k], float) for k in ("origin", "right", "up", "normal"))

# local submesh round the nose for ray casting
c = V[F].mean(1)
rel = c - o
near = (np.abs(rel @ R - CU) < 4) & (np.abs(rel @ U - CV) < 4) & (rel @ N > -6)
sub = trimesh.Trimesh(V, F[near], process=False)
fn_sub = sub.face_normals


def project(uv):
    org = o + np.outer(uv[:, 0], R) + np.outer(uv[:, 1], U) + N * 10
    loc, ri, ti = sub.ray.intersects_location(org, np.tile(-N, (len(uv), 1)), multiple_hits=False)
    P = np.full((len(uv), 3), np.nan); Nn = np.full((len(uv), 3), np.nan)
    P[ri] = loc
    # smoothed normal: area-weighted mean of the submesh face normals within 0.5 mm
    cs = sub.triangles_center
    for k, i in enumerate(ri):
        m = np.linalg.norm(cs - loc[k], axis=1) < 0.5
        n = (fn_sub[m] * sub.area_faces[m, None]).sum(0)
        Nn[i] = n / np.linalg.norm(n)
    return P, Nn


t = np.radians(np.linspace(A0, A1, 200))
uv = np.stack([CU + RU * np.cos(t), CV + RV * np.sin(t)], 1)
P, Nn = project(uv)
assert np.isfinite(P).all(), "path point missed the sculpt"
seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
L = s[-1]
sb = np.linspace(RB * 0.3, L - RB * 0.3, NB)
ib = np.searchsorted(s, sb).clip(0, len(P) - 1)
beads = P[ib] + Nn[ib] * (OFF_B * RB)
mf.set_circular_segments(28)
solids = [mf.Manifold.sphere(RB, 28).translate(tuple(b)) for b in beads]
st = np.linspace(0, L, max(12, int(L / 0.25)))
it = np.searchsorted(s, st).clip(0, len(P) - 1)
tc = P[it] + Nn[it] * OFF_T
balls = [mf.Manifold.sphere(RT, 20).translate(tuple(q)) for q in tc]
for a, b in zip(balls[:-1], balls[1:]):
    solids.append(mf.Manifold.batch_hull([a, b]))
nath = mf.Manifold.batch_boolean(solids, mf.OpType.Add)
print(f"path {L:.2f} mm, beads {NB} x r {RB}, nath volume {nath.volume():.2f} mm3")

body = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                           face_id=np.arange(len(F), dtype=np.uint32)))
assert body.status() == mf.Error.NoError, body.status()
bid = body.original_id()
out = body + nath
m = out.to_mesh()
V2 = np.asarray(m.vert_properties)[:, :3].astype(np.float64)
F2 = np.asarray(m.tri_verts).astype(np.int64)
fid = np.asarray(m.face_id).astype(np.int64)
ri = np.asarray(m.run_index).astype(np.int64) // 3
ro = np.asarray(m.run_original_id).astype(np.int64)
src = np.full(len(F2), -1, np.int64)
# the body is the run with by far the most triangles (constructed meshes get their run id at boolean time)
k = int(np.argmax(np.diff(ri)))
src[ri[k]:ri[k + 1]] = fid[ri[k]:ri[k + 1]]
print("runs", list(zip(ro.tolist(), np.diff(ri).tolist())))
isn = src < 0
print(f"faces {len(F)} -> {len(F2)}; nath faces {isn.sum()}; body faces kept verbatim "
      f"{np.isin(np.arange(len(F)), src).mean() * 100:.3f} %")
# checks: one body, watertight (every edge twice, consistent)
e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e[:, 0] * len(V2) + e[:, 1], return_counts=True)
print(f"edges used != 2: {(cnt != 2).sum()}; genus {out.genus()}; bodies {len(out.decompose())}; "
      f"volume {body.volume():.1f} -> {out.volume():.1f} mm3 (+{out.volume() - body.volume():.2f})")
np.savez(sys.argv[1], v=V2, f=F2.astype(np.int32), src=src, nath=isn)
if len(sys.argv) > 2:
    json.dump({"centres": beads.tolist(), "r": RB, "path": P[::10].tolist(), "tube_r": RT,
               "arc": [CU, CV, RU, RV, A0, A1]}, open(sys.argv[2], "w"), indent=1)
