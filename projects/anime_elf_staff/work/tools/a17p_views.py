"""A17 renders: staff close-ups (grey clay + lit: head / ribbon / tip) and art | hero art angle | hero front."""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from PIL import Image
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
z = np.load("staff_a17p.npz"); L = z["l"].astype(np.int16).copy(); L[np.isin(z["kind"], [2, 3])] = 3
fz = np.load("figure_a17f.npz"); FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
AV = np.vstack([fz["v"], z["v"]]); AF = np.vstack([fz["f"], z["f"] + len(fz["v"])]); AL = np.r_[FL, L]
lk = rv.Look(AV, AF, AL)
tiles = []
for tt, half, nm in ((74, 14, "crescent"), (58, 10, "neck+wrap"), (27, 6, "key"), (-50, 5, "tip")):
    for yw in (0, -20, 90, 180):
        p = m + tt * d
        for mode in ("grey", "lit"):
            im, _ = lk.shot(p, half, yw, 0, 300, mode=mode); tiles.append(rv.label(im, f"{nm} y{yw} {mode}"))
rv.grid(tiles, 8).save("renders/a17p_staff_close.png")
art = Image.open("../approved/wand_ref_owner.jpg").convert("RGB").crop((95, 510, 290, 1350))
h = 1400
a = art.resize((int(art.width * h / art.height), h))
ims = [a]
for nm in ("art_angle", "front"):
    im = Image.open(f"renders/a17p_hero_{nm}.png").convert("RGB")
    W_, H_ = im.size  # crop the staff column: staff spans roughly the left half
    ims.append(im)
# scale heroes so the staff length matches the art crop height ratio: crop staff region by projecting staff extents
out = []
for nm in ("art_angle", "front"):
    im = Image.open(f"renders/a17p_hero_{nm}.png").convert("RGB"); out.append(im)
def staff_box(im):
    a_ = np.asarray(im).astype(int); red = (a_[..., 0] > 120) & (a_[..., 1] < 80) & (a_[..., 2] < 80)
    ys, xs = np.where(red); return xs.min(), ys.min(), xs.max(), ys.max()
crops = [a]
for im in out:
    x0, y0, x1, y1 = staff_box(im); L_ = y1 - y0
    c = im.crop((max(x0 - int(0.12 * L_), 0), max(y0 - int(0.12 * L_), 0), x0 + int(0.22 * L_), y1 + int(0.08 * L_)))
    crops.append(c.resize((int(c.width * h / c.height), h)))
nz, _ = lk.shot(m + 61.1 * d, 16.3, -20, 0, 760, mode="lit", Hh=880); crops.append(nz.resize((int(nz.width * h / nz.height), h)))   # same framing as ref_neck_crop_x4 (moon bottom, neck, tail tops)
art_n = Image.open("renders/ref_neck_crop_x4.png").convert("RGB"); crops.insert(1, art_n.resize((int(art_n.width * h / art_n.height), h)))
W = sum(c.width for c in crops) + 20 * len(crops); sheet = Image.new("RGB", (W, h), (255, 255, 255)); x = 0
for c, t in zip(crops, ("owner ref", "ref neck crop x4", "A17p art angle", "A17p front", "A17p neck, art angle, ref framing")):
    sheet.paste(rv.label(c, t), (x, 0)); x += c.width + 20
sheet.save("renders/a17p_wand_cmp.png"); print("ok")
