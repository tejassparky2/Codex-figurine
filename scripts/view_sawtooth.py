"""view_sawtooth: colour-edge spikes, notches and flecks AS THE OWNER SEES THEM (close-up views, like Orca zoomed in).

Owner 2026-12-08: "Checker not detecting not smooth and not colored fully properly" (Orca close-ups of the boy's teeth,
the boy's forehead hairline, the dad's eye corners). autocheck counts leaks >= 0.5 mm2 and object_score measures a
wiggle that mixes real shape with zigzag; a 3D edge test (edge_sawtooth.py) also flags crease-traced edges whose
polyline zigzags in DEPTH, which nobody sees. This test works in the image:

  per view (yaw, elev at --ppm px/mm): face-id render -> label image; a disc MODE filter of radius --radius mm gives the
  smooth version of the same colours; pixels that change are spikes (thin colour sticking out), notches (bites) and
  flecks. Occluding contours (silhouettes: the 3D jump between neighbouring pixels > 0.2 mm) are excluded: a step
  there is the clay's outline, not paint. Blobs of changed pixels >= --min-blob mm2 are reported, merged across views
  by 3D position.

usage: view_sawtooth.py model.npz --at x,y,z --half H [--views "0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"] [--ppm 100]
       [--radius 0.2] [--min-blob 0.006] [--marks out.png] [--json out.json] [--name NAME] [--fix out.npz]
Calibrated 2026-12-08 on the football boy's teeth: radius 0.2 / min-blob 0.006 flags 6 spots on the file the owner
circled and 0 after the csmooth fix (radius 0.08 flagged nothing: the spikes are triangle-sized, 0.1-0.2 mm).
--fix relabels the flagged faces to the smoothed colour (labels only, mesh unchanged); re-run the check on its output.
model.npz: v, f, l (per face). Exit 0 PASS, 1 FAIL. yaw/elev as color_r1/rv.py (yaw 0 looks along +y)."""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
from scipy import ndimage
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import model as M
from pipeline.camera import Camera
from pipeline.render import Renderer

HEX = ["#DEA485", "#141416", "#F4F4F4", "#01387B", "#F9A800", "#BB1D11", "#B9B9B9", "#2050E0", "#E020E0", "#20D0D0",
       "#FF8C00"]


def cam_at(p, half, yaw, elev, W, fov_deg=8):
    a = math.radians(yaw); e = math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
    tgt = np.array(p, float); eye = tgt - d * (dist + 80)
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), 2 * math.atan(half / (dist + 80)), W, W,
                  near=max(dist * 0.3, 1), far=dist * 3 + 600)


def disc(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y <= r * r).astype(np.float32)


def check_view(R, C, F, L, at, half, yaw, elev, ppm, radius, min_blob):
    W = int(round(2 * half * ppm))
    with R.ctx:
        ids = np.asarray(R.ids(cam_at(at, half, yaw, elev, W)))
    valid = ids >= 0
    lab = np.where(valid, L[np.clip(ids, 0, None)], -1)
    # silhouettes: neighbouring pixels whose faces do not share a vertex (or background next door) = a jump in depth
    jump = np.zeros(ids.shape, bool)
    for ax in (0, 1):
        a = ids[:-1] if ax == 0 else ids[:, :-1]; b = ids[1:] if ax == 0 else ids[:, 1:]
        j = (a < 0) ^ (b < 0)
        m = (a >= 0) & (b >= 0) & (a != b)
        fa, fb = F[a[m]], F[b[m]]
        share = (fa[:, :, None] == fb[:, None, :]).any((1, 2))
        jj = np.zeros(a.shape, bool); jj[m] = ~share; j |= jj
        if ax == 0:
            jump[:-1] |= j; jump[1:] |= j
        else:
            jump[:, :-1] |= j; jump[:, 1:] |= j
    r = max(1, int(round(radius * ppm)))
    sil = ndimage.binary_dilation(jump, iterations=r + 1)
    k = disc(r)
    labs = [x for x in np.unique(lab) if x >= 0]
    score = np.stack([ndimage.convolve((lab == x).astype(np.float32), k, mode="nearest") for x in labs])
    sm = np.array(labs)[score.argmax(0)]
    flip = valid & ~sil & (lab != sm)
    blobs, n = ndimage.label(flip)
    out = []
    if n:
        cnt = np.bincount(blobs.ravel(), minlength=n + 1)
        for b in np.flatnonzero(cnt >= min_blob * ppm * ppm):
            if b == 0:
                continue
            yy, xx = np.nonzero(blobs == b)
            f = ids[yy, xx]; frm = int(np.bincount(lab[yy, xx]).argmax()); to = int(np.bincount(sm[yy, xx]).argmax())
            out.append(dict(at=np.round(C[f].mean(0), 3).tolist(), mm2=round(cnt[b] / ppm ** 2, 4), view=[yaw, elev],
                            px=[int(xx.mean()), int(yy.mean())], kind=f"{frm}->{to}"))
    votes = {}
    if n:
        keep = np.isin(blobs, [b for b in np.flatnonzero(cnt >= min_blob * ppm * ppm) if b])
        f_all = ids[valid]; tot = np.bincount(f_all, minlength=len(L))
        fk = ids[keep]; tk = sm[keep]
        for f, t in zip(fk, tk):
            votes.setdefault(int(f), []).append(int(t))
        votes = {f: np.bincount(v).argmax() for f, v in votes.items() if len(v) >= 0.5 * tot[f]}
    return out, lab, sm, flip, sil, votes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("--at", required=True); ap.add_argument("--half", type=float, required=True)
    ap.add_argument("--views", default="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35")
    ap.add_argument("--ppm", type=float, default=100); ap.add_argument("--radius", type=float, default=0.2)
    ap.add_argument("--min-blob", type=float, default=0.006); ap.add_argument("--marks", default=None)
    ap.add_argument("--json", default=None); ap.add_argument("--name", default="zone")
    ap.add_argument("--fix", default=None, help="write the model with every flagged face set to its smoothed label (per "
                    "view, in order; then re-check this output)")
    g = ap.parse_args()
    z = np.load(g.model); V = z["v"].astype(np.float32); F = z["f"].astype(np.int32); L = z["l"].astype(np.int64)
    C = V[F].mean(1)
    R = Renderer(M.Model(V, F, L.astype(np.int16), HEX), HEX)
    at = np.array(list(map(float, g.at.split(","))))
    spots, tiles, fixed_faces = [], [], {}
    for v in g.views.split(";"):
        yaw, elev = map(float, v.split(","))
        out, lab, sm, flip, sil, votes = check_view(R, C, F, L, at, g.half, yaw, elev, g.ppm, g.radius, g.min_blob)
        if g.fix and votes:
            fx = np.array(list(votes)); L[fx] = np.array(list(votes.values())); fixed_faces.update(votes)
            R = Renderer(M.Model(V, F, L.astype(np.int16), HEX), HEX)
        for s in out:
            if not any(np.linalg.norm(np.array(s["at"]) - np.array(t["at"])) < 0.2 for t in spots):
                spots.append(s)
        if g.marks:
            from PIL import Image, ImageDraw
            pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in HEX], np.uint8)
            img = np.where((lab >= 0)[..., None], pal[np.clip(lab, 0, len(HEX) - 1)], 255).astype(np.uint8)
            img[flip] = [255, 0, 0]
            im = Image.fromarray(img); dr = ImageDraw.Draw(im)
            for s in out:
                x, y = s["px"]; rr = 18; dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 0, 0), width=3)
            dr.rectangle([0, 0, 200, 18], fill=(255, 255, 255)); dr.text((3, 3), f"y{yaw:.0f} e{elev:.0f}: {len(out)}", fill=(200, 0, 0))
            tiles.append(im.resize((600, 600)))
    if g.fix:
        zz = dict(np.load(g.model)); zz["l"] = L.astype(zz["l"].dtype); np.savez(g.fix, **zz)
        print(f"fix: {len(fixed_faces)} face(s) relabelled -> {g.fix}")
    area = round(sum(s["mm2"] for s in spots), 4)
    ok = not spots
    print(f"{'PASS' if ok else 'FAIL'}  {g.name}: {len(spots)} spike/notch/fleck spot(s) >= {g.min_blob} mm2 seen in "
          f"{len(g.views.split(';'))} views ({area} mm2), mode radius {g.radius} mm, silhouettes excluded")
    for s in sorted(spots, key=lambda s: -s["mm2"])[:15]:
        print(f"   {s['kind']}  {s['at']}  {s['mm2']} mm2  view {s['view']}")
    if g.marks and tiles:
        from PIL import Image
        cols = 4; rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (600 * cols, 600 * rows), "white")
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % cols) * 600, (i // cols) * 600))
        sheet.save(g.marks)
    if g.json:
        json.dump(dict(name=g.name, model=g.model, spots=spots, area_mm2=area), open(g.json, "w"), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
