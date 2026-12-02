"""Tiny embree ray-cast renderer for close-ups: orthographic view of a labelled mesh, Lambert shaded."""
import numpy as np


def scene_of(V, F):
    import embreex.rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    s = rtcs.EmbreeScene()
    TriangleMesh(s, np.asarray(V, np.float32)[np.asarray(F)])
    return s


def basis(view):
    d = np.asarray(view, float); d /= np.linalg.norm(d)
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([0, 1.0, 0])
    r = np.cross(d, up); r /= np.linalg.norm(r)
    u = np.cross(r, d)
    return d, r, u


def render(V, F, L, hexes, view, centre, half_w, half_h, px=0.05, scene=None, highlight=None):
    """view: direction the camera LOOKS along. Returns (rgb uint8 HxWx3, prim ids, depth)."""
    scene = scene or scene_of(V, F)
    d, r, u = basis(view)
    W = int(round(2 * half_w / px)); H = int(round(2 * half_h / px))
    xs = (np.arange(W) + 0.5) * px - half_w
    ys = half_h - (np.arange(H) + 0.5) * px
    gx, gy = np.meshgrid(xs, ys)
    org = np.asarray(centre, float)[None] + gx.reshape(-1, 1) * r + gy.reshape(-1, 1) * u - d * 300
    dirs = np.repeat(d[None], len(org), 0)
    res = scene.run(org.astype(np.float32), dirs.astype(np.float32), output=1)
    prim = res["primID"].astype(np.int64); hit = res["geomID"] >= 0
    pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], float)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).astype(float)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    img = np.full((len(org), 3), 235.0)
    p = prim[hit]
    shade = 0.35 + 0.65 * np.clip(-(n[p] @ d), 0, 1)
    col = pal[L[p]].copy()
    if highlight is not None:
        hl = highlight[p]
        col[hl] = col[hl] * 0.3 + np.array([255, 60, 30]) * 0.7
    img[hit] = col * shade[:, None]
    depth = np.where(hit, res["tfar"], np.inf)
    return img.reshape(H, W, 3).clip(0, 255).astype(np.uint8), np.where(hit, prim, -1).reshape(H, W), depth.reshape(H, W)
