"""A4 section 3: silver hair variant (render only). Hair + brows mask = white faces (l==2) whose nearest strong_a1 face
(same mm frame) is the A1 texture 'silver' class (4) within 1.2 mm, then 4 rounds of face-neighbour majority vote
inside the white class. Renders the customer hero at the ART camera (yaw -20, lit): art | V1 white hair + gold trims |
V2 silver hair+brows + SILVER trims/gems (staff stays red/gold).  usage (cwd work/): a4_hair.py [figure.npz]"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from PIL import Image, ImageDraw
NPZ = sys.argv[1] if len(sys.argv) > 1 else "figure_a4.npz"
fz, sz, a1 = np.load(NPZ), np.load("staff_a3b_col.npz"), np.load("strong_a1.npz")
FV, FF = fz["v"], fz["f"]; FL = fz["l"].astype(np.int16).copy()
cF = FV[FF].mean(1)
c1 = a1["v"][a1["f"]].mean(1); l1 = a1["l"]
d, k = cKDTree(c1).query(cF, workers=-1)
hair = (FL == 2) & (l1[k] == 4) & (d < 1.2)
# majority vote over vertex-sharing neighbours, inside the white class only
n = len(FF); vf = coo_matrix((np.ones(3 * n), (FF.ravel(), np.repeat(np.arange(n), 3))), shape=(len(FV), n)).tocsr()
A = (vf.T @ vf).tocsr(); deg = np.asarray(A.sum(1)).ravel()
for _ in range(4):
    frac = (A @ hair.astype(float)) / deg
    hair = (FL == 2) & (frac > 0.5)
# brows: grow into white brow rims (face frame: |a| < 18, b > 3.5 above the eye centres, front of the face)
J = json.load(open("a3_color.json"))["face_frame"]; o_ = np.array(J["o"]); eu_, ev_, en_ = (np.array(J[k]) for k in ("right", "up", "normal"))
rel = cF - o_; ra, rb = rel @ eu_, rel @ ev_
EJ = json.load(open("a3b_eyes.json"))["eyes"]
eyes_disc = np.zeros(len(FF), bool)
for e_ in EJ.values():
    eyes_disc |= (np.hypot(ra - e_["iris_c_ab"][0], rb - e_["iris_c_ab"][1]) < 5.5) & (rel @ en_ > -8)
hair &= ~eyes_disc                                   # eye whites are never hair
brow_zone = (np.abs(ra) < 18) & (rb > 2.5) & (rb < 16) & (rel @ en_ > -8) & (FL == 2) & ~eyes_disc
for _ in range(25):
    hair = hair | (brow_zone & ((A @ hair.astype(float)) > 0))
np.save("a4_hairmask.npy", np.flatnonzero(hair))
ar = np.linalg.norm(np.cross(FV[FF[:, 1]] - FV[FF[:, 0]], FV[FF[:, 2]] - FV[FF[:, 0]]).astype(float), axis=1) / 2
info = dict(eye_disc_white_excluded=int((eyes_disc & (FL == 2)).sum()), hair_faces=int(hair.sum()), hair_mm2=round(float(ar[hair].sum()), 1), white_left_mm2=round(float(ar[(FL == 2) & ~hair].sum()), 1),
            hair_z=np.percentile(cF[hair, 2], [1, 50, 99]).round(1).tolist())
print(json.dumps(info))
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([FV, sz["v"]]); AF = np.vstack([FF, sz["f"] + len(FV)])
HEX = list(rv.HEXPV); HEX[4] = "#A7A9AC"
lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
L1 = FL.copy(); L1[L1 == 5] = 3
L2 = FL.copy(); L2[hair] = 4; L2[np.isin(L2, [3, 5])] = 4
lk = rv.Look(AV, AF, np.r_[L1, SL], HEX); tiles = []
for nm, L in (("V1 white hair + gold trims", L1), ("V2 silver hair+brows + silver trims", L2)):
    lk.set_labels(np.r_[L, SL]); im, _ = lk.shot(c, half, yaw=-20, elev=0, W=1000, mode="lit", Hh=1800)
    im.save(f"renders/a4_hero_{'v1' if nm.startswith('V1') else 'v2'}.png"); tiles.append((nm, im))
    imf, _ = lk.shot(o_ + 2.0 * ev_, 15, yaw=-20, elev=0, W=900, mode="lit")
    imf.save(f"renders/a4_face_{'v1' if nm.startswith('V1') else 'v2'}.png")
art = Image.open("../approved/elf_staff_art.png").convert("RGB"); art = art.resize((int(art.width * 1800 / art.height), 1800))
W = art.width + sum(t[1].width for t in tiles); out = Image.new("RGB", (W, 1830), (255, 255, 255)); x = 0
for nm, im in [("ART", art)] + tiles:
    out.paste(im, (x, 30)); ImageDraw.Draw(out).text((x + 10, 8), nm, fill=(200, 0, 0)); x += im.width
out.save("renders/a4_hair_variants.png"); print("renders done")
