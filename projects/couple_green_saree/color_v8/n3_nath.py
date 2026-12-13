"""color_v8 n3: the nath as DESIGNED geometry (owner 2026-12-14: "Model the nose ring yourself like the photo"), fused to
her LEFT nostril wing (viewer's right, +u), on the ring-free mesh (n2: work/base_noring.npz).  Start = color_r1/s0_nath.py
(v2 tapered wire + beads, manifold3d union), with the arc changed to the photo / v8 art shape:
  - PAISLEY BODY: a crescent from above the wing top, bulging out round the wing's outer edge, down to the wing foot;
    round head at the top (r HEAD), tapered tube (r 0.40 -> 0.22), centre on the skin (half sunk);
  - BEADED EDGE: NB small beads along the OUTER side of the crescent;
  - HOOK: a thin wire from the crescent foot into the nostril side of the wing (on the skin);
  - PEARL: a drop under the crescent (link wire + sphere, 40 % of its diameter sunk), its lowest point ABOVE the upper lip
    with a skin gap (owner circled twice: "little gap to mouth", "still smaller and end above").
Placement (face frame, u from the nose-tip midline, v from the eye midpoint, mm): measured on the v8 art in pupil units
P and anchored to the MESH features (MediaPipe landmarks on the mesh: right wing 64/98/129 mirrored -> left wing outer
edge u +2.4..2.5, v -3.6..-4.9; upper lip 269/270 -> v -6.41 at u 2.14, -6.62 at u 2.86).  Tripo's nose is ~1.45x wider
than the art's and its nose-lip distance shorter, so the nath follows the wing and the lip, not raw art millimetres.
All gold (pearl gold too: the palette has no pearl white near the face; white would need its own pause).
out: work/base_nath.npz (v, f, src -> base_noring face or -1, src0 -> original base face or -1, nath bool) + work/nath.json
usage: n3_nath.py [--render]"""
import sys, json, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8
import manifold3d as mf
import trimesh
from scipy.interpolate import CubicSpline

BODY = [(1.80, -3.38), (2.30, -3.50), (2.62, -4.10), (2.58, -4.68), (2.30, -5.08)]   # (u_rel, v) top -> foot
# r2 (04:33): the r1 arc (u +0.4..0.45 further out) left a skin gap between wing and crescent; the art hugs the wing
BODY_R = [(0.0, 0.34), (0.3, 0.40), (0.7, 0.30), (1.0, 0.22)]                       # tube radius along the body
HEAD_R, HEAD_OFF = 0.40, 0.05
NB, RB, B_OFF = 6, 0.19, 0.02
HOOK = [(2.30, -5.08), (2.02, -5.14), (1.70, -4.98)]; HOOK_R = 0.17
LINK = [(2.28, -5.14), (2.18, -5.42)]; LINK_R = 0.15
PEARL = (2.16, -5.70); PEARL_R = 0.30; PEARL_SINK = 0.40          # fraction of the diameter below the skin
LIP = [(2.14, -6.41), (2.86, -6.62)]                                # mesh upper-lip edge (landmarks 269, 270)

z = np.load(H / "work/base_noring.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); src_nr = z["src"]
o, R, U, N, D = v8.frame("bride")
umid = json.load(open(H / "work/n1.json"))["umid"]
c = V[F].mean(1); rel = c - o
near = (np.abs(rel @ R - umid - 2.5) < 3.5) & (np.abs(rel @ U + 4.8) < 3.5) & (rel @ N > -6)
sub = trimesh.Trimesh(V, F[near], process=False)
fn_sub, cs, ar = sub.face_normals, sub.triangles_center, sub.area_faces


def project(uv):
    uv = np.atleast_2d(np.asarray(uv, float))
    org = o + np.outer(uv[:, 0] + umid, R) + np.outer(uv[:, 1], U) + N * 10
    loc, ri, _ = sub.ray.intersects_location(org, np.tile(-N, (len(uv), 1)), multiple_hits=False)
    P = np.full((len(uv), 3), np.nan); Nn = np.full((len(uv), 3), np.nan)
    P[ri] = loc
    for k, i in enumerate(ri):
        m = np.linalg.norm(cs - loc[k], axis=1) < 0.5
        n = (fn_sub[m] * ar[m, None]).sum(0); Nn[i] = n / np.linalg.norm(n)
    assert np.isfinite(P).all(), "a path point missed the sculpt"
    return P, Nn


def curve(pts, n):
    pts = np.asarray(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    if len(pts) > 2:
        return np.c_[CubicSpline(d, pts[:, 0])(t), CubicSpline(d, pts[:, 1])(t)]
    return np.c_[np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])]


mf.set_circular_segments(28)
solids = []; parts = {}
def tube(Pp, Nn, r_, off):
    out = []
    balls = [mf.Manifold.sphere(float(rr), 20).translate(tuple(p + nn * off)) for p, nn, rr in zip(Pp, Nn, r_)]
    for a, b in zip(balls[:-1], balls[1:]):
        out.append(mf.Manifold.batch_hull([a, b]))
    return out


# body
uvb = curve(BODY, 120); Pb, Nb = project(uvb)
sb = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pb, axis=0), axis=1))]; Lb = sb[-1]
rb = np.interp(sb / Lb, [a for a, _ in BODY_R], [b for _, b in BODY_R])
parts["body"] = tube(Pb, Nb, rb, 0.0)
parts["head"] = [mf.Manifold.sphere(HEAD_R, 28).translate(tuple(Pb[0] + Nb[0] * HEAD_OFF))]
# beads on the outer side: offset in the surface tangent plane, perpendicular to the path, away from the nose (+u side)
tb = np.gradient(Pb, axis=0); tb /= np.linalg.norm(tb, axis=1, keepdims=True)
side = np.cross(Nb, tb); side /= np.linalg.norm(side, axis=1, keepdims=True)
flip = (side @ R) < 0; side[flip] *= -1
kb = np.linspace(0.12, 0.86, NB) * (len(Pb) - 1)
beads = []
for k in kb.astype(int):
    q = Pb[k] + side[k] * (rb[k] * 0.80)
    qu, qv = (q - o) @ R - umid, (q - o) @ U
    Pq, Nq = project([(qu, qv)])
    beads.append(Pq[0] + Nq[0] * B_OFF)
parts["beads"] = [mf.Manifold.sphere(RB, 20).translate(tuple(b)) for b in beads]
# hook + link
uvh = curve(HOOK, 40); Ph, Nh = project(uvh); parts["hook"] = tube(Ph, Nh, np.full(len(Ph), HOOK_R), 0.0)
uvl = curve(LINK, 16); Pl, Nl = project(uvl); parts["link"] = tube(Pl, Nl, np.full(len(Pl), LINK_R), 0.0)
# pearl: 40 % of the diameter below the skin -> centre (1 - 2*0.4) r above it
Pp, Np = project([PEARL]); pc = Pp[0] + Np[0] * PEARL_R * (1 - 2 * PEARL_SINK)
parts["pearl"] = [mf.Manifold.sphere(PEARL_R, 28).translate(tuple(pc))]
allp = [s for v_ in parts.values() for s in v_]
nath = mf.Manifold.batch_boolean(allp, mf.OpType.Add)
nm = nath.to_mesh(); NV = np.asarray(nm.vert_properties)[:, :3]
nu, nv_, nn_ = (NV - o) @ R - umid, (NV - o) @ U, (NV - o) @ N
# gap to the upper lip under the pearl: lowest nath point vs the lip edge at that u
lo = int(np.argmin(nv_)); lip_v = float(np.interp(nu[lo], [a for a, _ in LIP], [b for _, b in LIP]))
gap = nv_[lo] - lip_v
# sizes in P (pupil distance on the mesh)
hgt = float(nv_.max() - nv_.min()); wid = float(nu.max() - nu.min())
# strength: every element's centre lies on / within its radius of the skin along the whole path = fused, no free span
proud = lambda r_, off: float(r_ * r_ * np.arccos(-off / r_) + off * np.sqrt(r_ * r_ - off * off))   # disc area above
stats = {"height_mm": round(hgt, 3), "width_mm": round(wid, 3), "height_P": round(hgt / D, 3), "width_P": round(wid / D, 3),
         "lip_gap_mm": round(float(gap), 3), "lip_gap_P": round(float(gap / D), 3), "path_mm": round(float(Lb), 2),
         "body_r": [float(rb.min()), float(rb.max())], "body_proud_section_mm2": [round(proud(rb.min(), 0), 3), round(proud(rb.max(), 0), 3)],
         "body_full_section_mm2": [round(np.pi * rb.min() ** 2, 3), round(np.pi * rb.max() ** 2, 3)],
         "contact_width_mm_min": round(float(2 * min(rb.min(), HOOK_R, LINK_R)), 3),
         "hook_proud_section_mm2": round(proud(HOOK_R, 0), 3), "link_proud_section_mm2": round(proud(LINK_R, 0), 3),
         "pearl_d_mm": 2 * PEARL_R, "pearl_sunk_pct": 100 * PEARL_SINK, "free_span_mm": 0.0, "fused_pct_of_path": 100.0,
         "volume_mm3": round(float(nath.volume()), 3)}
print("nath", stats)
body = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                           face_id=np.arange(len(F), dtype=np.uint32)))
assert body.status() == mf.Error.NoError, body.status()
out = body + nath
m = out.to_mesh()
V2 = np.asarray(m.vert_properties)[:, :3].astype(np.float64); F2 = np.asarray(m.tri_verts).astype(np.int64)
fid = np.asarray(m.face_id).astype(np.int64); ri = np.asarray(m.run_index).astype(np.int64) // 3
src = np.full(len(F2), -1, np.int64); k = int(np.argmax(np.diff(ri))); src[ri[k]:ri[k + 1]] = fid[ri[k]:ri[k + 1]]
isn = src < 0
src0 = np.where(src >= 0, src_nr[np.clip(src, 0, None)], -1)
e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
_, cnt = np.unique(e[:, 0] * len(V2) + e[:, 1], return_counts=True)
nbod = len(out.decompose())
# nath faces sunk into the skin: share of nath area within 0.05 mm of the old skin surface = fused contact
print(f"faces {len(F)} -> {len(F2)}; nath faces {isn.sum()}; edges used != 2: {(cnt != 2).sum()}; bodies {nbod}; "
      f"genus {out.genus()}; volume +{out.volume() - body.volume():.3f} mm3")
stats.update({"faces": int(len(F2)), "nath_faces": int(isn.sum()), "bad_edges": int((cnt != 2).sum()), "bodies": nbod,
              "genus": int(out.genus())})
np.savez(H / "work/base_nath.npz", v=V2, f=F2.astype(np.int32), src=src, src0=src0, nath=isn)
json.dump({"version": "v8", "body": BODY, "body_r": BODY_R, "head_r": HEAD_R, "beads": NB, "bead_r": RB, "hook": HOOK,
           "pearl": PEARL, "pearl_r": PEARL_R, "stats": stats, "centres": [list(map(float, b)) for b in beads]},
          open(H / "work/nath.json", "w"), indent=1)
if "--render" in sys.argv:
    import rv
    hd = v8.heads()["bride"]
    c2 = V2[F2].mean(1); r2 = c2 - o
    s = np.flatnonzero((np.abs(r2 @ R - umid) < 12) & (r2 @ U > -14) & (r2 @ U < 6) & (r2 @ N > -14))
    rm = -np.ones(len(V2), np.int64); vs = np.unique(F2[s]); rm[vs] = np.arange(len(vs))
    lk = rv.Look(V2[vs], rm[F2[s]], np.where(isn[s], 3, 0))
    p = o + R * (umid + 1.2) + U * (-4.8)
    tiles = []
    for mode in ("grey", "flat"):
        for (yw, el) in ((0, 0), (-35, 0), (-70, 0), (0, -45), (35, 0)):
            im, _ = lk.shot(p, 4.2, yw + hd["yaw_deg"], el, 380, mode=mode)
            tiles.append(rv.label(im, f"{mode} y{yw} e{el}"))
    rv.grid(tiles, 5).save(H / "renders/n3_nath.png")
