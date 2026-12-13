"""T9: clay-vs-paint detectors + the owner's circles as fixtures (point, radius, expected colour).
Each check compares the paint with a target derived from the SCULPT only:
  hair_off   : hairline maps (groom fore / temple_L / temple_R): paint vs the crease watershed between hair core and
               skin core (m8 method) -> mm2 of paint on the wrong side, in each circle
  gold_flat  : groom mala zone: gold on flat shirt (relief150 < 0, not a bead) mm2; white_bead: white on bead tops
               (relief150 > 0.25) mm2
  brow_unc   : l1_clay brow pad uncoloured / overpaint (bride), eye white on lid, lash serration (lash mask vs its
               0.25 mm closing: mm2 of valleys)
usage: m9_detect.py TAG [who...]  -> check/detect_<who>_<TAG>.json; circles in check/circles_r1m.json"""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
from skimage.segmentation import watershed
import m_common as mc
import m_cut as mk
from m_common import hc, hmap
sys.path.insert(0, str(mc.JOBD / "color_r1k"))
import l1_clay as l1  # noqa
l1.CHK = mc.CHK
TAG = sys.argv[1]; WHO = sys.argv[2:] or ["groom", "bride"]
CIRC = json.load(open(mc.CHK / "circles_r1m.json"))  # owner circles (r1m fixtures, working frame)
nrm = lambda x: x / np.linalg.norm(x)


def load(who):
    return mc.load_li(who) if TAG == "li" else mc.load_m(who, TAG)


def hair_off(z, m, who, name, PPM=50, BAND=0.9, RAISE=0.12):
    V, F, L = z["V"], z["f"], z["l"]
    o, eu, ev, en, _ = hc.frame(who)
    VIEWS = {"fore": (1.0, 8.0, 7.5, en), "temple_L": (7.0, 1.5, 5.0, nrm(0.45 * en + 0.9 * eu)), "temple_R": (-7.0, 1.5, 5.0, nrm(0.45 * en - 0.9 * eu))}
    a0, b0, half, nvec = VIEWS[name]
    C = V[F].mean(1); a, b, h = hc.abh(who, C)
    brow = (L == mc.BLACK) & (np.abs(a) < 9.0) & (b > 0.6) & (b < 5.0) & (h > -4.0)
    Nf = mc.r6.normals(V, F)[0]
    pr = hmap.Proj(V, F, o + a0 * eu + b0 * ev, nvec, ev, half, PPM, sel=~m["frame"])
    ok = pr.ok; fid = np.maximum(pr.ids, 0); Lim = np.where(ok, L[fid], -1)
    face_ok = ok & ((Nf[fid] @ nvec) > 0.35)
    hair = ok & (Lim == mc.BLACK) & ~brow[fid] & ~m["eye"][fid]
    skin = ok & ((Lim == mc.SKIN) | brow[fid])
    dh = ndi.distance_transform_edt(hair) / PPM; ds = ndi.distance_transform_edt(skin) / PPM
    Hfill = np.where(ok, pr.H, np.nanmedian(pr.H[ok]))
    wgt = ndi.gaussian_filter(ok.astype(float), PPM); rel = Hfill - ndi.gaussian_filter(np.where(ok, Hfill, 0), PPM) / np.maximum(wgt, 1e-6)
    raised = ok & (rel > RAISE)
    mkr = np.zeros(Lim.shape, np.int32)
    mkr[hair & ((dh > BAND) | (raised & (dh > 0.15)))] = 1; mkr[skin & (ds > BAND) & ~raised] = 2; mkr[~face_ok] = 0
    H = np.where(ok, pr.H, np.nanmin(pr.H[ok]) - 1.0)
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(hmap.crease(H, PPM, 0.04)), 0, 20).astype(np.float32), (0, 0), 1.5)
    ws = watershed(cr, mkr, mask=face_ok)
    tgt = ndi.gaussian_filter((ws == 1).astype(float), 0.1 * PPM) > 0.5
    band = face_ok & (mkr == 0) & (hair | skin)
    wrong = band & (tgt != hair)
    # tolerance: one triangle row (0.04 mm) around the target line
    edge = ndi.binary_dilation(tgt, iterations=2) & ~ndi.binary_erosion(tgt, iterations=2)
    wrong &= ~edge
    return pr, wrong


def in_circle(P, c, r):
    return np.linalg.norm(P - np.asarray(c), axis=-1) <= r


out = {}
for who in WHO:
    z, m = load(who)
    V, F, L = z["V"], z["f"], z["l"]
    _, ar = mc.r6.normals(V, F); C = V[F].mean(1)
    res = {"circles": {}, "global": {}}
    if who == "groom":
        for name in ("fore", "temple_L", "temple_R"):
            pr, wrong = hair_off(z, m, who, name)
            if os.environ.get("DIAG"):
                fid = np.maximum(pr.ids, 0); im = np.full(wrong.shape + (3,), 255, np.uint8)
                pal = np.array([[230, 186, 168], [25, 25, 28], [245, 245, 245], [239, 193, 58], [40, 200, 60], [200, 30, 30]], np.uint8)
                im[pr.ok] = pal[L[fid][pr.ok]]
                g = (np.nan_to_num(pr.H) - np.nanmin(pr.H)); g = (g / max(np.nanmax(g), 1e-6) * 255).astype(np.uint8)
                im = (0.75 * im + 0.25 * g[..., None]).astype(np.uint8); im[wrong] = (255, 0, 255)
                from PIL import Image
                Image.fromarray(im[::-1]).save(mc.REN / f"m9_diag_{who}_{TAG}_{name}.png")
            P = pr.P[wrong]
            res["global"][f"hair_off_{name}_mm2"] = round(float(wrong.sum()) / 50 ** 2, 3)
            for cn, cd in CIRC[who].items():
                if cd["check"] == "hair_off":
                    res["circles"].setdefault(cn, {})[name] = round(float(in_circle(P, cd["at"], cd["r"]).sum()) / 50 ** 2, 3)
        if os.environ.get("DIAG"):
            continue
        zone = (C[:, 2] > 112) & (C[:, 2] < 178) & np.isin(L, [mc.WHITE, mc.GOLD, mc.GREEN]) & ~m["frame"]
        r = mc.RL.relief(V, F, zone, iters=150, lam=0.5); rf = np.nanmean(r[F], 1)
        dgr = mk.face_dist(C, C[zone & (L == mc.GREEN)], 2.01)
        mz = zone & (C[:, 0] > -24) & (C[:, 0] < 8) & ~(dgr <= 2.0) & ~m["protect"]
        gflat = mz & (L == mc.GOLD) & (np.nan_to_num(rf) < 0.0)
        wbead = mz & (L == mc.WHITE) & (np.nan_to_num(rf) > 0.25)
        res["global"].update(gold_flat_mm2=round(float(ar[gflat].sum()), 3), white_bead_mm2=round(float(ar[wbead].sum()), 3))
        for cn, cd in CIRC[who].items():
            if cd["check"] == "gold_flat":
                res["circles"][cn] = dict(gold_flat=round(float(ar[gflat & in_circle(C, cd["at"], cd["r"])].sum()), 3))
    else:
        l1.CHK = mc.CHK   # r1n: write the l1 json here, not in color_r1k
        cl = l1.run(who, z, m, f"r1n_{TAG}", keep=True)
        res["global"]["clay"] = {k: {kk: v[kk] for kk in ("uncoloured_mm2", "overpaint_mm2", "white_on_lid_mm2", "skin_in_opening_mm2", "lid_gap_mm") if kk in v} for k, v in (cl[0] if isinstance(cl, tuple) else cl).items() if isinstance(v, dict)}
        # lash serration: valleys between lash teeth = closing(0.25 mm) - lash, outside the opening
        eg = l1.eye_geo(who)
        for side in ("R", "L"):
            pr, d, inf = l1.eye_open(z, m, who, side, L, eg)
            W = d["open"]; fid = np.maximum(pr.ids, 0); okk = pr.ids >= 0
            blk = okk & (L[fid] == mc.BLACK) & ~W
            lb, k = ndi.label(blk)
            touch = np.unique(lb[ndi.binary_dilation(W, iterations=7) & (lb > 0)])
            if len(touch):
                lash = lb == int(touch[int(np.argmax(ndi.sum(blk, lb, touch)))])
                kk = int(round(0.25 * l1.PPM)); ker = np.add.outer(np.arange(-kk, kk + 1) ** 2, np.arange(-kk, kk + 1) ** 2) <= kk * kk
                val = ndi.binary_closing(np.pad(lash, 20), structure=ker)[20:-20, 20:-20] & ~lash & ~W & okk
                val = ndi.binary_opening(val, iterations=1)
                res["global"][f"lash_valleys_{side}_mm2"] = round(float(val.sum()) / l1.PPM ** 2, 4)
        for cn, cd in CIRC[who].items():
            if cd["check"] == "brow_eye":
                g = res["global"]
                res["circles"][cn] = dict(brow_L_uncoloured=g["clay"].get("brow_L", {}).get("uncoloured_mm2"),
                                          lash_valleys_L=g.get("lash_valleys_L_mm2"), white_on_lid_L=g["clay"].get("eye_L", {}).get("white_on_lid_mm2"))
    # verdicts
    for cn, cd in CIRC[who].items():
        v = res["circles"].get(cn, {}); tot = 0.0
        for k_, x in list(v.items()):
            if x is not None and k_ in cd.get("limits", {}):
                v[f"{k_}_FLAG"] = bool(x > cd["limits"][k_])
        v["FLAG"] = any(val for kk_, val in v.items() if kk_.endswith("_FLAG"))
    out[who] = res
    json.dump(res, open(mc.CHK / f"detect_{who}_{TAG}.json", "w"), indent=1)
    print(who, TAG, json.dumps(res)[:1500])
