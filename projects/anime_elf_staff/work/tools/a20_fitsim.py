"""Wand assembly simulation sheet (owner 2026-12-11 "make sure the wand fix correctly perfectly simulate it"):
4 frames of A sliding down / B pushed up, plus true cross-sections of rod-in-tunnel with the measured gap.
usage: a20_fitsim.py figure.npz staff.npz out.jpg"""
import numpy as np, sys, trimesh
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv, a20_strengthen as S
from PIL import Image, ImageDraw, ImageFont
fig, staff, out = sys.argv[1:4]
fz = np.load(fig); s = np.load(staff); C0, AX = S.C0, S.AX
def scene(dA, dB):
    Vs, Fs, Ls, n = [fz["v"]], [fz["f"]], [fz["l"].astype(np.int16)], len(fz["v"])
    for p, d, sg in (("A", dA, 1), ("B", dB, -1)):
        V = s[p + "_v"] + AX * d * sg; Vs.append(V); Fs.append(s[p + "_f"] + n); Ls.append(s[p + "_l"].astype(np.int16)); n += len(V)
    return rv.Look(np.vstack(Vs).astype(np.float32), np.vstack(Fs).astype(np.int32), np.concatenate(Ls))
fn = ImageFont.truetype("arial.ttf", 26); fs = ImageFont.truetype("arial.ttf", 20)
tiles = []
for dA, dB, t in ((40, 12, "1. pieces apart"), (20, 12, "2. A slides down through both fists"), (0, 12, "3. A seated (key in slot)"), (0, 0, "4. B pushed up onto A's pins")):
    im = scene(dA, dB).shot(np.array([-8., -10., 95.]), 48, yaw=-20, elev=5, W=600, mode="lit", Hh=900)[0]
    ImageDraw.Draw(im).text((12, 10), t, fill=(200, 0, 0), font=fn); tiles.append(im)
m = trimesh.Trimesh(fz["v"], fz["f"], process=False); secs = []
for tt, name in ((-7.5, "upper fist"), (-34.0, "lower fist")):
    c = C0 + AX * tt; e1 = np.cross(AX, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(AX, e1)
    g = np.linspace(-6, 6, 361); X, Y = np.meshgrid(g, g); P = c + X[..., None] * e1 + Y[..., None] * e2
    ins = m.contains(P.reshape(-1, 3)).reshape(361, 361)
    img = np.full((361, 361, 3), 245, np.uint8); img[ins] = (205, 175, 135); img[(X ** 2 + Y ** 2) < 4.0] = (190, 30, 20)
    clr = []
    for a in np.linspace(0, 2 * np.pi, 180, endpoint=False):
        for rr in np.arange(2.0, 4.0, 0.01):
            if m.contains((c + rr * (np.cos(a) * e1 + np.sin(a) * e2))[None])[0]:
                clr.append(rr - 2.0); break
    clr = np.array(clr)
    im = Image.fromarray(img[::-1]).resize((450, 450), Image.NEAREST); d = ImageDraw.Draw(im)
    d.text((10, 8), f"{name}: wand rod (red) in the tunnel", fill=(0, 0, 0), font=fs)
    d.text((10, 32), f"gap all round: min {clr.min():.2f} / median {np.median(clr):.2f} mm", fill=(0, 0, 0), font=fs)
    print(name, f"gap min {clr.min():.2f} median {np.median(clr):.2f} mm"); secs.append(im)
sheet = Image.new("RGB", (2400, 1365), "white")
for i, im in enumerate(tiles): sheet.paste(im, (600 * i, 0))
for i, im in enumerate(secs): sheet.paste(im, (300 + 900 * i, 910))
sheet.save(out, quality=92); print("ok", out)
