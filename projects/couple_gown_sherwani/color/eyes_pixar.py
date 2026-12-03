"""Couple gown + sherwani (copied from family_70th color/eyes_pixar.py): PIXAR printed eyes (owner reference prints: projects/style_reference/pixar_printed_owner_*), as a
front-camera design map for scripts/decal_refine.py.  Adapted from Codex-figurine
claude works/family-00025-r5/tools/eye_maps.py (that one is the SEMI-REALISTIC recipe: no dot).

Per eye window:
  opening  texture chroma < CH (sclera, iris and lashes are grey; skin is orange), largest piece near the centre,
           holes filled, smoothed 0.12 mm -> WHITE
  iris     round BLACK disc, r = IRIS x opening height, centred at the dark-pixel centroid across (gaze) and the
           opening's middle up-down, clipped by the opening (so it touches both lids)
  dot      WHITE catchlight, upper right of the iris, r = DOT x iris r (same side on both eyes)
  lash     BLACK band LASH mm outside the upper rim
  margin   SKIN ring 0.5 mm round the rest (clears black rags from the graph cut)
  frame    glasses (black or light-blue faces > 1 mm in front of the eye surface) are locked, never repainted.
out: views/eye_cls.npy (class map, -1 = no decision), views/eye_ids_printable.npy, views/eye_lock_printable.npy,
     views/eye_args.txt (--cam / --win for decal_refine), ../renders/eye_design.png (texture | design per eye)
usage: python eyes_pixar.py
"""
import sys
from pathlib import Path

import numpy as np
import moderngl as gl
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.append(str(ROOT / "scripts"))      # job modules first: scripts/ has a face_design.py too (2026-12-02)
from colorspace import srgb_to_lab  # noqa: E402

X0, X1, Z0, Z1, PPM = -27.0, 50.0, 96.0, 130.0, 40.0
W, HH = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
CH, IRIS, DOT = 17, 0.52, 0.30
GLASSES = ()
SKIN, BLACK, WHITE, LBLUE = 0, 1, 2, 3
# name, centre (x, z) mm, half size (x, z) mm, lash mm   -- read off renders/eyegrid_*.png
MIRROR = {"groom_R": ("groom_L", "left", False), "bride_L": ("bride_R", "right", True)}   # (twin, kept edge, scale to own width)   # groom_R's upper-outer corner is lost in lash shadow (texture), its twin is clean
EYES = [("bride_R", (-13.6, 108.6), (5.6, 4.4), 0.5), ("bride_L", (0.2, 106.6), (4.8, 4.4), 0.5),
        ("groom_L", (36.9, 119.9), (5.0, 3.6), 0.45), ("groom_R", (22.9, 117.9), (4.6, 3.6), 0.45)]   # faces_grid.png


def id_map(V, F, sel, ctx):
    """front-most face index per pixel (camera looks along +y), -1 = background."""
    prog = ctx.program(vertex_shader="""#version 330
uniform vec4 box; in vec3 pos; in float fid; flat out int id;
void main(){gl_Position=vec4(2.*(pos.x-box.x)/(box.y-box.x)-1., 2.*(pos.z-box.z)/(box.w-box.z)-1., (pos.y+200.)/400., 1); id=int(fid);}""",
                       fragment_shader="""#version 330
flat in int id; out vec4 o; void main(){o=vec4(float(id&255),float((id>>8)&255),float((id>>16)&255),255.)/255.;}""")
    idx = np.flatnonzero(sel)
    pos = V[F[idx]].reshape(-1, 3).astype("f4")
    fid = np.repeat(np.arange(len(idx)) + 1, 3).astype("f4")
    vao = ctx.vertex_array(prog, [(ctx.buffer(pos.tobytes()), "3f", "pos"), (ctx.buffer(fid.tobytes()), "1f", "fid")])
    fb = ctx.simple_framebuffer((W, HH)); fb.use(); ctx.enable(gl.DEPTH_TEST); fb.clear(0, 0, 0, 0, depth=1)
    prog["box"].value = (X0, X1, Z0, Z1); vao.render()
    a = np.frombuffer(fb.read(), "u1").reshape(HH, W, 3)[::-1].astype(np.int64); fb.release()
    j = a[..., 0] + 256 * a[..., 1] + 65536 * a[..., 2] - 1
    return np.where(j >= 0, idx[np.clip(j, 0, len(idx) - 1)], -1)


def context():
    try:
        return gl.create_standalone_context(backend="egl")
    except Exception:
        return gl.create_standalone_context()


def near(c):
    return (c[:, 0] > X0 - 1) & (c[:, 0] < X1 + 1) & (c[:, 2] > Z0 - 1) & (c[:, 2] < Z1 + 1)


if __name__ == "__main__":
    z = np.load(H / "printable.npz"); V, F = z["v"], z["f"].astype(np.int64)
    c = V[F].mean(1)
    lab = np.load(H / "labels.npy").astype(int)
    t = np.asarray(srgb_to_lab(z["rgb"].astype(float) / 255.0)); Ls = t[:, 0]; ch = np.hypot(t[:, 1], t[:, 2])
    ctx = context()
    J = id_map(V, F, near(c), ctx)
    cls = np.full((HH, W), -1, np.int64); lock = np.zeros(len(F), bool); wins, dbg = [], []
    opened = {}                                  # name -> global pixel rows, cols of the opening
    gaze = {}
    for name, (ex, ez), (hx, hz), LASH in EYES:
        hx, hz = hx + 1.2, hz + 1.2                  # room for the lash line and the skin margin
        r0, r1 = int((Z1 - (ez + hz)) * PPM), int((Z1 - (ez - hz)) * PPM)
        c0, c1 = int((ex - hx - X0) * PPM), int((ex + hx - X0) * PPM)
        Jw = J[r0:r1, c0:c1]; ok = Jw >= 0; f_ = np.maximum(Jw, 0)
        wf = f_[ok][lab[f_[ok]] == WHITE]
        ey = np.median(c[wf, 1]) if len(wf) > 20 else np.percentile(c[f_[ok], 1], 85)   # eye-white depth
        # glasses frames sit 2-5 mm in front of the eye whites; the bulging irises stay within ~1 mm of them
        frame = np.zeros_like(ok)                            # no glasses on this couple
        lock[np.unique(Jw[frame])] = True
        L2 = np.where(ok, Ls[f_], 100); C2 = np.where(ok, ch[f_], 50)
        sclera = (C2 < CH) & (L2 > 52)
        brown = (L2 > 12) & (L2 < 58) & (C2 >= 8) & (C2 < 32)          # iris: brown, less chroma than skin (C 38-50)
        eye = ok & ~frame & (sclera | brown)                            # lashes (black, C < 8) stay out
        eye = ndi.binary_fill_holes(ndi.binary_closing(eye, iterations=int(0.35 * PPM)))   # pupil filled in
        eye = ndi.binary_opening(eye, iterations=5)
        cc, k = ndi.label(eye)
        if k == 0:
            print(name, "NO OPENING FOUND"); continue
        hh, ww = eye.shape; sizes = ndi.sum(eye, cc, range(1, k + 1))
        best = max(range(1, k + 1), key=lambda i: sizes[i - 1] / (1 + np.hypot(
            *(np.array(ndi.center_of_mass(eye, cc, i)) - (hh / 2, ww / 2))) / 15))
        op = ndi.gaussian_filter(ndi.binary_fill_holes(cc == best).astype(float), 0.25 * PPM) > 0.5   # smooth almond
        op = ndi.binary_erosion(op, iterations=int(0.12 * PPM)) & ~frame   # drop the painted dark rim
        # Pixar eye = one clean convex almond (owner 2026-12-01: torn whites read as leaks)
        from skimage.morphology import convex_hull_image
        op = convex_hull_image(op)
        op = (ndi.gaussian_filter(op.astype(float), 0.2 * PPM) > 0.5) & ~frame
        if name in MIRROR and MIRROR[name][0] in opened:   # mirror twin: shape from the other eye, placed by this
            twin, edge, scale = MIRROR[name]               # eye's reliable bottom and kept (outer) edge
            gr, gc = opened[twin]
            rr, cc_ = np.nonzero(op)
            mc = 2 * gc.mean() - gc
            if scale:                                      # turned head: the far eye reads narrower from the front
                mc = mc.min() + (mc - mc.min()) * (cc_.max() - cc_.min()) / max(mc.max() - mc.min(), 1)
            mr = gr - gr.max() + (r0 + rr.max())
            mc = (mc - mc.min() + (c0 + cc_.min())) if edge == "left" else (mc - mc.max() + (c0 + cc_.max()))
            op = np.zeros_like(op)
            ir, ic = np.round(mr).astype(int) - r0, np.round(mc).astype(int) - c0
            k_ = (ir >= 0) & (ir < op.shape[0]) & (ic >= 0) & (ic < op.shape[1])
            op[ir[k_], ic[k_]] = True
            op = ndi.binary_closing(op, iterations=2)
            print(f"{name}: shape mirrored from {twin}")
        _r, _c = np.nonzero(op); opened[name] = (_r + r0, _c + c0)
        rows = np.where(op.any(1))[0]; cols = np.where(op.any(0))[0]
        oh = (rows.max() - rows.min()) / PPM; ow = (cols.max() - cols.min()) / PPM
        dark = op & (L2 < 40)
        _, ix = ndi.center_of_mass(dark) if dark.sum() > 30 else ndi.center_of_mass(op)
        if name in MIRROR and MIRROR[name][0] in gaze:     # parallel gaze: same relative iris place as the twin
            ix = cols.min() + gaze[MIRROR[name][0]] * (cols.max() - cols.min())
        gaze[name] = (ix - cols.min()) / max(cols.max() - cols.min(), 1)
        colmask = op[:, int(round(ix))]
        iy = np.mean(np.where(colmask)[0]) if colmask.any() else ndi.center_of_mass(op)[0]
        yy, xx = np.mgrid[0:hh, 0:ww]; r = IRIS * oh * PPM
        iris = op & ((yy - iy) ** 2 + (xx - ix) ** 2 < r * r)
        dx, dy = ix + 0.42 * r, iy - 0.42 * r
        dot = (yy - dy) ** 2 + (xx - dx) ** 2 < (DOT * r) ** 2
        dist = ndi.distance_transform_edt(~op) / PPM
        mid = np.array([np.mean(np.where(op[:, x])[0]) if op[:, x].any() else -1 for x in range(ww)])
        upper = (mid[None, :] >= 0) & (yy < mid[None, :])
        lash = ~op & (dist < LASH) & upper & ~frame
        lash = ndi.binary_opening(ndi.binary_closing(lash, iterations=3), iterations=2)   # one clean band
        margin = ~op & ~lash & (dist < 0.5) & ~frame
        w = np.full((hh, ww), -1); w[margin] = SKIN; w[op] = WHITE; w[iris] = BLACK; w[dot & iris] = WHITE; w[lash] = BLACK
        blk = cls[r0:r1, c0:c1]; blk[w >= 0] = w[w >= 0]
        wins.append((ex - hx, ex + hx, ez - hz, ez + hz))
        print(f"{name:10s} opening {ow:.2f} x {oh:.2f} mm, iris r {IRIS * oh:.2f} mm at "
              f"({X0 + (c0 + ix) / PPM:.2f}, {Z1 - (r0 + iy) / PPM:.2f}), dot r {DOT * IRIS * oh:.2f} mm, "
              f"frame faces locked {int(frame.sum() > 0)}")
        pal = np.array([[222, 164, 133], [20, 20, 24], [245, 245, 245]], "u1")
        img = z["rgb"][f_].astype("u1").copy(); img[~ok] = 230
        des = img.copy(); des[w >= 0] = pal[w[w >= 0]]; des[frame] = [60, 140, 220]
        big = lambda a: np.kron(a, np.ones((3, 3, 1), "u1"))
        dbg.append(np.hstack([big(img), np.full((hh * 3, 12, 3), 255, "u1"), big(des)]))
    (H / "views").mkdir(exist_ok=True)
    np.save(H / "views" / "eye_cls.npy", cls)
    np.save(H / "views" / "eye_ids_printable.npy", J)
    np.save(H / "views" / "eye_lock_printable.npy", lock)
    args = f"--cam {X0:g} {Z1:g} {PPM:g} " + " ".join("--win %.2f %.2f %.2f %.2f" % w_ for w_ in wins)
    (H / "views" / "eye_args.txt").write_text(args)
    mh = max(d.shape[0] for d in dbg); mw = max(d.shape[1] for d in dbg)
    pad = [np.pad(d, ((0, mh - d.shape[0] + 12), (0, mw - d.shape[1]), (0, 0)), constant_values=255) for d in dbg]
    rows_ = [np.hstack(pad[i:i + 2]) for i in range(0, len(pad), 2)]
    Image.fromarray(np.vstack(rows_)).save(H.parent / "renders" / "eye_design.png")
    print(args)
