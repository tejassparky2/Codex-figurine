"""r1i: the family-of-3 brow method (Gemini v10 step 3 wrap + v11 smooth_binary_contour), as is, on the seeds of
i1_seed.py.  Both brows of one person go through one wrap call and one smoothing call (as the source did with its 4).
  in : work/<who>_i1.npz (+ _eye / _frame masks), work/seed.json (brow centres)
  out: work/<who>_i2a.npz (after the wrap), work/<who>_i2.npz (final), work/<who>_i2_eye.npy, _frame.npy,
       work/<who>_i2_parent.npy (final face -> input face), work/gemini.json
  --smooth-only: variant B = only the v11 smoothing on the seeds (no v10 wrap) -> work/<who>_i2s*.npz
usage: i2_gemini.py [--smooth-only] [who ...]"""
import sys, json, time
import numpy as np
from scipy.spatial import cKDTree
import r1i_lib as RL
from r1i_lib import hc, r6

if __name__ == "__main__":
    seed = json.load(open(RL.WORK / "seed.json"))
    gj = RL.WORK / "gemini.json"
    out = json.load(open(gj)) if gj.exists() else {}
    SO = "--smooth-only" in sys.argv
    TAG = "i2s" if SO else "i2"
    for who in ([a for a in sys.argv[1:] if not a.startswith("--")] or ["groom", "bride"]):
        t0 = time.time()
        z = hc.load(who, RL.WORK / f"{who}_i1.npz")
        eye = np.load(RL.WORK / f"{who}_i1_eye.npy"); frame = np.load(RL.WORK / f"{who}_i1_frame.npy")
        V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
        cen = V[F].mean(1)
        fixed = r6.design_fixed(V, F, eye, 0.4, cen) | frame | z["cap"].astype(bool)
        targets = [np.array(seed[f"{who}_targets"][s]) for s in ("R", "L")]
        # ---- 05 step 3 ----
        if SO:
            L1, info1 = L.copy(), {}
        else:
            L1, info1 = RL.step3_wrap(V, F, L, who, targets, fixed, frame)
            z1 = dict(z); z1["l"] = L1.astype(z["l"].dtype)
            hc.save(RL.WORK / f"{who}_i2a.npz", z1, who)
        # ---- 06 step 4 + 5A: halo and 14-pass smoothing ----
        ei, ej = RL.face_adj(F)
        Lc = np.where(frame, 9, L1)                 # frame = its own label (fused to the face in this mesh)
        _, cc0 = RL.label_cc(Lc, ei, ej)
        cids = RL.brow_component_ids(cen, Lc, cc0, targets)
        is_brow = np.isin(cc0, cids)
        other_blk = (L1 == RL.BLACK) & ~is_brow
        other_tree = cKDTree(cen[other_blk])
        d_oth, _ = other_tree.query(cen, workers=-1)
        zone = np.zeros(len(F), bool)
        for cid in cids:
            d_b, _ = cKDTree(cen[cc0 == cid]).query(cen, workers=-1, distance_upper_bound=2.0)
            zone |= (d_b < 1.35) & (d_oth > 0.80) & np.isin(L1, [0, 1])
        zone &= ~fixed
        A = RL.build_avg_mat(len(V), F)
        V2, F2, L2, par = RL.smooth_binary_contour(V, F, Lc, A, zone, smooth_iters=14)   # frame verts locked (label 9)
        L2 = np.where(L2 == 9, L1[par], L2)
        z2 = {k: v for k, v in z.items()}
        z2["V"] = V2; z2["f"] = F2.astype(z["f"].dtype); z2["l"] = L2.astype(z["l"].dtype)
        z2["cap"] = z["cap"][par]; z2["src"] = z["src"][par]
        hc.save(RL.WORK / f"{who}_{TAG}.npz", z2, who)
        np.save(RL.WORK / f"{who}_{TAG}_eye.npy", eye[par]); np.save(RL.WORK / f"{who}_{TAG}_frame.npy", frame[par])
        np.save(RL.WORK / f"{who}_{TAG}_parent.npy", par)
        _, A0 = r6.normals(V, F); _, A2 = r6.normals(V2, F2)
        # label changes vs the ORIGINAL input (the r1e / r1g final) through the parent map
        L_in = hc.load(who)["l"].astype(np.int64)
        ch = L2 != L_in[par]
        a, b, h = hc.abh(who, V2[F2].mean(1))
        box = (np.abs(a) < 7.6) & (b > 0.3) & (b < 4.2) & (h > -4.0)
        protch = (eye[par] | frame[par]) & ch
        out[f"{who}_{TAG}"] = dict(wrap=info1, zone_faces=int(zone.sum()), faces_in=int(len(F)), faces_out=int(len(F2)),
                        edges=list(map(int, r6.edge_stats(F2))),
                        changed_mm2_inside_box=round(float(A2[ch & box].sum()), 4),
                        changed_mm2_outside_box=round(float(A2[ch & ~box].sum()), 4),
                        changed_mm2_eye_or_frame=round(float(A2[protch].sum()), 4),
                        changed_by_colour_from_to={f"{i}->{j}": round(float(A2[ch & (L_in[par] == i) & (L2 == j)].sum()), 4)
                                                   for i in range(6) for j in range(6) if (ch & (L_in[par] == i) & (L2 == j)).any()},
                        mm2_per_colour_before=np.round(np.bincount(L_in, A0, 6), 3).tolist(),
                        mm2_per_colour_after=np.round(np.bincount(L2, A2, 6), 3).tolist(),
                        seconds=round(time.time() - t0, 1))
        print(who, TAG, json.dumps(out[f"{who}_{TAG}"]))
        json.dump(out, open(gj, "w"), indent=1)
