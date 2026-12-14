"""Trial of Gemini round-3 "paint follows clay" toolkit on the real couple_green_saree v8 heads (read-only on projects/).
usage: trial.py IN.npz TAG [--tune]
Writes scripts/clay_follow_trial/masks_TAG_WHO.npz + report_TAG.json.  The toolkit is imported from
external/gemini_round3/sculpt_paint_round3 (not copied)."""
import sys, json, time
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
TK = ROOT / "external/gemini_round3/sculpt_paint_round3"
sys.path.insert(0, str(TK))
import sculpt_paint.mesh_ops as mo
import sculpt_paint.relief_seg as rs
import sculpt_paint.hair_strands as hs
import sculpt_paint.eyeball_fit as ef
import sculpt_paint.paint_follows_clay as pfc

TUNE = "--tune" in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith("--")]
src, tag = args[0], args[1]

if TUNE:
    # Real Tripo heads: median edge 0.03-0.08 mm, so the toolkit's 120-step diffusion cap turns its 2.6 mm base
    # surface into a ~0.6 mm one.  Raise the cap (time cost measured below).
    _orig = mo.diffuse_vertex_field

    def diffuse_uncapped(P, X, sigma_mm, mean_edge_mm):
        steps = max(1, int(round((sigma_mm / max(mean_edge_mm, 1e-4)) ** 2 * 0.5)))
        steps = min(steps, 1500)
        Y = X.astype(np.float64, copy=True)
        for _ in range(steps):
            Y = 0.5 * Y + 0.5 * (P @ Y)
        return Y
    mo.diffuse_vertex_field = diffuse_uncapped
    rs.diffuse_vertex_field = diffuse_uncapped

# Faster component prune (the toolkit loops np.unique over every component id: O(ncomp * M))
def connected_face_components_fast(f, face_mask, fa=None, fb=None):
    return mo.connected_face_components(f, face_mask, fa, fb)

heads = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/heads.json"))
z = np.load(src)
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int32); P = z["person"].astype(np.int32)
fc_all = V[F].mean(1)
report = {"src": src, "tag": tag, "tune": TUNE, "heads": {}}

for who, pid in (("groom", 0), ("bride", 1)):
    h = heads[who]
    o = np.asarray(h["origin"]); N = np.asarray(h["normal"]); U = np.asarray(h["up"])
    t0 = time.perf_counter()
    m = (P == pid) & (np.linalg.norm(fc_all - o, axis=1) < 30.0)
    idx = np.flatnonzero(m)
    sub = F[idx]; uv, inv = np.unique(sub, return_inverse=True)
    v = V[uv]; f = inv.reshape(-1, 3).astype(np.int32); lab = L[idx]
    R0 = 2.6
    lm = {"left_eye": np.asarray(h["eye_l"]["iris"]) - N * R0,
          "right_eye": np.asarray(h["eye_r"]["iris"]) - N * R0,
          "face_normal": N, "up_vec": U}
    tm = {"crop_s": time.perf_counter() - t0, "faces": int(len(f)), "verts": int(len(v))}
    _, fa_area, _ = mo.face_normals_and_areas(v, f)
    W, _P = mo.build_vertex_adjacency(v, f)
    tm["median_edge_mm"] = float(np.median(W.data))

    t = time.perf_counter(); relief = rs.segment_facial_relief(v, f, lm); tm["relief_s"] = time.perf_counter() - t
    t = time.perf_counter()
    eL = ef.fit_eyeball_and_opening(v, f, lm["left_eye"], N, U, relief)
    eR = ef.fit_eyeball_and_opening(v, f, lm["right_eye"], N, U, relief)
    tm["eyeball_s"] = time.perf_counter() - t
    t = time.perf_counter(); st = hs.segment_free_strands_and_fuse(v, f, relief); tm["strands_s"] = time.perf_counter() - t

    eyeball = eL["white_face_mask"] | eR["white_face_mask"]
    upper = relief["upper_lid"] & ~eyeball & ~relief["lower_lid_rim"]
    brow = relief["brow_ridge"] & ~upper & ~eyeball
    masks = {"brow_ridge": brow, "upper_lid": upper, "eyeball": eyeball,
             "hair_strand": st["strand_only_mask"], "hair_mass": st["hair_full_mask"] & ~st["strand_only_mask"]}
    t = time.perf_counter()
    qa = pfc.check_paint_follows_clay(v, f, lab, masks, lower_lid_mask=relief["lower_lid_rim"])
    tm["check_s"] = time.perf_counter() - t

    # extra diagnostics: where the faults sit (unpainted / spill faces), for the renders
    exp = {"brow_ridge": 1, "upper_lid": 1, "eyeball": 2, "hair_strand": 1}
    unp = np.zeros(len(f), bool)
    for k, e in exp.items():
        unp |= masks[k] & (lab != e)
    lowspill = relief["lower_lid_rim"] & (lab == 2)
    # white outside the fitted eyeball near the eyes (wings / lower-lid white) = what the gate does not see
    cen = 0.5 * (eL["center"] + eR["center"])
    near_eye = np.zeros(len(f), bool)
    fcs = v[f].mean(1)
    for e in (eL, eR):
        near_eye |= np.linalg.norm(fcs - e["center"], axis=1) < 4.0
    white_off = near_eye & (lab == 2) & ~eyeball
    area = lambda mm: round(float(fa_area[mm].sum()), 3)
    rep = {"timing": {k: (round(x, 2) if isinstance(x, float) else x) for k, x in tm.items()},
           "eye_fit": {"L_center": eL["center"].round(3).tolist(), "L_r": round(eL["radius"], 3),
                       "R_center": eR["center"].round(3).tolist(), "R_r": round(eR["radius"], 3),
                       "L_white_mm2": area(eL["white_face_mask"]), "R_white_mm2": area(eR["white_face_mask"])},
           "mask_mm2": {k: area(relief[k]) for k in ("brow_ridge", "upper_lid", "lower_lid_rim", "eyeball", "hair_mass",
                                                     "hair_strand", "scalp_boundary")},
           "qa_mask_mm2": {k: area(mm) for k, mm in masks.items()},
           "painted_mm2_near_eyes": {"white": area(near_eye & (lab == 2)), "black": area(near_eye & (lab == 1))},
           "white_off_fitted_eyeball_mm2": area(white_off),
           "lower_lid_rim_white_mm2": area(lowspill),
           "qa": {"passed": qa["passed"], "failures": qa["failures"],
                  "features": {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in d.items()}
                               for k, d in qa["features"].items()}}}
    report["heads"][who] = rep
    print(who, json.dumps(rep, indent=1), flush=True)
    np.savez_compressed(OUT / f"masks_{tag}_{who}.npz", idx=idx, v=v.astype(np.float32), f=f, l=lab,
                        lower_lid_rim=relief["lower_lid_rim"], relief_eyeball=relief["eyeball"],
                        unpainted=unp, white_off=white_off, height=relief["height_mm"].astype(np.float32),
                        H025=relief["H_scales"][0.25].astype(np.float32), H060=relief["H_scales"][0.60].astype(np.float32),
                        eL_c=eL["center"], eR_c=eR["center"], eL_r=eL["radius"], eR_r=eR["radius"],
                        **{k: mm for k, mm in masks.items()})

json.dump(report, open(OUT / f"report_{tag}.json", "w"), indent=1)
