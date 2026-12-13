"""color_v8 Gemini round-2 checks (coordinator 2026-12-14, docs/brainstorm/gemini_round2_2026-12-14.md), report only:
 #8  eye symmetry + gaze: per eye in the head plane (u, v): white area, opening height (white hull), iris centre offset
     in the opening (gaze, fraction of the opening width) vs the ART's own L/R gaze (MediaPipe on the art crop:
     iris 468/473 vs the eye corners 33-133 / 362-263).
 #9  forbidden contacts (shared edge length, mm): sclera|skin on the UPPER lid (no lash), sclera|hair (white next to a
     big black component > 15 mm2), red|white, gold|white outside the pearl, skin islands enclosed by white, other
     colours (green/red/gold/white) inside the face oval away from the designed features.
 #10 hidden zones: renders (back of head, under the chin, behind each ear, nape, neck/collar) + small same-colour islands
     (< 0.3 mm2) counted per zone.
 (#14 regression lock = fz_corridor.py.)
usage: c8_checks.py final.npz TAG   -> check/c8_<TAG>.json + renders/<TAG>_hidden_<who>.jpg"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, rv, cv2, meshops
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image

z = np.load(sys.argv[1]); TAG = sys.argv[2]
V0 = z["v"].astype(np.float64); F0 = z["f"].astype(np.int64); L0 = z["l"].astype(np.int64); per0 = z["person"].astype(int)
nj = json.load(open(H / "work/nath.json")); um = json.load(open(H / "work/n1.json"))["umid"]
# art gaze (fraction of the eye width, + = toward the viewer's right)
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=str(H.parents[2] / "tools/models/face_landmarker.task")), num_faces=1))
art = np.asarray(Image.open(H.parent / "approved/couple_photo_v8_front_4k.png").convert("RGB"))
ARTG = {}
for who, (cx, cy) in (("groom", (1152, 340)), ("bride", (1660, 500))):
    x0, y0 = max(cx - 400, 0), max(cy - 400, 0)
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(art[y0:y0 + 800, x0:x0 + 800])))
    P = np.array([[p.x * 800, p.y * 800] for p in res.face_landmarks[0]])
    g = {}
    for side, (ir, a, b) in (("L", (468, 33, 133)), ("R", (473, 362, 263))):
        w = np.linalg.norm(P[b] - P[a]); mid = (P[a] + P[b]) / 2
        g[side] = round(float((P[ir][0] - mid[0]) / w), 3)
    ARTG[who] = g
out = {}
for who, pid in (("groom", 0), ("bride", 1)):
    m = per0 == pid
    rm = -np.ones(len(V0), np.int64); vs = np.unique(F0[m]); rm[vs] = np.arange(len(vs))
    V, F, L = V0[vs], rm[F0[m]], L0[m]
    o, R, U, N, D = v8.frame(who)
    c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
    nrm, ar = meshops.face_normals_areas(V, F)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    r = {}
    # ---- #8 eyes ----
    PPM = 60
    eyes = {}
    for side, sgn in (("L", -1), ("R", 1)):
        box = (sgn * u > 0.15 * D) & (sgn * u < 1.0 * D) & (v > -0.35 * D) & (v < 0.3 * D) & (n > -0.4 * D)
        def rast(mask):
            im = np.zeros((int(0.65 * D * PPM), int(1.2 * D * PPM)), np.uint8)
            for f in np.flatnonzero(mask):
                q = V[F[f]] - o
                pts = np.stack([(sgn * (q @ R) - 0.1 * D) * PPM, (0.3 * D - q @ U) * PPM], 1)
                cv2.fillPoly(im, [np.round(pts * 8).astype(np.int32)], 1, shift=3)
            return im.astype(bool)
        Wm = rast(box & (L == v8.WHITE)); Bm = rast(box & (L == v8.BLACK))
        if Wm.sum() == 0:
            eyes[side] = None; continue
        hull = np.zeros_like(Wm, np.uint8)
        ys, xs = np.nonzero(Wm); cv2.fillConvexPoly(hull, cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32)), 1)
        hull = hull.astype(bool)
        iris = Bm & hull
        x_l, x_r = xs.min(), xs.max(); wpx = x_r - x_l
        ic = np.array(np.nonzero(iris)).mean(1) if iris.any() else np.array([np.nan, np.nan])
        gaze = sgn * (ic[1] - (x_l + x_r) / 2) / max(wpx, 1)     # + = toward the viewer's right
        eyes[side] = {"white_mm2": round(Wm.sum() / PPM ** 2, 3), "open_w_mm": round(wpx / PPM, 3),
                      "open_h_mm": round((ys.max() - ys.min()) / PPM, 3), "iris_vis_mm2": round(iris.sum() / PPM ** 2, 3),
                      "gaze_frac": round(float(gaze), 3)}
    if eyes.get("L") and eyes.get("R"):
        eyes["white_ratio_L_over_R"] = round(eyes["L"]["white_mm2"] / max(eyes["R"]["white_mm2"], 1e-9), 3)
        eyes["iris_ratio_L_over_R"] = round(eyes["L"]["iris_vis_mm2"] / max(eyes["R"]["iris_vis_mm2"], 1e-9), 3)
        eyes["gaze_diff_LR"] = round(eyes["L"]["gaze_frac"] - eyes["R"]["gaze_frac"], 3)
    eyes["art_gaze"] = ARTG[who]
    r["#8_eyes"] = eyes
    # ---- #9 forbidden contacts ----
    face = (np.linalg.norm(rel, axis=1) < 1.6 * D) & (n > -0.6 * D)
    d = (L[fa] != L[fb]) & face[fa] & face[fb]
    la, lb, le = L[fa[d]], L[fb[d]], EL[d]
    pa_, pb_ = fa[d], fb[d]
    blk = L == v8.BLACK
    e = blk[fa] & blk[fb]
    nc, cp = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F),) * 2), directed=False)
    big = np.bincount(cp[blk], ar[blk], nc) > 15
    hair = blk & big[cp]
    pair = lambda A, B: ((la == A) & (lb == B)) | ((la == B) & (lb == A))
    # iris centre height per eye ~ the white's mid height: upper lid = white|skin edge above v_mid + 0.15 mm
    eyeband = (np.abs(u) > 0.15 * D) & (np.abs(u) < 1.0 * D) & (v > -0.35 * D) & (v < 0.3 * D)
    vmid = float(np.median(v[(L == v8.WHITE) & eyeband & face])) if ((L == v8.WHITE) & eyeband & face).any() else 0.0
    upper = (v[pa_] > vmid + 0.15) & (v[pb_] > vmid + 0.15) & eyeband[pa_]
    pearl = np.zeros(len(F), bool)
    if who == "bride":
        pu, pv = nj["pearl"]; pearl = np.hypot(u - um - pu, v - pv) < 0.6
    ws = (L[pa_] == v8.WHITE) | (L[pb_] == v8.WHITE)
    hairtouch = ws & (hair[pa_] | hair[pb_])
    oval = face & (np.abs(u) < 1.05 * D) & (v > -1.6 * D) & (v < 0.9 * D) & (n > -0.2 * D)
    others = oval & ~np.isin(L, [v8.SKIN, v8.BLACK, v8.WHITE]) & ~pearl
    if who == "bride":                                       # designed: bindi + sindoor (red), nath (gold)
        others &= ~((np.abs(u - 0.26) < 0.6) & (v > 1.5)) & ~((u - um > 1.0) & (u - um < 3.6) & (v > -6.3) & (v < -2.8))
    sk = L == v8.SKIN
    e2 = sk[fa] & sk[fb]
    nc2, cp2 = connected_components(coo_matrix((np.ones(e2.sum()), (fa[e2], fb[e2])), shape=(len(F),) * 2), directed=False)
    nb_white = np.zeros(nc2); nb_all = np.zeros(nc2)
    dd = sk[fa] != sk[fb]
    for x, y in ((fa[dd], fb[dd]), (fb[dd], fa[dd])):
        k = sk[x]; np.add.at(nb_all, cp2[x[k]], EL[dd][k]); np.add.at(nb_white, cp2[x[k]], EL[dd][k] * (L[y[k]] == v8.WHITE))
    enclosed = (nb_all > 0) & (nb_white / np.maximum(nb_all, 1e-9) > 0.95)
    r["#9_forbidden"] = {
        "sclera_skin_upper_lid_mm": round(float(le[pair(v8.WHITE, v8.SKIN) & upper].sum()), 3),
        "sclera_hair_mm": round(float(le[hairtouch].sum()), 3),
        "red_white_mm": round(float(le[pair(v8.RED, v8.WHITE)].sum()), 3),
        "gold_white_outside_pearl_mm": round(float(le[pair(v8.GOLD, v8.WHITE) & ~pearl[pa_] & ~pearl[pb_]].sum()), 3),
        "skin_islands_inside_white": int(enclosed.sum()),
        "other_colours_in_face_oval_mm2": round(float(ar[others].sum()), 3)}
    # ---- #10 hidden zones ----
    same = L[fa] == L[fb]
    nc3, cp3 = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
    sz3 = np.bincount(cp3, ar, nc3)
    small = sz3[cp3] < 0.3
    zones = {"back_of_head": (np.linalg.norm(rel, axis=1) < 2.2 * D) & (n < -0.3 * D) & (v > -1.2 * D),
             "under_chin": (np.abs(u) < 1.0 * D) & (v < -1.3 * D) & (v > -2.4 * D) & (n > -0.8 * D),
             "ears": (np.abs(u) > 0.95 * D) & (np.abs(u) < 1.8 * D) & (v > -1.4 * D) & (v < 0.6 * D),
             "nape": (np.abs(u) < 1.4 * D) & (v < -0.8 * D) & (v > -3.0 * D) & (n < -0.6 * D),
             "neck_collar": (np.abs(u) < 1.8 * D) & (v < -2.0 * D) & (v > -4.0 * D)}
    r["#10_hidden_small_islands"] = {k: {"islands": int(len(np.unique(cp3[zm & small]))), "mm2": round(float(ar[zm & small].sum()), 3)}
                                     for k, zm in zones.items()}
    lk = rv.Look(V.astype(np.float32), F, L.astype(np.int16))
    yaw0 = v8.heads()[who]["yaw_deg"]
    tiles = []
    for name, p, yw, el in (("back", o - N * 3 + U * 2, 180, 10), ("under chin", o - U * 14, 0, -60),
                            ("behind L ear", o - R * 9 - N * 3, -110, 0), ("behind R ear", o + R * 9 - N * 3, 110, 0),
                            ("nape", o - U * 12 - N * 4, 180, -20), ("neck/collar", o - U * 22, 0, -35)):
        img, _ = lk.shot(p, 10, yw + yaw0, el, 420, mode="flat"); tiles.append(rv.label(img, f"{who} {name}"))
    rv.grid(tiles, 3).convert("RGB").save(H / f"renders/{TAG}_hidden_{who}.jpg", quality=90)
    out[who] = r
    print(who, json.dumps(r))
json.dump(out, open(H / f"check/c8_{TAG}.json", "w"), indent=1)
