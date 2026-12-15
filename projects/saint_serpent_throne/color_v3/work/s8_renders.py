"""s8: owner review renders r1 (renders only: no export, no slice). LIT filament colours (Rust Copper skin, Silk Gold as
#D4AF37), the renderer's plain light background, no props.
  r1_hero.jpg        straight FRONT, assembled (saint + serpent + pot + seat-base in place)
  r1_turnaround.jpg  front / right / back / left, ONE locked lens
  r1_art_vs_model.jpg art | hero
  r1_face.jpg        face close-ups yaw 0 / +35 / -35 (colour | grey clay)
  r1_part_<p>.jpg    one sheet per part: lit at 0/90/180/270 + grey, glue faces magenta
usage: s8_renders.py [prefix=clean] [tag=r1] [parts=serpent,pot,saint,base]
  r2: s8_renders.py r2final r2 serpent,pot,saint   (owner: no separate base, the plinth is on the saint)"""
import sys, json, numpy as np
sys.path.insert(0, "tools"); import rv, pal
from PIL import Image
rv.GREY = 7
pre = sys.argv[1] if len(sys.argv) > 1 else "clean"; OUT = "../renders/"
TAG = sys.argv[2] if len(sys.argv) > 2 else "r1"
P = sys.argv[3].split(",") if len(sys.argv) > 3 else ["serpent", "pot", "saint", "base"]
def load(p):
    try: z = np.load(f"{pre}_{p}.npz" if not (pre == "clean" and p == "saint") else "fix_saint.npz"); L = z["l"]
    except FileNotFoundError: z = np.load(f"lab_{p}.npz"); L = z["l"]
    cap = z["cap"] if "cap" in z.files else np.load(f"lab_{p}.npz")["cap"]
    return z["v"], z["f"].astype(np.int64), L.astype(np.int16), cap
D = {p: load(p) for p in P}
Vs, Fs, Ls = [], [], []; off = 0
for p in P:
    V, F, L, _ = D[p]; Vs.append(V); Fs.append(F + off); Ls.append(L); off += len(V)
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
hero, _ = lk.shot(ctr, half, 0, 0, 1100, mode="lit", Hh=1300); hero.save(OUT + f"{TAG}_hero.jpg", quality=93)
t = rv.turnaround(lk, yaws=(0, 90, 180, 270), W=600, Hh=860, mode="lit", centre=ctr, half=half, title=f"{TAG} ")
t.save(OUT + f"{TAG}_turnaround.jpg", quality=93)
art = Image.open("../../approved/saint_optionA_pot.png").convert("RGB")
a = art.resize((int(art.size[0] * hero.size[1] / art.size[1]), hero.size[1]))
im = Image.new("RGB", (a.size[0] + hero.size[0], hero.size[1]), "white"); im.paste(a, (0, 0)); im.paste(hero, (a.size[0], 0))
rv.label(im, f"approved art | model {TAG} at 150 mm, filament colours (lit)"); im.save(OUT + f"{TAG}_art_vs_model.jpg", quality=93)
hc = np.array([0.2, -6, 114.0]); tiles = []
for y in (0, 35, -35):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 560, mode="lit")[0], f"colour yaw{y:+d}"))
for y in (0, 35, -35):
    tiles.append(rv.label(lk.shot(hc, 11.5, y, 0, 560, mode="grey")[0], f"grey clay yaw{y:+d}"))
fc = art.crop((int(art.size[0] * 0.38), int(art.size[1] * 0.15), int(art.size[0] * 0.62), int(art.size[1] * 0.38))).resize((560, 560))
tiles = tiles[:3] + [rv.label(fc, "art")] + tiles[3:] + [Image.new("RGB", (560, 560), "white")]
rv.grid(tiles, 4).save(OUT + f"{TAG}_face.jpg", quality=93)
HX = list(pal.PREVIEW_HEX); 
for p in P:
    V, F, L, cap = D[p]
    L2 = L.copy(); L2[cap] = 9
    k = rv.Look(V, F, L2, HX)
    lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; h = float(max(hi[2] - lo[2], max(hi[0] - lo[0], hi[1] - lo[1]) * 520 / 420)) / 2 * 1.08
    tiles = [rv.label(k.shot(c, h, y, 0, 420, mode="lit", Hh=520)[0], f"{p} lit y{y}") for y in (0, 90, 180, 270)]
    tiles += [rv.label(k.shot(c, h, y, 0, 420, mode="grey", Hh=520)[0], f"{p} grey y{y}") for y in (0, 90, 180, 270)]
    rv.grid(tiles, 4).save(OUT + f"{TAG}_part_{p}.jpg", quality=92)
print(f"wrote {TAG}_hero, _turnaround, _art_vs_model, _face, _part_*")

# ---- r4 (owner 2026-12-14 "fill it with snake back"): back views, back vs the Narasimha reference, joint, and the
# visibility of saint-coloured faces that moved onto the serpent (magenta) -- run: s8_renders.py PRE TAG parts --back
if "--back" in sys.argv:
    from scipy.spatial import cKDTree
    Vs, Fs, Ls = [], [], []; off = 0
    for p in P:
        V_, F_, L_, _ = D[p]; Vs.append(V_); Fs.append(F_ + off); Ls.append(L_); off += len(V_)
    V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
    Vs_, Ls_ = D["serpent"][0], D["serpent"][2].copy()
    ref = np.load(sys.argv[sys.argv.index("--back") + 1]) if len(sys.argv) > sys.argv.index("--back") + 1 and sys.argv[sys.argv.index("--back") + 1].endswith(".npz") else None
    mag = np.zeros(len(D["serpent"][1]), bool)
    if ref is not None:
        cS = Vs_[D["serpent"][1]].mean(1); dref = cKDTree(ref["v"][ref["f"].astype(np.int64)].mean(1)).query(cS, workers=-1)[0]
        mag = (dref > 0.05) & np.isin(Ls_, [0, 2, 6]) & ~D["serpent"][3]
    LV = L.copy(); offs = 0
    for p in P:
        if p == "serpent": LV[offs:offs + len(D[p][1])][mag] = len(pal.PREVIEW_HEX)
        offs += len(D[p][1])
    HXm = list(pal.PREVIEW_HEX) + ["#FF00FF"] * 4
    lv = rv.Look(V, F, LV, HXm)
    vis = {}; tiles = []
    for (yw, el) in ((180, 0), (150, 0), (210, 0), (120, 0), (240, 0), (180, 35), (180, 60), (90, 0), (270, 0), (145, 30), (215, 30), (0, 80)):
        img, cam = lv.shot(ctr, half, yw, el, 520, mode="lit", Hh=640)
        ids, _ = lv.ids(ctr, half, yw, el, 520, Hh=640)
        px = ids[ids >= 0]; pmm = (640 / (2 * half)) ** 2
        vis[f"y{yw}e{el}"] = round(float((LV[px] == len(pal.PREVIEW_HEX)).sum()) / pmm, 2)
        tiles.append(rv.label(img, f"yaw {yw} elev {el}: magenta {vis[f'y{yw}e{el}']} mm2"))
    rv.grid(tiles, 4).save(OUT + f"{TAG}_moved_visible.jpg", quality=92)
    print("moved saint-colour faces visible (projected mm2 per view):", vis)
    # back sheet: 180, 150, 210 and from above-behind
    tiles = [rv.label(lk.shot(ctr, half, yw, el, 600, mode="lit", Hh=760)[0], f"{TAG} back yaw {yw} elev {el}") for yw, el in ((180, 0), (150, 0), (210, 0), (180, 40))]
    tiles += [rv.label(lk.shot(ctr, half, yw, el, 600, mode="lit", Hh=760)[0], f"{TAG} side yaw {yw}") for yw, el in ((125, 0), (235, 0), (60, 0), (300, 0))]
    rv.grid(tiles, 4).save(OUT + f"{TAG}_back.jpg", quality=92)
    refimg = Image.open("../../input/ref_narasimha_coil_back.jpg").convert("RGB")
    bk = lk.shot(ctr, half, 180, 0, 800, mode="lit", Hh=1000)[0]
    r_ = refimg.resize((int(refimg.size[0] * 1000 / refimg.size[1]), 1000))
    im = Image.new("RGB", (r_.size[0] + bk.size[0], 1000), "white"); im.paste(r_, (0, 0)); im.paste(bk, (r_.size[0], 0))
    rv.label(im, f"reference (Narasimha coil back) | model {TAG} back yaw 180 (lit)"); im.save(OUT + f"{TAG}_back_vs_ref.jpg", quality=92)
    # joint: serpent 15 mm off along +y, and the glue faces (cyan) of each part
    Vj = V.copy(); offs = 0
    for p in P:
        if p == "serpent": Vj[F[offs:offs + len(D[p][1])].ravel()] += 0.0
        offs += len(D[p][1])
    so = sum(len(D[q][0]) for q in P[:P.index("serpent")]); sv = len(D["serpent"][0])
    Vj[so:so + sv, 1] += 15.0
    LJ = L.copy(); offs = 0
    for p in P:
        LJ[offs:offs + len(D[p][1])][D[p][3]] = len(pal.PREVIEW_HEX); offs += len(D[p][1])
    lj = rv.Look(Vj, F, LJ, list(pal.PREVIEW_HEX) + ["#20D0D0"] * 4)
    lo2, hi2 = Vj.min(0), Vj.max(0); c2 = (lo2 + hi2) / 2; h2 = float(hi2[2] - lo2[2]) / 2 * 1.05
    tiles = [rv.label(lj.shot(c2, h2, yw, el, 600, mode="lit", Hh=760)[0], f"serpent +15 mm along +y, glue faces cyan: yaw {yw} elev {el}") for yw, el in ((90, 0), (270, 0), (135, 20), (225, 20))]
    for p in ("saint", "serpent"):
        Vp, Fp, Lp, Cp = D[p]; Lq = Lp.copy(); Lq[Cp] = len(pal.PREVIEW_HEX)
        kq = rv.Look(Vp, Fp, Lq, list(pal.PREVIEW_HEX) + ["#20D0D0"] * 4)
        lo3, hi3 = Vp.min(0), Vp.max(0); c3 = (lo3 + hi3) / 2; h3 = float(hi3[2] - lo3[2]) / 2 * 1.05
        tiles.append(rv.label(kq.shot(c3, h3, 180 if p == "saint" else 0, 0, 600, mode="lit", Hh=760)[0], f"{p} glue face (cyan), seen from {'behind' if p == 'saint' else 'the front'}"))
    rv.grid(tiles, 3).save(OUT + f"{TAG}_joint.jpg", quality=92)
    # seam check: hero-angle views at yaw 0 / +-35 with glue faces cyan (any cyan = visible glue face)
    sv_ = {}
    for yw in (0, 35, -35):
        ids, _ = lj.ids(ctr, half, yw, 0, 520, Hh=640) if False else rv.Look(V, F, LJ, list(pal.PREVIEW_HEX) + ["#20D0D0"] * 4).ids(ctr, half, yw, 0, 520, Hh=640)
        px = ids[ids >= 0]; sv_[f"yaw{yw}"] = round(float((LJ[px] == len(pal.PREVIEW_HEX)).sum()) / (640 / (2 * half)) ** 2, 2)
    print("glue faces visible at the front views (projected mm2):", sv_)
    # pins: glue faces cyan, pin holes magenta; one close-up per pin on both parts (pins json files after --pins)
    nH = len(pal.PREVIEW_HEX); HXp = list(pal.PREVIEW_HEX) + ["#20D0D0", "#FF00FF"]
    pj = sys.argv[sys.argv.index("--pins") + 1].split(",") if "--pins" in sys.argv else []
    tiles = []
    for js in pj:
        jr = json.load(open(js)); a_, b_ = jr["names"]; ax = np.array(jr["axis_B_off_A"], float)
        for pin in jr.get("pins", []):
            at = np.array(pin["at"], float)
            for q, sgn in ((a_, 1), (b_, -1)):
                Vp, Fp, Lp, Cp = D[q]; zq = np.load(f"{pre}_{q}.npz"); Lq = Lp.copy(); Lq[Cp] = nH
                if "hole" in zq.files: Lq[zq["hole"].astype(bool)] = nH + 1
                kq = rv.Look(Vp, Fp, Lq, HXp)
                dv = -sgn * ax                                  # look at the glue face of A from B's side and back
                yw = float(np.degrees(np.arctan2(dv[0], dv[1]))); el = float(np.degrees(np.arcsin(np.clip(-dv[2], -1, 1))))
                tiles.append(rv.label(kq.shot(at, 6.0, yw, el, 420)[0], f"{q} pin at {np.round(at,1).tolist()} {pin['result']} wall {pin['min_wall_mm']}"))
    if tiles: rv.grid(tiles, 4).save(OUT + f"{TAG}_pins.jpg", quality=92)
    print(f"wrote {TAG}_moved_visible, _back, _back_vs_ref, _joint, _pins")
