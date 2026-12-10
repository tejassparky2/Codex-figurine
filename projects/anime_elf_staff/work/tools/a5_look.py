"""A5: locate the owner's circles (hero camera yaw -20, W1000 x 1800) and render A4 close-ups at yaw -20 / 0 / +-35 / +-60.
usage (cwd work/): a5_look.py figure.npz staff.npz tag"""
import sys, json, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
FIG, ST, TAG = sys.argv[1], sys.argv[2], sys.argv[3]
fz, sz = np.load(FIG), np.load(ST)
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([fz["v"], sz["v"]]); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])]); AL = np.r_[FL, SL]
nF = len(fz["f"])
lk = rv.Look(AV, AF, AL)
lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
PIX = dict(orb=(250, 150), ribbon=(200, 540), eyeL=(395, 590), eyeR=(625, 595), cuff=(425, 915), shoulder=(645, 860))
try:
    P = json.load(open("a5_points.json"))
except FileNotFoundError:
    ids, cam = lk.ids(c, half, yaw=-20, elev=0, W=1000, Hh=1800)
    P = {}
    for k, (x, y) in PIX.items():
        fid = int(ids[y, x]); p = AV[AF[fid]].mean(0)
        P[k] = dict(p=p.round(2).tolist(), fid=fid, part="fig" if fid < nF else "staff", lab=int(AL[fid]))
    json.dump(P, open("a5_points.json", "w"), indent=1)
print(json.dumps(P))
HALF = dict(orb=6, ribbon=9, eyeL=5, eyeR=6, cuff=7, shoulder=8)
for k, d in P.items():
    tiles = [rv.label(lk.shot(d["p"], HALF[k], yaw=y, elev=0, W=360, mode="lit")[0], f"{TAG} {k} y{y}") for y in (-20, 0, 35, -35, 60, -60)]
    rv.grid(tiles, 6).save(f"renders/{TAG}_look_{k}.png")
