"""selftest_quick_render.py mesh.npz [...] --pal ... : is quick_render.py right?  1 every pixel's filament against an independent CPU ray tracer (Embree) from the same camera, front / right / back / left;
2 a lit white, skin and black patch against the filament colour; 3 the same picture twice gives the same pixels."""
import argparse, math, sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).parent)]
import numpy as np, quick_render as Q, embreex.rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
a = argparse.ArgumentParser(); a.add_argument("mesh", nargs="+"); a.add_argument("--pal", required=True); a = a.parse_args(); pal = Q.palette(a.pal); V, F, L = Q.load(a.mesh); W, H = 640, 800; bad = 0
S = Q.Studio(V, F, L, pal, -1); sc = rs.EmbreeScene(); X = (V - S.c).astype(np.float32); TriangleMesh(sc, X, F.astype(np.int32)); C = np.array([[int(h.strip("# ")[i:i + 2], 16) for i in (0, 2, 4)] for h in pal], float)
for y in (0, 90, 180, -90):
    im = S.shot(y, None, W, H, flat=True, ss=1); lab = np.asarray(im).astype(int)[..., 0]; t, tg = S.last; e = math.radians(7); d = np.array([0, math.cos(e), -math.sin(e)]); u = np.cross([1., 0, 0], d); eye = tg - d * 1400
    px, py = np.meshgrid((np.arange(W) + .5 - W / 2) / (H / 2) * t, (H / 2 - np.arange(H) - .5) / (H / 2) * t); r = d + px[..., None] * np.array([1., 0, 0]) + py[..., None] * u; r /= np.linalg.norm(r, axis=-1, keepdims=True); c, s = math.cos(math.radians(y)), math.sin(math.radians(y)); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    o = np.tile((eye @ R).astype(np.float32), (W * H, 1)); h = sc.run(o, (r.reshape(-1, 3) @ R).astype(np.float32)); g = np.where(h >= 0, L[np.clip(h, 0, None)] + 1, 0).reshape(H, W); w = np.where(lab >= 99, 0, lab); ok = g == w
    import scipy.ndimage as ndi; edge = ndi.maximum_filter(g, 3) != ndi.minimum_filter(g, 3); inn = (~ok & ~edge).sum(); bad += inn; print(f"yaw {y:4}: {ok.mean()*100:.3f} % of pixels equal, wrong away from a colour edge: {inn} of {(g>0).sum()} figure pixels")
A = np.asarray(S.shot(0, None, W, H)).astype(int); B = np.asarray(S.shot(0, None, W, H)).astype(int); print("same picture twice, max difference", np.abs(A - B).max()); lab = np.asarray(S.shot(0, None, W, H, flat=True, ss=1)).astype(int)[..., 0]
for i in range(len(pal)):
    m = lab == i + 1
    if m.sum() > 200: p = A[m]; k = np.argsort(p.sum(1)); print(f"filament {pal[i]}: brightest 10 % of its pixels average", p[k[int(len(k) * .85):int(len(k) * .95)]].mean(0).round().astype(int), "target", C[i].astype(int))
print("PASS" if bad == 0 else f"CHECK {bad}")
