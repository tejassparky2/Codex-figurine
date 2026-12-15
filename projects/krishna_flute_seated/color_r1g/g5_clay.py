"""r1f f0 CLAY SHEET (owner 2026-12-15 on r1e: "Please match krishna beard to art and send me how geometry clay on beard").
Columns: art | bare clay (grey, lit) | clay + r1e paint edge (red) | clay + the r1f ART beard outline (blue) with the
sculpted strand area that the outline turns SKIN in orange | strand map (sculpted strands cyan, smooth clay grey).
Rows: lower face yaw 0 / +35 / -35 (one lens, eyes to below the chin) + chin close-up yaw 0.
Strand map = per-face normal deviation from the 0.3 mm-smoothed surface normal (strand grooves tilt the facets) > DEV deg,
then the share of such faces in a ~0.3 mm neighbourhood > SHARE: sculpted strands; else smooth clay.
python f0_clay.py PAINTED.npz [DESIGN.npz (any topology: labels by nearest face)] OUT.jpg   -> also work/strand_map.npy (per face of PAINTED, bool) + json"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np
import numpy as np, r, rv
NM = os.environ.get('NM', 'r1e')
from scipy.sparse import csr_matrix
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
HF = Path(__file__).resolve().parent
DEV = float(os.environ.get("DEV", 18.0)); SHARE = float(os.environ.get("SHARE", 0.30)); IT = int(os.environ.get("IT", 10))
args = sys.argv[1:]; out = args[-1]; painted = args[0]; design = args[1] if len(args) > 2 else None
z = np.load(painted); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); a, b, h = r.abh(C)
reg = (np.abs(a) < 24) & (b > -28) & (b < 6) & (h > -14)


def strand_map(V, F, reg):
    idx = np.flatnonzero(reg); Fr = F[idx]
    n = np.cross(V[Fr[:, 1]] - V[Fr[:, 0]], V[Fr[:, 2]] - V[Fr[:, 0]]); ar = np.linalg.norm(n, axis=1)
    nu = n / np.maximum(ar, 1e-12)[:, None]
    nf = len(idx); M = csr_matrix((np.ones(3 * nf), (np.repeat(np.arange(nf), 3), Fr.ravel())), shape=(nf, len(V)))
    deg = np.asarray(M.sum(0)).ravel(); MT = M.T.tocsr()
    s = n.copy()                                   # area-weighted normals, smoothed face -> vertex -> face
    for _ in range(IT):
        vs = MT @ s; s = (M @ vs) / 3.0
    su = s / np.maximum(np.linalg.norm(s, axis=1), 1e-12)[:, None]
    dev = np.degrees(np.arccos(np.clip((nu * su).sum(1), -1, 1)))
    hit = (dev > DEV).astype(float) * ar; w = ar.copy()
    for _ in range(IT):
        hit = (M @ (MT @ hit)) / 3.0; w = (M @ (MT @ w)) / 3.0
    share = hit / np.maximum(w, 1e-12)
    out = np.zeros(len(F), bool); out[idx] = share > SHARE
    sh = np.zeros(len(F)); sh[idx] = share
    return out, sh


SM, SH = strand_map(V, F, reg)
np.save(HF / "work/strand_map.npy", SM)
Lr = np.zeros(len(F), np.int16) + 6                    # grey clay
lk = rv.Look(V, F, Lr)
Ld = None
if design:
    zd = np.load(design)
    if len(zd["f"]) == len(F):
        Ld = zd["l"].astype(np.int64)
    else:                                          # cut mesh: each painted face takes the label of the nearest design face
        from scipy.spatial import cKDTree
        Cd = zd["v"].astype(float)[zd["f"].astype(np.int64)].mean(1)
        Ld = zd["l"].astype(np.int64)[cKDTree(Cd).query(C)[1]]
o, U, FY = r.O, r.EV, r.h["yaw"]
art = Image.open(r.job.JOBD / "input/krishna_art.jpg").convert("RGB")
W, Hh = 560, 620
pf = o - U * 8.5; pc = o - U * 13.0
rows = [("yaw 0", pf, 12.5, 0, 0), ("yaw +35", pf, 12.5, 35, 0), ("yaw -35", pf, 12.5, -35, 0), ("chin yaw 0", pc, 6.5, 0, -12)]
arts = {0: art.crop((490, 262, 750, 550)).resize((W, Hh)), 3: art.crop((570, 365, 710, 520)).resize((W, Hh))}


def edges(lab_img, fidimg, col, img, regmask):
    e = (lab_img == 1) & ndi.binary_dilation(lab_img == 0, iterations=1) | (lab_img == 0) & ndi.binary_dilation(lab_img == 1, iterations=1)
    e &= regmask
    e = ndi.binary_dilation(e, iterations=1)
    arr = np.asarray(img).copy(); arr[e] = col
    return Image.fromarray(arr)


tiles = []; stats = {}
for k, (nm, p, half, dy, el) in enumerate(rows):
    tiles.append(rv.label(arts.get(k, Image.new("RGB", (W, Hh), "white")), "art" if k in arts else ""))
    g, _ = lk.shot(p, half, FY + dy, el, W, mode="lit", Hh=Hh); tiles.append(rv.label(g, f"bare clay {nm}"))
    ids, _ = lk.ids(p, half, FY + dy, el, W, Hh)
    ok = ids >= 0; fid = np.maximum(ids, 0)
    regm = ok & reg[fid]
    labimg = np.where(ok, L[fid], -1)
    tiles.append(rv.label(edges(labimg, ids, (230, 20, 20), g, regm), f"clay + {NM} paint edge (red) {nm}"))
    if Ld is not None:
        Lt = Lr.copy(); Lt[SM & (L == 1) & (Ld == 0)] = 10            # sculpted strands that turn skin: orange
        lk.set_labels(Lt); g2, _ = lk.shot(p, half, FY + dy, el, W, mode="lit", Hh=Hh); lk.set_labels(Lr)
        labd = np.where(ok, Ld[fid], -1)
        tiles.append(rv.label(edges(labd, ids, (20, 60, 230), g2, regm), f"clay + ART outline r1f (blue), strands->skin orange {nm}"))
    else:
        tiles.append(rv.label(Image.new("RGB", (W, Hh), "white"), "r1f design: in progress"))
    Lt = Lr.copy(); Lt[SM] = 9
    lk.set_labels(Lt); g3, _ = lk.shot(p, half, FY + dy, el, W, mode="lit", Hh=Hh); lk.set_labels(Lr)
    tiles.append(rv.label(edges(labimg, ids, (230, 20, 20), g3, regm), f"strand map: sculpted cyan, {NM} edge red {nm}"))
rv.grid(tiles, 5).convert("RGB").save(out, quality=88)
Ar = r.job.areas(V, F)
beard = reg & (L == 1) & (b < -4) & (b > -28)
stats = {"DEV": DEV, "SHARE": SHARE, "IT": IT, "strand_mm2_region": round(float(Ar[SM].sum()), 1),
         "r1e_black_lower_face_mm2": round(float(Ar[beard].sum()), 1), "r1e_black_on_strands_mm2": round(float(Ar[beard & SM].sum()), 1),
         "r1e_black_on_smooth_mm2": round(float(Ar[beard & ~SM].sum()), 1),
         "skin_on_strands_lower_face_mm2": round(float(Ar[reg & (L == 0) & SM & (b < -4)].sum()), 1)}
if Ld is not None:
    t = reg & SM & (L == 1) & (Ld == 0); stats["strands_black_to_skin_mm2"] = round(float(Ar[t].sum()), 2)
    stats["smooth_black_to_skin_mm2"] = round(float(Ar[reg & ~SM & (L == 1) & (Ld == 0)].sum()), 2)
    stats["skin_to_black_mm2"] = round(float(Ar[reg & (L == 0) & (Ld == 1)].sum()), 2)
    mc_ = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
    where = {"moustache top (above the mouth line, |a - mid| < 8)": (b > mc_[1] + 0.3) & (np.abs(a - mc_[0]) < 8),
             "goatee tuft sides (under the lower lip, |a - mid| < 4)": (b <= mc_[1] + 0.3) & (b > mc_[1] - 6.0) & (np.abs(a - mc_[0]) < 4),
             "cheeks / jaw above the band (rest)": None}
    used = np.zeros(len(F), bool); stats["strands_to_skin_by_area"] = {}
    for k_, m_ in where.items():
        m_ = ~used if m_ is None else m_ & ~used; used |= m_
        stats["strands_to_skin_by_area"][k_] = round(float(Ar[t & m_].sum()), 2)
json.dump(stats, open(HF / "work/f0_clay.json", "w"), indent=1); print(json.dumps(stats))
