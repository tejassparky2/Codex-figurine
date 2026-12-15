"""tseg2 2: the pot's joint, re-cut from the closed solid (no carve, no stair steps).  Height field along D (pot leaves along
+D, up-left-front), 0.2 mm columns, min-cut joint (wall 1.5 mm, crosses the surface square), then smoothed inside its bounds.
out: pot_joint.npz (R xs zs h), rest.npz (U without the pot, for step 3), t2.json"""
from jlib import *
import json
t0 = time.time(); D = np.array([float(x) for x in sys.argv[1].split(",")]) if len(sys.argv) > 1 else np.array([-0.5, -0.5, 0.7071]); R = rot(D); G = 0.2; WALL = 1.5
z = np.load("st.npz"); V = z["V"]; F = z["F"].astype(np.int64); L = z["L"].astype(np.int64); own = z["own"].astype(np.int64); VL = V @ R.T; c = VL[F].mean(1); a = meshops.face_areas(V, F)
p = c[own == 0]; lo_ = p.min(0); hi_ = p.max(0); xs = np.arange(lo_[0] - 4, hi_[0] + 4, G); zs = np.arange(lo_[2] - 4, hi_[2] + 4, G)
lo, hi, conf = bounds(c, meshops.face_normals_areas(VL, F)[0][:, 1], own == 0, own != 0, xs, zs); y0 = lo_[1] - 2; y1 = hi_[1] + 8
front_air = hi < y0 + 0.5; h0 = np.where(np.isfinite(lo), lo + 0.2, np.minimum(hi - 0.2, y0 + 0.6)); h0 = np.clip(h0, np.where(np.isfinite(lo), lo, -1e9), np.where(np.isfinite(hi), hi, 1e9))
near = np.all((c > [xs[0] - 3, y0 - 3, zs[0] - 3]) & (c < [xs[-1] + 3, y1 + 3, zs[-1] + 3]), 1)
# joint_minwall needs whole columns to know inside/outside: keep every face whose column is in the box
col = (c[:, 0] > xs[0] - 1) & (c[:, 0] < xs[-1] + 1) & (c[:, 2] > zs[0] - 1) & (c[:, 2] < zs[-1] + 1)
free = np.ones(h0.shape, bool); free[[0, -1]] = False; free[:, [0, -1]] = False; free &= ~front_air
h, r = jm.optimise(VL, F[col], xs, zs, h0, lo, hi, free, wall=WALL, dy=0.15, K=25.0, yrange=(y0, y1), verbose=True)
rep = {"D": D.tolist(), "mincut": r, "conflict_nodes": int(conf.sum()), "blocked_columns": int(front_air.sum()), "shallow_mm2": [round(jm.shallow_joint_area(VL, F[col], xs, zs, q, WALL), 1) for q in (h0, h)]}
l2 = np.where(np.isfinite(lo), lo, -1e9); u2 = np.where(np.isfinite(hi), hi, 1e9); pin = front_air
hraw = h.copy()
for _ in range(3): g = np.clip(ndimage.gaussian_filter(h, 1.2), l2, u2); h = np.where(pin, h, g)
rim = rim_points(V, F, own, [0], [1, 2]) @ R.T; m_ = np.zeros(h.shape, bool); m_[np.clip(np.rint((rim[:, 0] - xs[0]) / G).astype(int), 0, len(xs) - 1), np.clip(np.rint((rim[:, 2] - zs[0]) / G).astype(int), 0, len(zs) - 1)] = True
w_ = np.clip((ndimage.distance_transform_edt(~m_) * G - 0.5) / 1.1, 0, 1); w_ = w_ * w_ * (3 - 2 * w_); h = hraw * (1 - w_) + h * w_      # square at the outline, smooth inside
rep["shallow_mm2"].append(round(jm.shallow_joint_area(VL, F[col], xs, zs, h, WALL), 1))
np.savez("pot_joint.npz", R=R, xs=xs, zs=zs, h=h, D=D, hraw=hraw)
Sv, Sf, n = sheet(xs, zs, h, y0 - 60); Rp = solid(Sv @ R, Sf); U = mk(V, F, np.arange(len(F))); uid = oid(U); half = m3.Manifold.cube([300, 300, 300]).translate([-150, -150, 0])
P = U ^ Rp; ps = sorted(P.decompose(), key=lambda m: -m.volume()); pc = [np.asarray(m.to_mesh().vert_properties)[:, :3].mean(0) for m in ps]; k = int(np.argmin([np.linalg.norm(q - V[F[own == 0]].reshape(-1, 3).mean(0)) if m.volume() > 100 else 1e9 for q, m in zip(pc, ps)]))
rep["cut_pieces_mm3"] = [[round(m.volume(), 2), q.round(1).tolist()] for m, q in zip(ps[:6], pc)]; POT = ps[k]; rest = (U - POT) ^ half
v, f, s, fid = to_np(POT, [uid]); aa = meshops.face_areas(v, f); g_ = s == 0; rep["pot"] = {"volume": round(POT.volume(), 1), "gold_mm2": round(float(aa[g_ & (L[np.clip(fid, 0, len(L) - 1)] == pal.GOLD)].sum()), 1), "other_outer_mm2": {pal.NAMES[q]: round(float(aa[g_ & (L[np.clip(fid, 0, len(L) - 1)] == q)].sum()), 2) for q in range(7) if q != pal.GOLD}, "glue_mm2": round(float(aa[~g_].sum()), 1)}
v, f, s, fid = to_np(rest, [uid]); o = s == 0; lab = np.where(o, L[np.clip(fid, 0, len(L) - 1)], -1); ow = np.where(o, own[np.clip(fid, 0, len(L) - 1)], -1); zb = ~o & (np.abs(v[f].mean(1)[:, 2]) < 1e-3); ow[zb] = 2; lab[zb] = pal.BROWN
aa = meshops.face_areas(v, f); rep["rest"] = {"volume": round(rest.volume(), 1), "bodies": len(rest.decompose()), "gold_left_mm2": round(float(aa[(lab == pal.GOLD)].sum()), 2), "pocket_mm2": round(float(aa[ow == -1].sum()), 1)}
np.savez("rest.npz", v=v, f=f.astype(np.int32), l=lab.astype(np.int8), own=ow.astype(np.int8)); rep["sec"] = round(time.time() - t0, 1); print(json.dumps(rep, indent=0)); json.dump(rep, open("t2.json", "w"), indent=1)
