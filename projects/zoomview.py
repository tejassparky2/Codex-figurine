"""Close-up inspection render of a labelled mesh (numpy triangle rasteriser, flat filament colours + Lambert).

python zoomview.py <mesh.npz> <labels.npy> <color.json> <out.png> --az 0 --cx 0 --cz 120 --w 40 [--px 900] [--el 0]
az: 0 = front (camera at -Y looking +Y), 90 = camera at +X, 180 = back, 270 = camera at -X.
cx/cz: centre of the crop in the camera's horizontal (mm, along the screen's right axis) and height; w: crop width mm.
Several crops: --crops "az,cx,cz,w;az,cx,cz,w;..." writes a grid.
"""
import argparse, json, numpy as np
from PIL import Image, ImageDraw, ImageFont


def raster(v, f, fc, az, el, cx, cz, w, px):
    a = np.radians(az); e = np.radians(el)
    fwd = np.array([np.sin(a) * -1 * -1, np.cos(a), 0.0])        # direction camera looks
    fwd = np.array([-np.sin(a), np.cos(a), 0.0])
    right = np.array([np.cos(a), np.sin(a), 0.0])
    up = np.array([0, 0, 1.0])
    if el:
        fwd = np.cos(e) * fwd - np.sin(e) * up; up = np.cross(right, fwd); up /= np.linalg.norm(up)
    sx = v @ right; sz = v @ up; d = v @ fwd                    # d: larger = farther
    s = px / w; H = px
    X = (sx - cx) * s + px / 2; Y = H / 2 - (sz - cz) * s
    tri = f
    x3, y3, d3 = X[tri], Y[tri], d[tri]
    keep = (x3.max(1) >= 0) & (x3.min(1) < px) & (y3.max(1) >= 0) & (y3.min(1) < H)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    keep &= (n @ fwd) < 0                                      # back-face cull
    idx = np.nonzero(keep)[0]
    zbuf = np.full(H * px, np.inf); fbuf = np.full(H * px, -1)
    bw = (np.ceil(x3[idx].max(1)) - np.floor(x3[idx].min(1))).astype(int)
    bh = (np.ceil(y3[idx].max(1)) - np.floor(y3[idx].min(1))).astype(int)
    big = np.maximum(bw, bh)
    for lo, hi in ((0, 2), (3, 4), (5, 8), (9, 16), (17, 40), (41, 400)):
        sel = idx[(big >= lo) & (big <= hi)]
        B = hi + 1
        for ch in range(0, len(sel), max(1, 4_000_000 // (B * B))):
            t = sel[ch:ch + max(1, 4_000_000 // (B * B))]
            xs, ys, ds = x3[t], y3[t], d3[t]
            x0 = np.floor(xs.min(1)).astype(int); y0 = np.floor(ys.min(1)).astype(int)
            ox, oy = np.meshgrid(np.arange(B), np.arange(B)); ox = ox.ravel(); oy = oy.ravel()
            PX = x0[:, None] + ox[None] + 0.5; PY = y0[:, None] + oy[None] + 0.5
            (ax_, bx_, cx_), (ay_, by_, cy_) = xs.T, ys.T
            den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
            den = np.where(np.abs(den) < 1e-12, 1e-12, den)
            l1 = ((by_ - cy_)[:, None] * (PX - cx_[:, None]) + (cx_ - bx_)[:, None] * (PY - cy_[:, None])) / den[:, None]
            l2 = ((cy_ - ay_)[:, None] * (PX - cx_[:, None]) + (ax_ - cx_)[:, None] * (PY - cy_[:, None])) / den[:, None]
            l3 = 1 - l1 - l2
            ins = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            ins &= (PX >= 0) & (PX < px) & (PY >= 0) & (PY < H)
            dd = l1 * ds[:, :1] + l2 * ds[:, 1:2] + l3 * ds[:, 2:]
            ti, pi = np.nonzero(ins)
            if not len(ti): continue
            lin = (PY[ti, pi].astype(int)) * px + PX[ti, pi].astype(int); dv = dd[ti, pi]
            o = np.lexsort((dv, lin)); lin, dv, tt = lin[o], dv[o], t[ti[o]]
            first = np.r_[True, lin[1:] != lin[:-1]]
            lin, dv, tt = lin[first], dv[first], tt[first]
            better = dv < zbuf[lin]
            zbuf[lin[better]] = dv[better]; fbuf[lin[better]] = tt[better]
    fbuf = fbuf.reshape(H, px)
    img = np.full((H, px, 3), 236.0)
    m = fbuf >= 0
    light = 0.35 * right - 0.8 * fwd + 0.5 * up; light /= np.linalg.norm(light)   # camera-relative key light
    lam = np.clip(n[fbuf[m]] @ light, 0, 1) * 0.55 + 0.5
    img[m] = np.clip(fc[fbuf[m]] * lam[:, None], 0, 255)
    return img.astype(np.uint8), fbuf


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mesh'); ap.add_argument('labels'); ap.add_argument('color'); ap.add_argument('out')
    ap.add_argument('--az', type=float, default=0); ap.add_argument('--el', type=float, default=0)
    ap.add_argument('--cx', type=float, default=0); ap.add_argument('--cz', type=float, default=75)
    ap.add_argument('--w', type=float, default=160); ap.add_argument('--px', type=int, default=900)
    ap.add_argument('--crops', default=''); ap.add_argument('--texture', default='', help='npz with per-vertex colours c: render the texture instead of labels')
    a = ap.parse_args()
    d = np.load(a.mesh); v, f = d['v'], d['f']; lab = np.load(a.labels)
    pal = json.load(open(a.color))['palette']
    rgb = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in pal], float)
    fc = rgb[lab]
    if a.texture:
        fc = np.load(a.texture)['c'].astype(float)[f].mean(1)
    crops = [tuple(map(float, c.split(','))) for c in a.crops.split(';') if c.strip()] or [(a.az, a.cx, a.cz, a.w)]
    tiles = []
    font = ImageFont.truetype('arialbd.ttf', 20)
    for c in crops:
        az, cx, cz, w = c[:4]; el = c[4] if len(c) > 4 else a.el
        img, _ = raster(v, f, fc, az, el, cx, cz, w, a.px)
        im = Image.fromarray(img); ImageDraw.Draw(im).text((8, 6), 'az %d  x %g z %g  w %g mm' % (az, cx, cz, w), fill=(0, 0, 0), font=font)
        tiles.append(im)
    cols = min(len(tiles), 3); rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * a.px + (cols - 1) * 6, rows * a.px + (rows - 1) * 6), 'white')
    for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * (a.px + 6), (i // cols) * (a.px + 6)))
    sheet.save(a.out); print('wrote', a.out, sheet.size)
