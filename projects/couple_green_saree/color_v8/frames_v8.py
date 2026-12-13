"""color_v8: head frames of BOTH people on the new Tripo mesh (couple_v8_mv_bec3e380), working frame = color_v8/intake
(fig.py measure frame: bbox-centred x/y, z 0..200 mm).  fig.py measure found ONE head and called it 'groom', but it is
the BRIDE (origin x +15.6, the viewer's right; his glasses hid his face from its detector).
Method: front texture render of each head (box zoom, 60 px/mm), MediaPipe FaceLandmarker (478 points incl. irises),
pixels -> 3D by a ray along +y onto the mesh (embree).  Frame: right = viewer-left iris -> viewer-right iris,
normal = least-squares face-plane normal of the landmark cloud (towards the viewer, -y), up = normal x right.
eye_l = the viewer-LEFT eye (negative u), as in intake/measure.json.
out: color_v8/work/heads.json (measure-like: origin/right/up/normal/interocular_mm/yaw_deg/eye_l/eye_r with iris,
inner, outer 3D) + work/frames.json (face_trace format) + work/frames_<who>.png (landmarks drawn)."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import glb_check as g
import trimesh
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

H = Path(__file__).resolve().parent
z = np.load(H / "intake/mesh.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); C = z["rgb"].astype(float)
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=str(ROOT / "tools/models/face_landmarker.task")), num_faces=1))
mesh = trimesh.Trimesh(V, F, process=False)
PPM = 60.0
out = {}; frames = {}
for who, (x0, x1) in (("groom", (-36.0, 6.0)), ("bride", (0.0, 32.0))):
    sel = (V[:, 0] > x0) & (V[:, 0] < x1)
    zt = V[sel, 2].max()
    lo = np.array([x0, V[:, 1].min(), zt - 50.0]); hi = np.array([x1, V[:, 1].max(), zt + 1.0])
    # g.render: half-width r = |ext_xy|/2*1.04, so give a box whose xy diagonal matches the wanted x span
    ext_x = x1 - x0; ext_y = 0.0
    lo2 = lo.copy(); hi2 = hi.copy(); lo2[1] = -0.0; hi2[1] = 0.0
    lo2[1], hi2[1] = -1e-3, 1e-3
    size = int(ext_x * 1.04 * PPM)
    img = g.render(V, F, C, [0], size=size, box=(lo2, hi2))[0]
    W_, H_ = img.size
    c = (lo2 + hi2) / 2; ext = hi2 - lo2; r = float(np.linalg.norm(ext[:2])) / 2 * 1.04; hz = ext[2] / 2 * 1.04
    pix2xz = lambda p: np.stack([c[0] + (p[:, 0] - W_ / 2) / (W_ / 2) * r, c[2] + (H_ / 2 - p[:, 1]) / (H_ / 2) * hz], 1)
    img.save(H / f"work/frames_{who}_raw.png")
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(np.asarray(img))))
    assert res.face_landmarks, f"{who}: no face found"
    P = np.array([[p.x * W_, p.y * H_] for p in res.face_landmarks[0]])
    xz = pix2xz(P)
    org = np.stack([xz[:, 0], np.full(len(xz), V[:, 1].min() - 5), xz[:, 1]], 1)
    loc, ri, _ = mesh.ray.intersects_location(org, np.tile([0, 1.0, 0], (len(org), 1)), multiple_hits=False)
    X = np.full((len(P), 3), np.nan); X[ri] = loc
    iL, iR = 468, 473                      # iris centres: 468 = viewer-left eye, 473 = viewer-right eye
    eL, eR = X[iL], X[iR]
    if P[iL, 0] > P[iR, 0]:
        eL, eR = eR, eL; iL, iR = iR, iL
    right = (eR - eL) / np.linalg.norm(eR - eL)
    # face plane from the non-glasses landmarks (forehead, cheeks, nose, mouth, chin)
    ok = np.isfinite(X).all(1)
    Q = X[ok]; Q0 = Q.mean(0); _, _, vt = np.linalg.svd(Q - Q0); nrm = vt[2]
    if nrm[1] > 0: nrm = -nrm
    nrm = nrm - right * (nrm @ right); nrm /= np.linalg.norm(nrm)
    up = np.cross(nrm, right); up /= np.linalg.norm(up)
    o = (eL + eR) / 2; D = float(np.linalg.norm(eR - eL))
    if who == "bride":                     # left corner 33/133 and right 362/263 belong to the viewer-left/right eye
        pass
    corners = {}
    for nm, (a, b) in (("l", (33, 133)), ("r", (362, 263))):
        A_, B_ = X[a], X[b]
        # viewer-left eye: outer = the one further from the midline
        pts = [A_, B_]
        du = [abs((q - o) @ right) for q in pts]
        corners[nm] = {"outer": pts[int(np.argmax(du))].tolist(), "inner": pts[int(np.argmin(du))].tolist()}
    # which MediaPipe eye is viewer-left: compare u of 33
    l_is_33 = ((X[33] - o) @ right) < 0
    eye_l = {"iris": eL.tolist(), **(corners["l"] if l_is_33 else corners["r"])}
    eye_r = {"iris": eR.tolist(), **(corners["r"] if l_is_33 else corners["l"])}
    for e in (eye_l, eye_r):
        e["width_mm"] = float(np.linalg.norm(np.array(e["outer"]) - np.array(e["inner"])))
    yaw = float(np.degrees(np.arctan2(-nrm[0], -nrm[1])))
    out[who] = {"origin": o.tolist(), "right": right.tolist(), "up": up.tolist(), "normal": nrm.tolist(),
                "interocular_mm": D, "yaw_deg": yaw, "pitch_deg": float(np.degrees(np.arcsin(nrm[2]))),
                "eye_l": eye_l, "eye_r": eye_r, "nose_tip": X[1].tolist() if np.isfinite(X[1]).all() else None,
                "mouth_l": X[61].tolist(), "mouth_r": X[291].tolist(), "lip_top": X[0].tolist(), "lip_up_in": X[13].tolist(),
                "landmarks_hit": int(ok.sum())}
    frames[who] = {"origin": o.tolist(), "right": right.tolist(), "up": up.tolist(), "normal": nrm.tolist(),
                   "interocular_mm": D, "eye_l_3d": eL.tolist(), "eye_r_3d": eR.tolist()}
    print(f"{who}: IOD {D:.2f} mm, yaw {yaw:+.1f}, pitch {out[who]['pitch_deg']:+.1f}, origin {np.round(o, 2)}, "
          f"eye widths {eye_l['width_mm']:.2f} / {eye_r['width_mm']:.2f}, landmarks on mesh {ok.sum()}/{len(P)}")
    d = ImageDraw.Draw(img)
    for k, p in enumerate(P):
        d.point(tuple(p), fill=(255, 0, 0) if k < 468 else (0, 0, 255))
    img.save(H / f"work/frames_{who}.png"); np.save(H / f"work/landmarks_{who}.npy", X)
json.dump(out, open(H / "work/heads.json", "w"), indent=1)
json.dump(frames, open(H / "work/frames.json", "w"), indent=1)
