"""circle_spots.py SCREENSHOT SENT.png MESH.npz --yaw Y --box x0,x1,y0,y1,z0,z1 [--elev 7] : the owner's red circles on a phone screenshot -> places on the model (owner 2026-12-24, scarf lady's face).
SENT.png = our quick_render picture he drew on, same --yaw / --box as its --shot.  The screenshot is laid on it by itself (feature match, scale + shift), the red strokes become circles, the middle of every circle is cast
onto the mesh.  Prints  name:x,y,z:half:yaw,elev  lines for spot_fix.py sheet --at (half = the circle's own size in mm)."""
import argparse, sys, math, numpy as np, cv2; from pathlib import Path; from scipy import ndimage as ndi
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store  # noqa: F401
from quick_render import look
def camera(V, yaw, box, W, H, elev=7, margin=.04):      # the same frame as quick_render --shot: pixel -> ray in model mm
    c = np.r_[(V.min(0) + V.max(0))[:2] / 2, V[:, 2].min()].astype("f4"); a = math.radians(yaw); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); b = np.array(box).reshape(3, 2); Q0 = V[((V >= b[:, 0]) & (V <= b[:, 1])).all(1)]
    P = (Q0[::max(1, len(Q0) // 200000)] - c) @ R.T; e = math.radians(elev); d = np.array([0, math.cos(e), -math.sin(e)]); tgt = (P.min(0) + P.max(0)) / 2; D = 1400.
    for _ in range(3): m = look(tgt - d * D, d); Q = np.c_[P, np.ones(len(P))] @ m.T; x, y = Q[:, 0] / -Q[:, 2], Q[:, 1] / -Q[:, 2]; tgt = tgt + m[0, :3] * (x.min() + x.max()) / 2 * D + m[1, :3] * (y.min() + y.max()) / 2 * D
    t = max(np.ptp(y) / 2, np.ptp(x) / 2 * H / W) * (1 + margin * 2); m = look(tgt - d * D, d); eye = tgt - d * D
    def ray(px, py): r = np.stack([(np.asarray(px) + .5) / W * 2 * t * W / H - t * W / H, t - (np.asarray(py) + .5) / H * 2 * t, -np.ones(len(np.atleast_1d(px)))], -1) @ m[:3, :3]; return (np.broadcast_to(eye, r.shape) @ R) + c, r @ R
    return ray, 2 * t * D / H                             # mm per picture pixel
def place(shot, sent):
    f = cv2.SIFT_create(6000); (k1, d1), (k2, d2) = (f.detectAndCompute(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY), None) for i in (shot, sent)); q = [m for m, n in cv2.BFMatcher().knnMatch(d1, d2, k=2) if m.distance < .7 * n.distance]
    M, ok = cv2.estimateAffinePartial2D(np.float32([k1[m.queryIdx].pt for m in q]), np.float32([k2[m.trainIdx].pt for m in q]), ransacReprojThreshold=3); print(f"picture laid on ours: {int(ok.sum())} matches, scale {np.hypot(M[0, 0], M[0, 1]):.3f}"); return M
def circles(im):
    b, g, r = (im[..., i].astype(int) for i in range(3)); red = (r > 130) & (g < 95) & (b < 95) & (r - g > 80); red = ndi.binary_closing(red, iterations=6); L, n = ndi.label(red, np.ones((3, 3))); out = []
    for i in range(1, n + 1):
        k = L == i
        if k.sum() < 400: continue
        h = cv2.convexHull(np.argwhere(k)[:, ::-1].astype(np.int32))[:, 0]; out.append((h.mean(0) if len(h) < 5 else np.array(cv2.minEnclosingCircle(h)[0]), h))
    return out
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); [ap.add_argument(x) for x in ("shot", "sent", "mesh")]; ap.add_argument("--yaw", type=float, required=True); ap.add_argument("--box", required=True); ap.add_argument("--elev", type=float, default=7); a = ap.parse_args()
    import review_crops as RC; from qa_az import render as RD
    A, B = cv2.imread(a.shot), cv2.imread(a.sent); M = place(A, B); z = np.load(a.mesh); V, F = z["v"].astype(np.float32), z["f"]; ray, mm = camera(V, a.yaw, [float(x) for x in a.box.split(",")], B.shape[1], B.shape[0], a.elev); E = RD.EmbreeIds(V.astype(float), F)
    for j, (c, h) in enumerate(sorted(circles(A), key=lambda q: (q[0][1], q[0][0])), 1):
        poly = h @ M[:, :2].T + M[:, 2]; g = np.zeros(B.shape[:2], np.uint8); cv2.fillPoly(g, [poly.astype(np.int32)], 1); py, px = np.nonzero(g); k = np.random.default_rng(0).choice(len(px), min(1500, len(px)), False); o, d = ray(px[k], py[k]); i, _ = E.cast(o, d); i = np.asarray(i).reshape(-1); ok = i >= 0; T = V[F[i[ok]]].mean(1); p = np.median(T, 0); p = T[np.argmin(np.linalg.norm(T - p, axis=1))]
        print(f"c{j}:{p[0]:.2f},{p[1]:.2f},{p[2]:.2f}:{max(1.5, np.linalg.norm(poly.max(0) - poly.min(0)) / 2 * mm * .8):.1f}:{a.yaw:.0f},{a.elev:.0f}   picture {c.round()}")
