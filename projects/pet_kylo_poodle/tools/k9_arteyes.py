"""Eyes from the ART (2D): per eye in the art image: white crescent (L>72, chroma<22), its outer arc (on the convex
hull) and inner arc (the rest); iris circle = RANSAC circle fit to the inner arc; catchlight = bright blob (L>85)
inside the iris.  The model eyeball outline is projected at the fitted art camera (work/artcam.json, global bbox map)
and each eye is shifted (dx, dy) so the crescent's outer arc sits on the eyeball outline (chamfer).
-> work/eyes_art2d.json (used by k3_cut.py), work/art_eyes_fit.png"""
import sys, json, numpy as np
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/tools"); import rv
sys.path.insert(0, r"C:/Users/tejas/Documents/figurines/projects/pet_kylo_poodle/tools"); from k0_lab_fn import lab
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import ConvexHull
cj = json.load(open("work/artcam.json")); A0 = cj["art_bbox"]
art = np.asarray(Image.open("approved/kylo_order_art.png").convert("RGB")).astype(float)
AL = lab(art.reshape(-1, 3)).reshape(art.shape); CH = np.hypot(AL[..., 1], AL[..., 2])
z = np.load("intake/mesh.npz"); V = z["v"].astype(np.float32); F = z["f"].astype(np.int32)
ball = np.load("work/ball.npy"); E = json.load(open("work/eyes.json"))
W = 1600
lk = rv.Look(V, F, np.zeros(len(F), np.int16), ["#202020"])
ids, cam = lk.ids(np.array(cj["c"]), cj["half"], yaw=cj["yaw"], elev=cj["elev"], W=W)
m = ids >= 0; ys, xs = np.nonzero(m)
G = dict(by0=int(ys.min()), bx0=int(xs.min()), sy=(A0[1] - A0[0]) / (ys.max() - ys.min()), sx=(A0[3] - A0[2]) / (xs.max() - xs.min()))
def to_art(P):
    p = cam.project(P); return np.c_[A0[2] + (p[:, 0] - G["bx0"]) * G["sx"], A0[0] + (p[:, 1] - G["by0"]) * G["sy"]]
# mm per art pixel at the eyes
C = V[F].mean(1).astype(float)
def circfit(P, iters=400, tol=0.8, rng=np.random.default_rng(0)):
    best = (0, None)
    for _ in range(iters):
        s = P[rng.choice(len(P), 3, replace=False)]
        A = np.c_[2 * s, np.ones(3)]; b = (s ** 2).sum(1)
        try: x = np.linalg.solve(A, b)
        except np.linalg.LinAlgError: continue
        c = x[:2]; r = np.sqrt(x[2] + c @ c)
        inl = np.abs(np.linalg.norm(P - c, axis=1) - r) < tol
        if inl.sum() > best[0]: best = (inl.sum(), inl)
    Q = P[best[1]]; A = np.c_[2 * Q, np.ones(len(Q))]; x = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)[0]
    return x[:2], float(np.sqrt(x[2] + x[:2] @ x[:2])), int(best[0])
out = {"cam": dict(c=cj["c"], half=cj["half"], yaw=cj["yaw"], elev=cj["elev"], W=W), "map": G, "art_bbox": A0}
vis = Image.fromarray(art.astype(np.uint8)).convert("RGB"); dr = ImageDraw.Draw(vis)
for name, box in (("viewer_left", (160, 190, 250, 280)), ("viewer_right", (280, 230, 375, 315))):
    x0, y0, x1, y1 = box
    Lc = AL[y0:y1, x0:x1, 0]; Cc = CH[y0:y1, x0:x1]
    wh = (Lc > 72) & (Cc < 22); lab_, n = ndimage.label(wh); wh = lab_ == np.bincount(lab_.ravel())[1:].argmax() + 1
    bd = wh & ~ndimage.binary_erosion(wh)
    P = np.c_[np.nonzero(bd)[1], np.nonzero(bd)[0]].astype(float)
    hull = ConvexHull(P); hp = P[hull.vertices]
    # distance of each boundary point to the hull polygon edges
    d = np.full(len(P), 1e9)
    for i in range(len(hp)):
        a, b = hp[i], hp[(i + 1) % len(hp)]; ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    outer = P[d < 1.2]; inner = P[d >= 1.2]
    ic, ir, nin = circfit(inner)
    br = (Lc > 85) & (np.linalg.norm(np.stack(np.meshgrid(np.arange(x1 - x0), np.arange(y1 - y0)), -1) - ic, axis=-1) < ir * 0.95) & ~wh
    bl, nb = ndimage.label(br)
    if nb:
        k = np.bincount(bl.ravel())[1:].argmax() + 1; yy, xx = np.nonzero(bl == k)
        hc = np.array([xx.mean(), yy.mean()]); hr = float(np.sqrt(len(xx) / np.pi))
    else: hc, hr = None, None
    # model eyeball outline in art px
    b = np.where(ball & (np.linalg.norm(C - np.array(E[name]["iris_c"]), axis=1) < 7))[0]
    vb = np.zeros(len(F), bool); vb[np.unique(ids[m])] = True; b = b[vb[b]]
    pa = to_art(C[b])
    grid = np.zeros((art.shape[0], art.shape[1]), bool)
    xi = np.clip(pa[:, 0].round().astype(int), 0, art.shape[1] - 1); yi = np.clip(pa[:, 1].round().astype(int), 0, art.shape[0] - 1)
    grid[yi, xi] = True; grid = ndimage.binary_fill_holes(ndimage.binary_closing(grid, iterations=2))
    edge = grid & ~ndimage.binary_erosion(grid); dt = ndimage.distance_transform_edt(~edge)
    og = outer + [x0, y0]
    best = (1e9, 0, 0)
    for dx in np.arange(-10, 10.1, 0.5):
        for dy in np.arange(-10, 10.1, 0.5):
            q = og - [dx, dy]; qi = np.clip(q.round().astype(int), 0, [art.shape[1] - 1, art.shape[0] - 1])
            sc = dt[qi[:, 1], qi[:, 0]].mean()
            if sc < best[0]: best = (sc, dx, dy)
    # mm per art px: eyeball size in mm vs px
    mm_px = np.sqrt(E[name]["ball_mm2"] / max(grid.sum(), 1))
    icg = ic + [x0, y0]; hcg = None if hc is None else hc + [x0, y0]
    out[name] = dict(iris_c_art=icg.tolist(), iris_r_art=ir, catch_c_art=None if hcg is None else hcg.tolist(), catch_r_art=hr,
                     shift=[best[1], best[2]], chamfer_px=best[0], inner_inliers=nin, mm_per_px=float(mm_px))
    print(name, "iris r %.1f px (%.2f mm), catchlight r %s px, shift (%.1f, %.1f) px, outer-arc fit %.2f px, inliers %d"
          % (ir, ir * mm_px, None if hr is None else round(hr, 1), best[1], best[2], best[0], nin))
    dr.ellipse([icg[0] - ir, icg[1] - ir, icg[0] + ir, icg[1] + ir], outline=(0, 255, 0))
    if hcg is not None: dr.ellipse([hcg[0] - hr, hcg[1] - hr, hcg[0] + hr, hcg[1] + hr], outline=(255, 0, 255))
    for p in og: dr.point(tuple(p), fill=(0, 120, 255))
    ey, ex = np.nonzero(edge)
    for x, y in zip(ex + best[1], ey + best[2]): dr.point((x, y), fill=(255, 0, 0))
json.dump(out, open("work/eyes_art2d.json", "w"), indent=1)
vis.crop((150, 180, 390, 330)).resize((960, 600), Image.NEAREST).save("work/art_eyes_fit.png"); print("ok")
