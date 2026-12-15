"""krishna READY: support touches per blocker class (the class masks of block_paint.py) + a picture (front, back, under)."""
import sys, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from PIL import Image, ImageDraw
z = np.load("krishna_r2_soled.npz"); V, F, L = z['v'].astype(float), z['f'], z['l']
H = np.load("support_contacts.json.hits.npz"); fi, iface = H["fi"], H["iface"]; B = np.load("s2_blk.3mf.block.npy")
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
x, y, zz = C.T; a, b, h = r.abh(C); skin, black, gold = L == 0, L == 1, L == 3
face = (np.abs(a) < 19) & (b > -34) & (b < 13) & (h > -12); chin_under = face & (N[:, 2] < -0.6) & (b < -18); face &= ~chin_under
front_hair = black & (h > -6) & (b > -32) & (b < 30) & (np.abs(a) < 32)
hand_cheek = skin & (x > -38) & (x < -11) & (zz > 57) & (zz < 83)
hand_flute = skin & (x > -13) & (x < 11) & (zz > 33) & (zz < 53) & (y < 0)
feet = skin & (zz < 20)
hem_pocket = (N[:, 2] < -0.2) & (zz < 3.0) & (x > -48.5) & (x < -41.5) & (y > -21.5) & (y < -14.5)
newf = np.load("krishna_r2_soled.npz")["new"] if "new" in np.load("krishna_r2_soled.npz").files else np.zeros(len(F), bool)
cls = {"face_front": face, "face_skin": face & skin, "chin_underside_open": chin_under, "front_hair": front_hair & ~face,
       "hand_at_cheek": hand_cheek, "hand_on_flute": hand_flute, "feet": feet, "flute(blocked gold)": B & gold & ~face,
       "skin_not_blocked": skin & ~B, "hem_pocket(blocked)": hem_pocket, "feather_added(READY-2)": newf}
rep = {k: {"points": int(m[fi].sum()), "interface": int((m[fi] & iface).sum())} for k, m in cls.items()}
# skin not blocked: where (4 mm cells)
s = skin[fi] & ~B[fi]; c = C[fi][s]; key = np.round(c / 6).astype(int); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
rep["skin_not_blocked_areas"] = [{"at_mm": (u[k] * 6).tolist(), "points": int(cnt[k]), "normal_z": round(float(N[fi][s][inv.ravel() == k][:, 2].mean()), 2)} for k in np.argsort(-cnt)[:12]]
json.dump(rep, open("contact_classes.json", "w"), indent=1); print(json.dumps(rep, indent=1))
col = np.array([[230, 186, 168], [40, 40, 40], [255, 255, 255], [239, 193, 58], [255, 204, 51], [0, 181, 27]], np.uint8)
P = 4
def view(u, v, d, pu, pv, pc):
    lo_u, lo_v = u.min() - 2, v.min() - 2; W = int((u.max() + 2 - lo_u) * P); Hh = int((v.max() + 2 - lo_v) * P)
    iu = ((u - lo_u) * P).astype(int); iv = (Hh - 1 - (v - lo_v) * P).astype(int); o = np.argsort(-d)
    img = np.full((Hh, W, 3), 150, np.uint8); img[iv[o], iu[o]] = (col[L[o]] * 0.75).astype(np.uint8)
    img[np.clip((Hh - 1 - (pv - lo_v) * P).astype(int), 0, Hh - 1), np.clip(((pu - lo_u) * P).astype(int), 0, W - 1)] = pc
    im = Image.fromarray(img); dr = ImageDraw.Draw(im)
    for g in range(int(np.ceil(lo_u / 10)) * 10, int(u.max()) + 1, 10): dr.line([((g - lo_u) * P, 0), ((g - lo_u) * P, Hh)], fill=(90, 160, 255))
    for g in range(int(np.ceil(lo_v / 10)) * 10, int(v.max()) + 1, 10): dr.line([(0, Hh - 1 - (g - lo_v) * P), (W, Hh - 1 - (g - lo_v) * P)], fill=(90, 160, 255))
    return im
cf = C[fi]; red = np.where(B[fi][:, None], [255, 0, 255], np.where(skin[fi][:, None], [255, 0, 0], [0, 120, 255])).astype(np.uint8)
# only the visible side gets points: front = y < centroid... simple: show all touches, nearest-surface ordering is not applied
A1 = view(x, zz, y, cf[:, 0], cf[:, 2], red); A2 = view(-x, zz, -y, -cf[:, 0], cf[:, 2], red); A3 = view(x, -y, zz, cf[:, 0], -cf[:, 1], red)
o = Image.new("RGB", (A1.width + A2.width + A3.width + 20, max(A1.height, A3.height)), "white"); o.paste(A1, (0, 0)); o.paste(A2, (A1.width + 10, 0)); o.paste(A3, (A1.width + A2.width + 20, 0)); o.save("support_pic.png")
# where the touches on blocked classes are (2 mm cells)
det = {}
for k in ("face_front", "front_hair", "hand_at_cheek", "hand_on_flute", "feet", "flute(blocked gold)"):
    m = cls[k][fi]; c = C[fi][m]
    if not len(c): det[k] = []; continue
    key = np.round(c / 3).astype(int); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    det[k] = [{"at_mm": (u[j] * 3).tolist(), "points": int(cnt[j]), "labels": np.unique(L[fi][m][inv.ravel() == j]).tolist(),
               "normal_z": round(float(N[fi][m][inv.ravel() == j][:, 2].mean()), 2), "head_abh": np.round(np.array(r.abh(c[inv.ravel() == j].mean(0)[None]))[:, 0], 1).tolist()} for j in np.argsort(-cnt)[:6]]
json.dump(det, open("contact_blocked_detail.json", "w"), indent=1)
for k, v in det.items():
    print(k); [print("   ", e) for e in v]
