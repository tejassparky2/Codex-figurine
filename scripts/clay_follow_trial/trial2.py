"""Trial of ChatGPT round-3 Clay QA (external/chatgpt_round3/Clay_QA_Python, imported, not copied) on the real
couple_green_saree v8 heads.  usage: trial2.py IN.npz TAG
Paint masks are SEMANTIC (its Round3.md): brow paint = black near the brow clay, not hair/frame/lid; eye paint = white
near the ball + black inside the ball (iris); strand paint = black near the strand clay.  blocked = the groom's glasses
frame, found by the s4_glasses.py thickness ray (inward ray leaves the solid within 2.2 mm) in a box round his eyes.
Writes masks2_TAG_WHO.npz + report2_TAG.json."""
import sys, json, time
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / "external/chatgpt_round3/Clay_QA_Python"))
from surface import Surface, frame
from relief import segment
from review import measure, screen

src, tag = sys.argv[1], sys.argv[2]
heads = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/heads.json"))
z = np.load(src)
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int32); P = z["person"].astype(np.int32)
C = V[F].mean(1)
BLACK, WHITE, SKIN = 1, 2, 0
report = {"src": src, "tag": tag, "heads": {}}


def frame_mask(idx, h):
    """s4_glasses.py thickness test on the head crop (rims, bridge, arms ~1-1.5 mm thick; head > 10 mm)."""
    import trimesh
    sub = F[idx]; uv, inv = np.unique(sub, return_inverse=True)
    m = trimesh.Trimesh(V[uv], inv.reshape(-1, 3), process=False)
    o = np.asarray(h["origin"]); R = np.asarray(h["right"]); U = np.asarray(h["up"]); N = np.asarray(h["normal"])
    D = h["interocular_mm"]; rel = m.triangles_center - o
    u, vv, n = rel @ R / D, rel @ U / D, rel @ N
    box = np.flatnonzero((np.abs(u) < 1.35) & (vv > -0.75) & (vv < 0.6) & (n > -1.2 * D))
    fn = m.face_normals[box]; org = m.triangles_center[box] - fn * 1e-3
    loc, ri, ti = m.ray.intersects_location(org, -fn, multiple_hits=False)
    t = np.full(len(box), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
    thin = np.zeros(len(idx), bool); thin[box[t < 2.2]] = True
    # keep big connected thin pieces only (s4: >= 8 mm2)
    S = Surface(V, F[idx])
    return S.components(thin, minarea=8.0)


for who, pid in (("groom", 0), ("bride", 1)):
    h = heads[who]
    o = np.asarray(h["origin"])
    lm = {"eyes": [h["eye_l"]["iris"], h["eye_r"]["iris"]], "nose": h["nose_tip"], "normal": h["normal"], "pid": pid}
    idx = np.flatnonzero((P == pid) & (np.linalg.norm(C - o, axis=1) < 30.0))
    tm = {"faces": int(len(idx))}
    blocked = np.zeros(len(F), bool)
    if who == "groom":
        t = time.perf_counter(); fm = frame_mask(idx, h); blocked[idx[fm]] = True; tm["frame_ray_s"] = time.perf_counter() - t
    t = time.perf_counter()
    try:
        m, eyes, flags = segment(V, F, L, P, lm, pid=pid, blocked=blocked)
        err = None
    except Exception as e:          # report, do not hide
        m, eyes, flags, err = None, [], [], repr(e)
    tm["segment_s"] = time.perf_counter() - t
    rep = {"timing": tm, "error": err, "flags": flags}
    if m is None:
        report["heads"][who] = rep; print(who, rep, flush=True); continue
    t = time.perf_counter()
    S = Surface(V, F[idx])
    tm["surface_s"] = time.perf_counter() - t
    lab = L[idx]; mk = {k: a[idx] for k, a in m.items()}; blk = blocked[idx]
    area = lambda a: round(float(S.area[a].sum()), 3)
    rep["mask_mm2"] = {k: area(a) for k, a in mk.items()}
    rep["eyes"] = [{"sphere": e["sphere"].round(3).tolist(), "fit_p75": round(float(e["fit_p75"]), 4), "flags": e["flags"]}
                   for e in eyes]

    def near(mask, r):
        return S.distance(mask, limit=r) <= r
    hair = mk["hair_mass"] | mk["hair_strand"]
    # left/right split in the head frame (x < 0 = image-left)
    origin, Rm, sep = frame(lm)
    xq = ((S.c - origin) @ Rm)[:, 0]
    feats = {}
    for side, sm in (("L", xq < 0), ("R", xq >= 0)):
        brow = mk["brow_ridge"] & sm
        up = mk["upper_lid"] & sm; ball = mk["eyeball"] & sm; low = mk["lower_lid_rim"] & sm
        feats[f"brow_{side}"] = (brow, (lab == BLACK) & near(brow, 0.6) & ~hair & ~blk & ~up & ~ball)
        feats[f"upper_lid_{side}"] = (up, (lab == BLACK) & near(up, 0.6) & ~ball & ~blk & ~mk["brow_ridge"] & ~hair)
        feats[f"eyeball_{side}"] = (ball, (((lab == WHITE) & near(ball | low | up, 1.0)) | ((lab == BLACK) & ball)) & ~blk)
        feats[f"lower_rim_white_{side}"] = (low, None)
    feats["hair_strand"] = (mk["hair_strand"], (lab == BLACK) & near(mk["hair_strand"], 0.6) & ~mk["brow_ridge"] & ~blk
                            & ~mk["upper_lid"] & ~mk["eyeball"])
    t = time.perf_counter()
    res = {}
    for k, (clay, paint) in feats.items():
        if paint is None:
            res[k] = {"white_on_lower_rim_mm2": area(clay & (lab == WHITE)), "skin_on_lower_rim_mm2": area(clay & (lab == SKIN))}
            continue
        q = measure(S, clay, paint)
        r = {"clay_mm2": area(clay), "unpainted_mm2": round(q["unpainted_mm2"], 3), "off_mm2": round(q["off_mm2"], 3),
             "screen": screen(q)}
        for d in ("paint_to_foot", "foot_to_paint"):
            if q[d] is not None:
                r[d] = {kk: round(vv, 3) for kk, vv in q[d].items()}
        res[k] = r
    tm["measure_s"] = time.perf_counter() - t
    rep["features"] = res
    report["heads"][who] = rep
    print(who, json.dumps(rep, indent=1), flush=True)
    unp = np.zeros(len(idx), bool); off = np.zeros(len(idx), bool)
    for k, (clay, paint) in feats.items():
        if paint is not None:
            unp |= clay & ~paint; off |= paint & ~clay
    np.savez_compressed(OUT / f"masks2_{tag}_{who}.npz", idx=idx, blocked=blk, unpainted=unp, off=off, **mk)

json.dump(report, open(OUT / f"report2_{tag}.json", "w"), indent=1)
