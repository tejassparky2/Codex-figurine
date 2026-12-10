"""A17z: silhouette IoU of our moon + ball against the art's (traced mask, a17y_art_mask.npz, + the traced ball disc).
Both masks go to the STICK frame (u across, v up the axis, mm, origin = bottom contact, D = 4.5 mm = art 23.4 px); only
v > 1.0 mm counts (the neck/flare and ribbon below are not the moon). Ours = staff faces of kind moon(16) + orb(17) from an
id render. Writes renders/a17z_moon_overlay.png (green = both, red = art only, blue = ours only) + a17z_iou.json."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
T = json.load(open("a17w_moon_trace.json")); OL = json.load(open("a17w_moon_outline.json")); A = np.load("a17y_art_mask.npz")
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"]); MB = 70.9; Dmm = 4.5
k = 7 / 30; ad = np.array([k, 1.0]); ad /= np.linalg.norm(ad); up = -ad; left = np.array([-1.0, k]); left /= np.linalg.norm(left)
J = np.array(T["contact_px"]); Dpx = T["D_px"]; S = 0.1                                  # grid 0.1 mm
gu, gv = np.meshgrid(np.arange(-16, 18, S), np.arange(1.0, 32, S))
P = J + np.outer(gu.ravel() * Dpx / Dmm, left) + np.outer(gv.ravel() * Dpx / Dmm, up)  # art px of each grid cell
xi = np.round(P[:, 0] - int(A["x0"])).astype(int); yi = np.round(P[:, 1] - int(A["y0"])).astype(int); H_, W_ = A["moon"].shape
ok = (xi >= 0) & (yi >= 0) & (xi < W_) & (yi < H_)
art = np.zeros(len(P), bool); art[ok] = A["moon"][yi[ok], xi[ok]]
bu, bv = OL["ball_uv_mm"]; art |= (gu.ravel() - bu) ** 2 + (gv.ravel() - bv) ** 2 < OL["ball_r_mm"] ** 2
art = art.reshape(gu.shape)
z = np.load("staff_a17z.npz"); K = z["kind"]
lk = rv.Look(z["v"], z["f"], np.where(np.isin(K, [16, 17]), 3, 5).astype(np.int16))
res = {}; tiles = []
Jw = m + d * MB
for yaw in (-1.5, 0.0, -20.0):
    W = 900; half = 22.0
    ids, cam = lk.ids(m + d * (MB + 14), half, yaw, 0, W)
    ids = np.asarray(ids); fid = ids.ravel().astype(np.int64)
    ours_img = np.zeros(fid.shape, bool); v_ = (fid >= 0) & (fid < len(K)); ours_img[v_] = np.isin(K[fid[v_]], [16, 17]); ours_img = ours_img.reshape(ids.shape[:2])
    eye, fw, s, u = (np.array(x, float) for x in (cam.eye, cam.f, cam.s, cam.u)); Hh = ids.shape[0]; f_ = (Hh / 2) / np.tan(cam.fov / 2)
    # world point of each grid cell: stick frame in the camera's view of the moon plane -> project the 3D points
    EL3 = s - d * (s @ d); EL3 /= np.linalg.norm(EL3); EL3 = -EL3                     # viewer's left, across the axis
    Q = Jw + np.outer(gu.ravel(), EL3) + np.outer(gv.ravel(), d)
    rel = Q - eye; zc = rel @ fw; px = W / 2 + f_ * (rel @ s) / zc; py = Hh / 2 - f_ * (rel @ u) / zc
    pi_, pj_ = np.round(px).astype(int), np.round(py).astype(int); ok2 = (pi_ >= 0) & (pj_ >= 0) & (pi_ < W) & (pj_ < Hh)
    ours = np.zeros(len(Q), bool); ours[ok2] = ours_img[pj_[ok2], pi_[ok2]]; ours = ours.reshape(gu.shape)
    iou = (ours & art).sum() / (ours | art).sum(); res["yaw %.1f" % yaw] = float(iou)
    im = np.full(gu.shape + (3,), 255, np.uint8); im[art & ours] = (60, 170, 60); im[art & ~ours] = (220, 40, 40); im[ours & ~art] = (40, 90, 230)
    tiles.append(rv.label(Image.fromarray(im[::-1, ::-1]).resize((340 * 2, int(340 * 2 * gu.shape[0] / gu.shape[1]))), "yaw %.1f IoU %.3f" % (yaw, iou)))
rv.grid(tiles, 3).save("renders/a17z_moon_overlay.png"); json.dump(res, open("a17z_iou.json", "w")); print(res)
