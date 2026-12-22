from recolour import *

z = np.load(WORK / "figure_a10.npz")
v, f, l = (z[k] for k in ("v", "f", "l"))
look = rv.Look(v, f, l)
eyes = {n: Eye(n, v, f, l, look) for n in EYES}
data = np.load(HERE / "figure_codex.npz")
V, F, L = (data[k] for k in ("v", "f", "l"))
model = rv.Look(V, F, L)
for name, views in (("eye_L", (-10, -20, 28)), ("eye_R", (-28, 0, 12))):
    eye = eyes[name]
    for yaw in views:
        cam = eye_camera(name, yaw)
        lit, ids = render_at(model, cam)
        grey, _ = render_at(model, cam, "grey")
        P, _ = visible_geometry(cam, ids, V, F)
        hit = ids >= 0
        p = eye.cam.project(P[hit])
        d = p[:, 2] - sample(eye.front, p, 0)
        s = sample(eye.rim, p, 20)
        opened = sample(eye.aperture, p, 20)
        depth = np.zeros(ids.shape)
        depth[hit] = d
        m = np.zeros(ids.shape, bool)
        m[hit] = (s < 0) & (opened > 0)
        color = np.zeros((*ids.shape, 3), np.uint8)
        color[..., 0] = np.clip(np.maximum(depth, 0) * 160, 0, 255)
        color[..., 2] = np.clip(np.maximum(-depth, 0) * 160, 0, 255)
        color[..., 1] = 110
        depth_im = np.asarray(grey).copy()
        depth_im[m] = (depth_im[m] * 0.45 + color[m] * 0.55).astype(np.uint8)
        g = grid(grey)
        lit.save(DIAG / f"{name}_{yaw}_second_colour.png")
        g.save(DIAG / f"{name}_{yaw}_second_grid.png")
        grid(Image.fromarray(depth_im)).save(DIAG / f"{name}_{yaw}_second_depth.png")

