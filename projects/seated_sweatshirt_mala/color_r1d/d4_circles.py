"""color_r1d d4: the 5 owner circles on r1c.  Per circle: skin->black mm2 (3D, r1c -> r1d faces by region),
crops grey | r1c | r1d at 50 px/mm from the bust front (world yaw 0) and world yaw +-35, and the strand texture left on
skin: top-hat energy (d1 settings) > the d1 threshold on SKIN pixels within 1.0 mm of the black, mm2 (r1c and r1d).
out: renders/r1d_circle<k>.png, renders/r1d_circles.png, work/d4.json.  usage: d4_circles.py"""
import sys, json, os
from pathlib import Path
HD = Path(__file__).resolve().parent
sys.path.insert(0, str(HD.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import rv, hmap  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from PIL import Image  # noqa: E402

PPM = 50; SK, BK = 0, 1
SRC = os.environ.get("SRC", "final_r1d.npz"); TAG = os.environ.get("TAG", "r1d")
d1 = json.load(open(HD / "work" / SRC.replace("final_r1d", "d1").replace(".npz", ".json")))
zc = np.load(HD.parent / "color_r1c/final_r1c.npz"); zd = np.load(HD / SRC)
Vc, Fc, Lc = zc["v"].astype(float), zc["f"].astype(np.int64), zc["l"].astype(np.int64)
Vd, Fd, Ld = zd["v"].astype(float), zd["f"].astype(np.int64), zd["l"].astype(np.int64)
Kd = zd["kind"].astype(np.int64); Od = zd["orig"].astype(np.int64)
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
A = job.areas(Vd, Fd); c = Vd[Fd].mean(1); q = c - o; a = q @ eu; b = q @ ev
chg = (Ld != Lc[Od]) & (Ld == BK)
SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mc = 0.5 * (np.array(mi["mouth"]["left_uv"]) + np.array(mi["mouth"]["right_uv"])) * SC
TD = np.radians(abs(d1["brow_img_left_tail"]["turned_deg"])); TC = 0.0
euT = np.cos(TD) * eu + np.sin(TD) * en; enT = np.cos(TD) * en - np.sin(TD) * eu
euC = np.cross([0.0, 0.0, 1.0], [0.0, -1.0, 0.0]); euC = euC if euC @ eu > 0 else -euC; enC = np.array([0.0, -1.0, 0.0])
regions = {
    1: ("img-left brow OUTER tail", chg & (Kd == 2) & (a < -11.5), (euT, ev, enT)),
    2: ("img-left brow INNER end", chg & (Kd == 2) & (a < 0) & (a > -5.0), (eu, ev, en)),
    3: ("img-right brow INNER end", chg & (Kd == 2) & (a > 0) & (a < 6.5), (eu, ev, en)),
    4: ("moustache img-left corner curl", chg & (Kd == 3) & (a < mc[0] - 6.0), (euC, np.array([0.0, 0.0, 1.0]), enC)),
    5: ("moustache img-right corner curl", chg & (Kd == 3) & (a > mc[0] + 6.0), (euC, np.array([0.0, 0.0, 1.0]), enC)),
}
lkc = rv.Look(Vc, Fc, Lc.astype(np.int16)); lkd = rv.Look(Vd, Fd, Ld.astype(np.int16))
OUT = HD / "renders"; OUT.mkdir(exist_ok=True)


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def strand_left(V, F, L, p, fr, thr):
    eu_, ev_, en_ = fr
    qq = p - o; ab = (float(qq @ eu_), float(qq @ ev_))
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu_, ev_, en_, ab=ab, half=2.0, ppm=PPM)
    ok = g["fid"] >= 0; fc = np.maximum(g["fid"], 0)
    Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
    gy, gx = np.gradient(Hf, 1.0 / PPM)
    okE = ok & ~ndi.binary_dilation(np.hypot(gx, gy) > np.tan(np.radians(60)), iterations=3)
    th = Hf - ndi.grey_opening(Hf, footprint=disk(0.2 * PPM))
    E = ndi.gaussian_filter(np.where(ok, th, 0.0), 0.2 * PPM)
    blk = ok & (L[fc] == BK)
    near = ndi.distance_transform_edt(~blk) / PPM < 1.0
    m = okE & near & (L[fc] == SK) & (E > thr)
    return round(float(m.sum()) / PPM ** 2, 3)


rep = {}; sheets = []
for k, (nm, m, fr) in regions.items():
    p = (c[m] * A[m, None]).sum(0) / max(A[m].sum(), 1e-9)
    thr = {1: d1["brow_img_left_tail"], 2: d1["brow_img_left"], 3: d1["brow_img_right"], 4: d1["moustache_bust_front"], 5: d1["moustache_bust_front"]}.get(k, d1["moustache"])["thr_mm"]
    rep[k] = {"name": nm, "skin_to_black_mm2": round(float(A[m].sum()), 3), "centre": [round(float(x), 3) for x in p],
              "strand_texture_on_skin_mm2_r1c": strand_left(Vc, Fc, Lc, p, fr, thr),
              "strand_texture_on_skin_mm2_r1d": strand_left(Vd, Fd, Ld, p, fr, thr)}
    print(k, json.dumps(rep[k]), flush=True)
    tiles = []
    for yy in (0.0, 35.0, -35.0):
        for lk, md, lab in ((lkd, "grey", "grey"), (lkc, "lit", "r1c"), (lkd, "lit", TAG)):
            im = lk.shot(p, 3.0, yy, 0, 300, mode=md, ss=2)[0]
            tiles.append(rv.label(im, f"c{k} {lab} yaw{yy:+.0f}"))
    s = rv.grid(tiles, 3); s.save(OUT / f"{TAG}_circle{k}.png"); sheets.append(rv.label(s, f"circle {k}: {nm}"))
# all circles, bust front only, one row each
tiles = []
for k, (nm, m, fr) in regions.items():
    p = np.array(rep[k]["centre"])
    for lk, md, lab in ((lkd, "grey", "grey"), (lkc, "lit", "r1c"), (lkd, "lit", TAG)):
        tiles.append(rv.label(lk.shot(p, 3.0, 0.0, 0, 300, mode=md, ss=2)[0], f"c{k} {lab} bust front"))
rv.grid(tiles, 3).save(OUT / f"{TAG}_circles.png")
json.dump(rep, open(HD / f"work/d4_{TAG}.json", "w"), indent=1)
print("done")
