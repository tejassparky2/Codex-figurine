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

v2 (r1b, coordinator: "reads as a cluster of balls on the cheek ... the photo shows a slim crescent hooking from the
nostril"): the photo crescent measured at 4.1 px/mm is ~2.3 mm tall, ~1.1 mm wide, ~0.6 mm thick, convex to the cheek,
from the top of her LEFT wing round its outer edge to the wing's foot near the lip line.  v2 = a TAPERED WIRE (tube
radius 0.20 at the ends -> 0.34 mid-arc, centre on the surface = half sunk) + 7 small beads on it (r 0.26 at the ends ->
0.34 mid-arc, centre 0.06 mm above the surface), on a taller, narrower arc than v1.  Every path point is ON the sculpt, so
the whole crescent is fused (no free span; the free-standing section question does not arise: see the json).
v1 (r1) = 7 beads r 0.5 + tube 0.38 on arc (1.8, -3.55, 0.62, 0.95, 110..-100): work/s0_nath_v1.py.
usage: s0_nath.py out.npz [out.json]"""
import sys, json
sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, job
import manifold3d as mf
import trimesh

CU, CV, RU, RV = 1.85, -3.65, 0.55, 1.15       # arc centre + radii (mm, head frame)
A0, A1 = 105.0, -105.0                          # arc angles (deg, 0 = outward / viewer's right)
NB, RB0, RB1, OFF_B = 7, 0.26, 0.34, 0.06      # beads: radius at the ends / mid-arc; centre height above surface (mm)
RT0, RT1, OFF_T = 0.20, 0.34, 0.0               # tapered wire: radius at the ends / mid-arc; centre on the surface
RB = RB1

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
def taper(x, r0, r1):                           # crescent profile: r0 at the ends, r1 mid-arc
    return r0 + (r1 - r0) * np.sin(np.pi * np.clip(x, 0, 1)) ** 0.8


sb = np.linspace(RB0 * 0.6, L - RB0 * 0.6, NB)
ib = np.searchsorted(s, sb).clip(0, len(P) - 1)
rb = taper(sb / L, RB0, RB1)
beads = P[ib] + Nn[ib] * OFF_B
mf.set_circular_segments(28)
solids = [mf.Manifold.sphere(float(r_), 24).translate(tuple(b)) for b, r_ in zip(beads, rb)]
st = np.linspace(0, L, max(16, int(L / 0.12)))
it = np.searchsorted(s, st).clip(0, len(P) - 1)
tc = P[it] + Nn[it] * OFF_T
rt = taper(st / L, RT0, RT1)
balls = [mf.Manifold.sphere(float(r_), 16).translate(tuple(q)) for q, r_ in zip(tc, rt)]
for a, b in zip(balls[:-1], balls[1:]):
    solids.append(mf.Manifold.batch_hull([a, b]))
nath = mf.Manifold.batch_boolean(solids, mf.OpType.Add)
print(f"path {L:.2f} mm, beads {NB} x r {rb.min():.2f}-{rb.max():.2f}, wire r {RT0}-{RT1}, nath volume {nath.volume():.2f} mm3")
# fused check: depth of the wire's underside below the skin at every path sample (> 0 = sunk = fused there)
sunk = rt - OFF_T                       # centre on the surface: the wire reaches rt below it along the normal
cap = np.array([r_ * r_ * np.arccos(OFF_T / r_ * -1) - (-OFF_T) * np.sqrt(r_ * r_ - OFF_T ** 2) for r_ in rt])
fused = {"path_mm": round(float(L), 2), "free_span_mm": 0.0, "min_sunk_mm": round(float(sunk.min()), 3),
         "contact_width_mm_min": round(float(2 * np.sqrt(rt.min() ** 2 - OFF_T ** 2)), 3),
         "proud_section_mm2_min_max": [round(float(np.pi * rt.min() ** 2 / 2), 3), round(float(np.pi * rt.max() ** 2 / 2), 3)],
         "proud_height_mm_max": round(float(max(rt.max() + OFF_T, rb.max() + OFF_B)), 3)}
print("fused", fused)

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
    json.dump({"version": 2, "centres": beads.tolist(), "r": RB, "bead_r": rb.tolist(), "path": P[::10].tolist(),
               "tube_r": [RT0, RT1], "arc": [CU, CV, RU, RV, A0, A1], "fused": fused,
               "volume_mm3": round(float(nath.volume()), 3)}, open(sys.argv[2], "w"), indent=1)
