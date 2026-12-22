"""color_r1b: her torso unrolled.  Rays from her body axis (per-height centre of the torso cross-section) outward,
first hit = the torso layer (arms, folds' undersides and jewellery standing off are never the first hit from inside).
chart(V, F, sel, z0, z1, dz, dth) -> dict(ids (H, W) face ids or -1, r, th (W,), z (H,), axis (H, 2))
Image row 0 = top (z1); column 0 = theta -180 deg (theta measured from +x toward +y: 90 = straight back, -90 = front)."""
import numpy as np


def axis_of(V, F, sel, zs, box):
    c = V[F[sel]].mean(1)
    x0, x1, y0, y1 = box
    m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1)
    c = c[m]
    out = np.zeros((len(zs), 2))
    for i, z in enumerate(zs):
        s = np.abs(c[:, 2] - z) < 1.5
        out[i] = np.median(c[s, :2], 0) if s.sum() > 20 else np.nan
    for k in range(2):
        g = np.isfinite(out[:, k]); out[:, k] = np.interp(zs, zs[g], out[g, k])
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(out, 8, axis=0, mode="nearest")


def chart(V, F, sel, z0=100.0, z1=165.0, dz=0.12, dth=0.4, box=(2, 34, -14, 14), axis=(18.0, -1.0)):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    idx = np.flatnonzero(sel)
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, np.asarray(V, np.float32)[np.asarray(F)[idx]])
    zs = np.arange(z1, z0, -dz)
    th = np.radians(np.arange(-180, 180, dth))
    ax = np.tile(np.asarray(axis, float), (len(zs), 1)) if axis is not None else axis_of(V, F, sel, zs, box)
    gz, gt = np.meshgrid(np.arange(len(zs)), np.arange(len(th)), indexing="ij")
    org = np.stack([ax[gz, 0], ax[gz, 1], zs[gz]], -1).reshape(-1, 3)
    d = np.stack([np.cos(th[gt]), np.sin(th[gt]), np.zeros_like(gt, float)], -1).reshape(-1, 3)
    res = sc.run(org.astype(np.float32), d.astype(np.float32), output=1)
    hit = res["geomID"] >= 0
    ids = np.where(hit, idx[np.clip(res["primID"], 0, None)], -1).reshape(len(zs), len(th))
    r = np.where(hit, res["tfar"], np.nan).reshape(len(zs), len(th))
    return dict(ids=ids, r=r, th=np.degrees(th), z=zs, axis=ax)
