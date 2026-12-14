"""r3 eyes vs art: model (flat, yaw 0, 40 px/mm ortho) and the approved art registered by the two pupils (similarity);
white-mask IoU on the eyes + lower V box (SANITY number only: owner 2026-12-14, the edges come from the clay).
Sheet: model lit / art at the same scale / overlay (red = model white edge, blue = art white edge); yaw +-35; 3x
zooms of the eye edges. usage: r3_eyes_art.py NPZ ART.png OUT.jpg [json]"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, "tools"); import rv, pal
z = np.load(sys.argv[1]); art = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(float)
k = rv.Look(z["v"], z["f"], z["l"].astype(np.int16), pal.PREVIEW_HEX)
C = [0.25, -5.4, 117.6]; HALF = 10.0; W = 800; PPM = (W // 2) / (2 * HALF)   # half = half the image HEIGHT
flat = np.asarray(k.shot(C, HALF, 0, 0, W, mode="flat", Hh=W // 2)[0].convert("RGB")).astype(float)
lit = k.shot(C, HALF, 0, 0, W, mode="lit", Hh=W // 2)[0]
def blobs(mask, n=2):
    lab, m = ndimage.label(mask); s = ndimage.sum(mask, lab, range(1, m + 1)); top = np.argsort(-s)[:n] + 1
    cs = [ndimage.center_of_mass(lab == t) for t in top]; return sorted([np.array([c[1], c[0]]) for c in cs], key=lambda p: p[0])
mw = np.abs(flat - [244, 244, 242]).sum(2) < 30
mp = blobs(np.abs(flat - [20, 20, 22]).sum(2) < 40)
H_, W_ = art.shape[:2]
X0a, X1a, Y0a, Y1a = int(0.44 * W_), int(0.58 * W_), int(0.19 * H_), int(0.245 * H_)   # the two pupils only (hoods/hair excluded)
sub = art[Y0a:Y1a, X0a:X1a]
dark = (sub.max(2) < 70); ap_ = blobs(dark)
ap = [p + [X0a, Y0a] for p in ap_]
# similarity art -> model image: complex fit
a0, a1 = complex(*ap[0]), complex(*ap[1]); m0, m1 = complex(*mp[0]), complex(*mp[1])
s = (m1 - m0) / (a1 - a0); t = m0 - s * a0
inv = 1 / s
yy, xx = np.mgrid[0:flat.shape[0], 0:flat.shape[1]]
src = (xx + 1j * yy - t) * inv
artw = np.stack([ndimage.map_coordinates(art[..., c], [src.imag, src.real], order=1, cval=255) for c in range(3)], 2)
aw = (artw.min(2) > 200) & (artw.max(2) - artw.min(2) < 40)
# IoU box: eyes + the lower V, from the traced corners (r3_eyes.json) +- 0.5 mm, z 115.0 .. 120.5
ej = json.load(open("r3_eyes.json"))
x0 = min(e["corners_xz"][0][0] for e in ej["eyes"]) - 0.5; x1 = max(e["corners_xz"][1][0] for e in ej["eyes"]) + 0.5
px = lambda x: int(round((x - C[0]) * PPM + W / 2)); pz = lambda zz: int(round((C[2] - zz) * PPM + W // 4))
bx = (slice(pz(120.5), pz(115.0)), slice(px(x0), px(x1)))
inter = (mw & aw)[bx].sum(); uni = (mw | aw)[bx].sum()
rep = {"iou_white_eyes_V_box": round(float(inter / max(uni, 1)), 3), "box_x": [round(x0, 2), round(x1, 2)], "box_z": [115.0, 120.5],
       "art_px_per_mm": round(float(PPM / abs(s)), 2), "art_pupils_px": [np.round(p, 1).tolist() for p in ap], "model_pupils_px": [np.round(p, 1).tolist() for p in mp],
       "model_white_px": int(mw[bx].sum()), "art_white_px": int(aw[bx].sum()),
       "model_only_mm2": round(float((mw & ~aw)[bx].sum() / PPM ** 2), 2), "art_only_mm2": round(float((aw & ~mw)[bx].sum() / PPM ** 2), 2)}
print(json.dumps(rep)); json.dump(rep, open(sys.argv[4] if len(sys.argv) > 4 else "r3_eyes_art.json", "w"), indent=1)
ov = np.asarray(lit.convert("RGB")).copy()
ov[mw & ~ndimage.binary_erosion(mw)] = (230, 0, 0); ov[aw & ~ndimage.binary_erosion(aw)] = (0, 80, 255)
ovi = Image.fromarray(ov); d = ImageDraw.Draw(ovi); d.rectangle([px(x0), pz(120.5), px(x1), pz(115.0)], outline=(0, 160, 0))
tiles = [rv.label(lit, "model yaw 0 (lit)"), rv.label(Image.fromarray(artw.astype(np.uint8)), "art, same scale (pupils registered)"),
         rv.label(ovi, f"red model / blue art white edge, IoU {rep['iou_white_eyes_V_box']}"),
         rv.label(k.shot(C, HALF, 35, 0, W, mode="lit", Hh=W // 2)[0], "model yaw +35"),
         rv.label(k.shot(C, HALF, -35, 0, W, mode="lit", Hh=W // 2)[0], "model yaw -35"),
         rv.label(k.shot(C, HALF, 0, 0, W, mode="flat", Hh=W // 2)[0], "model flat labels yaw 0")]
for (cx, cz), nm in (((-5.5, 117.7), "left eye outer half 3x"), ((-1.6, 118.2), "left inner corner + V 3x"), ((1.9, 118.2), "right inner corner + V 3x"),
                     ((6.2, 117.7), "right eye outer half 3x")):
    tiles.append(rv.label(k.shot([cx, C[1], cz], HALF / 3, 0, 0, W, mode="lit", Hh=W // 2)[0], nm))
for (cx, cz), yw, nm in (((-4.0, 117.8), 35, "left eye yaw +35 3x"), ((4.3, 117.8), -35, "right eye yaw -35 3x")):
    tiles.append(rv.label(k.shot([cx, C[1], cz], HALF / 3, yw, 0, W, mode="lit", Hh=W // 2)[0], nm))
rv.grid(tiles, 3).save(sys.argv[3], quality=92)
