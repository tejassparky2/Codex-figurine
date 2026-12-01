#!/usr/bin/env python3
"""Prototype: colour labels from the APPROVED ART onto the mesh (front view).

    python scripts/art_transfer.py printable.npz approved.png out_dir \
        --palette "#E6BAA8,#0E0E10,#F1ECE1,#17254F" [--ref labels.npy] [--map 3=1,7=2]

Why (research report 2026-11-30, item 6): the customer signs the art, and
Tripo copied that art when it built the mesh, so the art is the colour truth;
the texture is only evidence (it carries baked shadows and bleed).  Every job
so far re-measured millimetre boxes by hand instead of using the art.

Steps (all on the front view; hidden faces are left to the graph cut):
  1. Orthographic front triangle-ID map of the mesh (Z up, front faces -Y),
     depth-tested, so nothing paints through to hidden surfaces.
  2. Figure mask in the art (difference from the border background colour).
  3. Align art -> render: x/y scale and shift that maximise silhouette IoU
     (the art is a perspective image; the mesh is orthographic).
  4. Art colours -> finish slots: k-means clusters inside the mask, each mapped
     to the nearest palette colour in Lab (lightness at half weight, because
     the art is shaded); --map CLUSTER=SLOT overrides (printed list).
  5. Per visible face: the majority slot over its pixels and that slot's share
     (confidence).  Writes labels (-1 = not seen), confidence, and a sheet:
     art | aligned art labels | mesh reference labels | disagreement.
With --ref (e.g. the delivered labels), reports area-weighted agreement on the
faces the front camera sees, per slot.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.cluster.vq import kmeans2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402


def srgb_to_lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], -1)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def render_ids(V, F, ppm):
    """Front orthographic triangle-ID map (-1 = background).  Camera at -Y."""
    import moderngl as gl
    x0, x1 = V[:, 0].min(), V[:, 0].max()
    z0, z1 = V[:, 2].min(), V[:, 2].max()
    y0, y1 = V[:, 1].min(), V[:, 1].max()
    W, H = int(np.ceil((x1 - x0) * ppm)) + 2, int(np.ceil((z1 - z0) * ppm)) + 2
    try:
        ctx = gl.create_standalone_context(backend="egl")
    except Exception:
        ctx = gl.create_standalone_context()
    fbo = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4)],
                          depth_attachment=ctx.depth_renderbuffer((W, H)))
    fbo.use()
    ctx.enable(gl.DEPTH_TEST)
    prog = ctx.program(vertex_shader="""#version 330
uniform vec4 box; uniform vec2 dep; in vec3 pos; flat out int id;
void main(){
  float X = (pos.x - box.x) / box.y * 2.0 - 1.0;
  float Y = (pos.z - box.z) / box.w * 2.0 - 1.0;
  float D = (pos.y - dep.x) / dep.y * 2.0 - 1.0;
  gl_Position = vec4(X, Y, D, 1.0); id = gl_VertexID / 3 + 1; }""",
                       fragment_shader="""#version 330
flat in int id; out vec4 col;
void main(){ col = vec4(float(id & 255), float((id >> 8) & 255), float((id >> 16) & 255), 255.0) / 255.0; }""")
    prog["box"].value = (x0 - 1 / ppm, (W) / ppm, z0 - 1 / ppm, (H) / ppm)
    prog["dep"].value = (y0 - 1.0, (y1 - y0) + 2.0)
    vao = ctx.vertex_array(prog, [(ctx.buffer(V[F].astype("f4").tobytes()), "3f", "pos")])
    fbo.clear(0, 0, 0, 0, depth=1.0)
    vao.render()
    px = np.frombuffer(fbo.read(components=4), np.uint8).reshape(H, W, 4)[::-1]
    ids = px[..., 0].astype(np.int64) | (px[..., 1].astype(np.int64) << 8) | (px[..., 2].astype(np.int64) << 16)
    ids -= 1
    cam = {"X0": float(x0 - 1 / ppm), "Z1": float(z0 - 1 / ppm + H / ppm), "PPM": ppm}
    return ids, cam


def art_mask(img):
    border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]]).astype(float)
    bg = np.median(border, 0)
    d = np.linalg.norm(img.astype(float) - bg, axis=-1)
    m = d > 18
    m = ndimage.binary_opening(m, iterations=2)
    lab, n = ndimage.label(m)
    if n > 1:
        # keep every figure (a group's people need not touch: family 70th lost grandpa and slid the art by
        # one person), drop only specks under 2 % of the largest piece
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = 1 + np.flatnonzero(sizes >= 0.02 * sizes.max())
        m = np.isin(lab, keep)
    return ndimage.binary_fill_holes(m)


def fit_alignment(amask, rmask):
    """x/y scale + shift taking render pixels -> art pixels, max IoU."""
    ry, rx = np.nonzero(rmask)
    ay, ax = np.nonzero(amask)
    sx = (ax.max() - ax.min()) / max(rx.max() - rx.min(), 1)
    sy = (ay.max() - ay.min()) / max(ry.max() - ry.min(), 1)
    tx, ty = ax.min() - rx.min() * sx, ay.min() - ry.min() * sy
    H, W = rmask.shape
    gy, gx = np.mgrid[0:H, 0:W]
    sub = (slice(None, None, 2), slice(None, None, 2))
    gx2, gy2, rm2 = gx[sub], gy[sub], rmask[sub]

    def iou(p):
        sx, sy, tx, ty = p
        u = np.round(gx2 * sx + tx).astype(int)
        v = np.round(gy2 * sy + ty).astype(int)
        ok = (u >= 0) & (u < amask.shape[1]) & (v >= 0) & (v < amask.shape[0])
        a = np.zeros_like(rm2)
        a[ok] = amask[v[ok], u[ok]]
        return (a & rm2).sum() / max((a | rm2).sum(), 1)

    p = np.array([sx, sy, tx, ty], float)
    best = iou(p)
    steps = np.array([0.01 * sx, 0.01 * sy, 2.0, 2.0])
    for _ in range(6):
        improved = True
        while improved:
            improved = False
            for i in range(4):
                for sgn in (1, -1):
                    q = p.copy()
                    q[i] += sgn * steps[i]
                    s = iou(q)
                    if s > best:
                        best, p, improved = s, q, True
        steps /= 2
    return p, best


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh", type=Path)
    ap.add_argument("art", type=Path)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--ppm", type=float, default=8.0, help="render px per mm")
    ap.add_argument("--clusters", type=int, default=14)
    ap.add_argument("--map", default="", help="cluster=slot overrides, 0-based")
    ap.add_argument("--ref", type=Path, help="reference labels per face (.npy) to compare")
    ap.add_argument("--texture", type=Path,
                    help="per-face texture RGB (.npy) for optical-flow drift correction")
    ap.add_argument("--max-flow-mm", type=float, default=4.0)
    a = ap.parse_args(argv)
    a.outdir.mkdir(parents=True, exist_ok=True)

    z = np.load(a.mesh)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    pal = [hex_rgb(h) for h in a.palette.split(",")]
    pal_lab = srgb_to_lab(np.array(pal))

    ids, cam = render_ids(V, F, a.ppm)
    rmask = ids >= 0
    img = np.asarray(Image.open(a.art).convert("RGB"))
    amask = art_mask(img)
    p, iou = fit_alignment(amask, rmask)
    print(f"alignment: scale x {p[0]:.4f} y {p[1]:.4f} shift {p[2]:.1f},{p[3]:.1f} px; "
          f"silhouette IoU {iou:.3f}")

    # art colours -> clusters -> slots
    lab_img = srgb_to_lab(img)
    pix = lab_img[amask]
    rng = np.random.default_rng(0)
    sample = pix[rng.choice(len(pix), min(60000, len(pix)), replace=False)]
    cent, _ = kmeans2(sample, a.clusters, seed=0, minit="++")
    d = np.linalg.norm((pix[:, None, :] - cent[None]) * [1, 1, 1], axis=2)
    cl_all = np.full(amask.shape, -1, np.int32)
    cl_all[amask] = d.argmin(1)
    w = np.array([0.5, 1.0, 1.0])
    c2s = np.linalg.norm((cent[:, None, :] - pal_lab[None]) * w, axis=2).argmin(1)
    for kv in filter(None, a.map.split(",")):
        k, s = kv.split("=")
        c2s[int(k)] = int(s)
    share = np.bincount(cl_all[amask], minlength=a.clusters) / amask.sum() * 100
    print("art clusters -> slots (override with --map CLUSTER=SLOT):")
    for k in np.argsort(-share):
        L, A, B = cent[k]
        print(f"  cluster {k:2d}: Lab {L:5.1f} {A:6.1f} {B:6.1f}  {share[k]:5.1f} % -> slot {c2s[k]}"
              f" {a.palette.split(',')[c2s[k]]}")
    slot_img = np.where(cl_all >= 0, c2s[np.maximum(cl_all, 0)], -1)

    # per visible face vote
    H, W = ids.shape
    gy, gx = np.mgrid[0:H, 0:W]
    uf = gx * p[0] + p[2]
    vf = gy * p[1] + p[3]
    if a.texture is not None:
        # Non-rigid refinement: Tripo's texture was baked FROM this art, so a
        # render of the mesh's own texture colours looks like the art, drift
        # and all.  Dense optical flow (DIS) from that render to the affinely
        # aligned art gives a per-pixel correction for the shape drift.
        import cv2
        frgb = np.load(a.texture)
        tex = np.full((H, W, 3), 255, np.uint8)
        tex[rmask] = np.clip(frgb[ids[rmask]], 0, 255).astype(np.uint8)
        a_al = cv2.remap(img, uf.astype(np.float32), vf.astype(np.float32), cv2.INTER_LINEAR,
                         borderValue=(255, 255, 255))
        g1 = cv2.cvtColor(tex, cv2.COLOR_RGB2GRAY)
        g2 = cv2.cvtColor(a_al, cv2.COLOR_RGB2GRAY)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        flow = dis.calc(g1, g2, None)
        # smooth the flow; cap it (drift is millimetres, not centimetres)
        flow = cv2.GaussianBlur(flow, (0, 0), 3)
        cap = a.max_flow_mm * a.ppm
        mag = np.linalg.norm(flow, axis=2, keepdims=True)
        flow = flow * np.minimum(1.0, cap / np.maximum(mag, 1e-9))
        fx, fy = flow[..., 0], flow[..., 1]
        uf = (gx + fx) * p[0] + p[2]
        vf = (gy + fy) * p[1] + p[3]
        print(f"flow refinement: median |flow| {np.median(np.linalg.norm(flow[rmask], axis=1)) / a.ppm:.2f} mm, "
              f"p95 {np.percentile(np.linalg.norm(flow[rmask], axis=1), 95) / a.ppm:.2f} mm")
    u = np.round(uf).astype(int)
    v = np.round(vf).astype(int)
    ok = rmask & (u >= 0) & (u < img.shape[1]) & (v >= 0) & (v < img.shape[0])
    sl = np.full(ids.shape, -1)
    sl[ok] = slot_img[v[ok], u[ok]]
    good = ok & (sl >= 0)
    K = len(pal)
    votes = np.zeros((len(F), K))
    np.add.at(votes, (ids[good], sl[good]), 1)
    tot = votes.sum(1)
    lab = np.where(tot > 0, votes.argmax(1), -1)
    conf = np.where(tot > 0, votes.max(1) / np.maximum(tot, 1), 0)
    # mean art colour (Lab) per visible face: lets a job calibrate its own art -> spool mapping per person
    lab_px = srgb_to_lab(img[v[ok], u[ok]].astype(float))
    acc = np.zeros((len(F), 3)); cnt = np.zeros(len(F))
    np.add.at(acc, ids[ok], lab_px); np.add.at(cnt, ids[ok], 1)
    face_lab = np.where(cnt[:, None] > 0, acc / np.maximum(cnt, 1)[:, None], np.nan)
    np.save(a.outdir / "art_face_lab.npy", face_lab.astype(np.float32))
    np.save(a.outdir / "art_labels.npy", lab.astype(np.int16))
    np.save(a.outdir / "art_conf.npy", conf.astype(np.float32))
    (a.outdir / "art_cam.json").write_text(json.dumps({**cam, "align": p.tolist(), "iou": iou}))
    seen = tot > 0
    _, area = meshops.face_normals_areas(V, F)
    print(f"faces seen from the front: {seen.sum():,} ({area[seen].sum():.0f} mm2); "
          f"confident (share >= 0.8): {(conf >= 0.8).sum():,}")

    palc = np.array(pal, np.uint8)
    sheet = [np.where(rmask[..., None], 0, 255).astype(np.uint8)]
    a_al = np.full((H, W, 3), 255, np.uint8)
    a_al[ok] = img[v[ok], u[ok]]
    sheet = [a_al]
    lab_rgb = np.full((H, W, 3), 255, np.uint8)
    lab_rgb[rmask] = np.where(lab[ids[rmask]][:, None] >= 0, palc[np.maximum(lab[ids[rmask]], 0)], 200)
    sheet.append(lab_rgb)
    rep = {"iou": iou, "faces_seen": int(seen.sum())}
    if a.ref:
        ref = np.load(a.ref).astype(int)
        m = seen & (conf >= 0.0)
        agree = area[m & (lab == ref)].sum() / area[m].sum() * 100
        mc = seen & (conf >= 0.8)
        agree_c = area[mc & (lab == ref)].sum() / max(area[mc].sum(), 1e-9) * 100
        print(f"agreement with --ref on front-visible faces: {agree:.2f} % of area "
              f"({agree_c:.2f} % where art confidence >= 0.8)")
        conf_m = np.zeros((K, K))
        np.add.at(conf_m, (ref[m], lab[m]), area[m])
        print("  area mm2, rows = ref slot, cols = art slot:")
        for i in range(K):
            print("   " + " ".join(f"{conf_m[i, j]:8.0f}" for j in range(K)))
        ref_rgb = np.full((H, W, 3), 255, np.uint8)
        ref_rgb[rmask] = palc[np.clip(ref[ids[rmask]], 0, K - 1)]
        dis = np.full((H, W, 3), 255, np.uint8)
        dmask = rmask.copy()
        dmask[rmask] = (lab[ids[rmask]] != ref[ids[rmask]]) & (lab[ids[rmask]] >= 0)
        dis[rmask] = 170
        dis[dmask] = (255, 0, 160)
        sheet += [ref_rgb, dis]
        rep.update({"agreement_pct": round(float(agree), 2),
                    "agreement_conf08_pct": round(float(agree_c), 2)})
    Image.fromarray(np.hstack(sheet)).save(a.outdir / "art_transfer_sheet.png")
    (a.outdir / "art_transfer_report.json").write_text(json.dumps(rep, indent=2))
    print(f"sheet: {a.outdir / 'art_transfer_sheet.png'}")


if __name__ == "__main__":
    main()
