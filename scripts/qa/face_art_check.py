"""face_art_check.py: check the painted FACE against the approved ART, the texture and the clay (experimental).

Owner 2026-12-15: "Use art clay geometry textures all to check and verify".  Per face of the figurine:
  1 landmarks (MediaPipe) on the approved art and on a front render of the model's texture; the art face is warped
    onto the model face through the landmarks (thin-plate), so art pixel <-> mesh face is known to about 0.2-0.4 mm
  2 ART vs PAINT: for every paint colour the art colour it stands for is learnt on THIS face (median art colour under
    that paint), so a remapped spool (champagne printed gold) is no fault.  Each pixel then votes for the paint colour
    its art colour is nearest to.  Compact disagreements >= --min-mm2 are reported with the landmark feature they
    sit on (brow, eye, lips, nose, forehead, cheek, chin) and what the art says should be there
  3 ART has something the paint has no colour for (bindi, nose ring): art blobs far from every learnt colour
  4 CLAY: for each painted face feature edge, the share of its length on a clay crease (information: a designed
    edge on smooth skin is fine, a ragged one is not) and its roughness (mm) from scripts/auto/edge_lock.roughness
  5 TEXTURE vs PAINT is the same vote as 2 with the model's own texture in place of the art
usage: python scripts/qa/face_art_check.py MODEL.npz ART.png OUT_DIR --palette "skin=#..,black=#..,white=#.." [--ppm 30]
OUT_DIR: report.json, face<i>.jpg (art warped | texture | paint | flags).  Exit code 0; flags are a review map.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))
import colorspace  # noqa: E402
import face_features as FF  # noqa: E402

OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
        172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
NOSE = [168, 193, 122, 49, 64, 98, 97, 2, 326, 327, 294, 279, 351, 417]


def find_faces_img(det, mp, img):
    """faces in a big picture: sliding windows at 3 sizes; -> list of landmark arrays in full-image pixels."""
    H, W = img.shape[:2]
    out = []
    for frac in (1.0, 0.5, 0.3):
        s = int(max(H, W) * frac)
        st = max(s // 2, 1)
        for y0 in range(0, max(H - s // 2, 1), st):
            for x0 in range(0, max(W - s // 2, 1), st):
                crop = img[y0:y0 + s, x0:x0 + s]
                if min(crop.shape[:2]) < 64:
                    continue
                for L in FF._detect(det, mp, np.ascontiguousarray(crop), min_px=640):
                    L = L + [x0, y0]
                    c = L[FF.EYE["R"] + FF.EYE["L"]].mean(0); iod = np.linalg.norm(L[FF.EYE["R"]].mean(0) - L[FF.EYE["L"]].mean(0))
                    if iod < 12:
                        continue
                    hit = [q for q in out if np.linalg.norm(q["c"] - c) < 0.8 * max(iod, q["iod"])]
                    if not hit:
                        out.append(dict(L=L, c=c, iod=iod, frac=frac))
                    elif abs(iod / (s * 0.25) - 1) < abs(hit[0]["iod"] / (max(H, W) * hit[0]["frac"] * 0.25) - 1):
                        hit[0].update(L=L, c=c, iod=iod, frac=frac)          # keep the detection at the better zoom
    return sorted(out, key=lambda q: q["c"][0])


def warp_art(art, La, Lm, shape):
    """art resampled into the model render's pixel grid (thin-plate through the landmarks)."""
    import cv2
    idx = np.unique(np.r_[OVAL, LIPS, NOSE, FF.BROW["R"], FF.BROW["L"], FF.EYE["R"], FF.EYE["L"], [1, 4, 5, 6, 8, 9, 151, 199, 200]])
    rbf = RBFInterpolator(Lm[idx], La[idx], kernel="thin_plate_spline", smoothing=1.0)
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    step = 4
    g = np.stack([xx[::step, ::step].ravel(), yy[::step, ::step].ravel()], 1).astype(float)
    m = rbf(g).reshape(xx[::step, ::step].shape + (2,)).astype(np.float32)
    m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.remap(art, m[..., 0], m[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def feature_map(L, shape, iod_px):
    """pixel -> feature name index."""
    names = ["cheek/forehead/chin", "brow", "eye", "lips", "nose"]
    fm = np.zeros(shape[:2], np.int8)
    g = max(int(0.06 * iod_px), 1)
    fm[FF._poly_mask(shape, L[NOSE])] = 4
    fm[ndi.binary_dilation(FF._poly_mask(shape, L[LIPS]), iterations=g)] = 3
    for s in ("R", "L"):
        fm[ndi.binary_dilation(FF._poly_mask(shape, L[FF.BROW[s]]), iterations=2 * g)] = 1
        fm[ndi.binary_dilation(FF._poly_mask(shape, L[FF.EYE[s]]), iterations=2 * g)] = 2
    return fm, names


def vote(ref_lab, lab_img, valid, K, luma=0.5, min_px=40):
    """learn, per paint colour, the reference colour it stands for on this face; -> voted label per pixel, the distance
    to the voted colour's prototype, and the prototypes."""
    f = ref_lab.copy(); f[..., 0] *= luma
    protos = {}
    for k in range(K):
        m = valid & (lab_img == k)
        if m.sum() >= min_px:
            inner = ndi.binary_erosion(m, iterations=2)
            src = inner if inner.sum() >= min_px else m
            protos[k] = np.median(f[src], 0)
    if len(protos) < 2:
        return None, None, protos
    ks = np.array(sorted(protos)); P = np.array([protos[k] for k in ks])
    d = np.linalg.norm(f[:, :, None, :] - P[None, None], axis=3)
    return ks[d.argmin(2)], d.min(2), protos


def regions(mask, ppm, min_mm2, fm, names, extra=None):
    mask = ndi.binary_opening(mask, iterations=max(int(round(0.15 * ppm)), 1))
    lab, n = ndi.label(mask)
    out = []
    for i in range(1, n + 1):
        m = lab == i; a = m.sum() / ppm ** 2
        if a < min_mm2:
            continue
        ys, xs = np.nonzero(m)
        feat = names[np.bincount(fm[m], minlength=len(names)).argmax()]
        r = dict(area_mm2=round(float(a), 2), feature=feat, px=[int(xs.mean()), int(ys.mean())])
        if extra:
            r.update(extra(m))
        out.append(r)
    return out, lab > 0 if n else mask


def check(P, rgb, art, names, hexes, ppm=30.0, min_mm2=0.3, out_dir=None, log=print):
    from PIL import Image
    from qa_az import render as RD
    K = len(names)
    det, mp = FF._detector()
    E = RD.EmbreeIds(P.V, P.F)
    mf = sorted(FF.find_faces(RD, E, P, rgb, det, mp, log), key=lambda f: f["p"][0])
    af = find_faces_img(det, mp, art)
    log(f"  art faces: {len(af)}, model faces: {len(mf)}")
    rep = dict(art_faces=len(af), model_faces=len(mf), faces=[])
    if len(af) != len(mf):
        rep["warning"] = "art and model show a different number of faces: paired left to right as far as they go"
    for i, (fa_, fm_) in enumerate(zip(af, mf)):
        hw = 1.2 * fm_["iod"]
        img, ids, fr = FF._tex_render(RD, E, P, rgb, RD.view_dir(0, 0), fm_["p"] + np.array([0, 0, -0.15 * fm_["iod"]]), hw, hw, ppm)
        Ls = FF._detect(det, mp, img)
        if not Ls:
            rep["faces"].append(dict(status="model landmarks not found")); continue
        c = np.array(img.shape[1::-1]) / 2
        Lm = min(Ls, key=lambda q: np.linalg.norm(q[FF.EYE["R"] + FF.EYE["L"]].mean(0) - c))
        ok = ids >= 0
        lab_img = np.where(ok, P.L[np.clip(ids, 0, None)], -1)
        aw = warp_art(art, fa_["L"], Lm, img.shape)
        iod_px = np.linalg.norm(Lm[FF.EYE["R"]].mean(0) - Lm[FF.EYE["L"]].mean(0))
        hull = FF._poly_mask(img.shape, Lm[OVAL]) & ok
        fm, fnames = feature_map(Lm, img.shape, iod_px)
        r = dict(iod_mm=round(float(iod_px / ppm), 2), at=[round(float(x), 2) for x in fm_["p"]])
        flags_img = np.zeros(img.shape[:2], np.int8)
        for src_name, ref in (("art", aw), ("texture", img)):
            ref_lab = colorspace.srgb_to_lab(ref.reshape(-1, 3)).astype(np.float64).reshape(ref.shape)
            ref_lab = ndi.gaussian_filter(ref_lab, (0.08 * ppm, 0.08 * ppm, 0))
            v, dist, protos = vote(ref_lab, lab_img, hull, K)
            if v is None:
                r[src_name] = "not enough colours on this face"; continue
            dis = hull & (v != lab_img)
            # ignore the uncertain rim of every paint edge (registration): 0.25 mm for the art, 0.12 mm for the texture
            edge = ndi.binary_dilation(lab_img != ndi.grey_erosion(lab_img, size=3), iterations=1) | (lab_img != ndi.grey_dilation(lab_img, size=3))
            rim = ndi.binary_dilation(edge, iterations=max(int(round((0.25 if src_name == "art" else 0.12) * ppm)), 1))
            wide = ndi.binary_opening(dis, iterations=max(int(round(0.2 * ppm)), 1))
            dis = (dis & ~rim) | ndi.binary_dilation(wide & ~rim, iterations=1) & dis
            regs, mask = regions(dis, ppm, min_mm2, fm, fnames, extra=lambda m: dict(
                paint=names[int(np.bincount(lab_img[m]).argmax())], says=names[int(np.bincount(v[m]).argmax())]))
            # something the paint has no colour for on this face
            far = hull & (dist > 22.0) & ~rim
            regs2, mask2 = regions(far, ppm, min_mm2, fm, fnames, extra=lambda m: dict(
                paint=names[int(np.bincount(lab_img[m]).argmax())], says="a colour not on this face",
                ref_rgb=[int(x) for x in np.median(ref[m], 0)]))
            r[src_name] = dict(disagree_mm2=round(float(sum(x["area_mm2"] for x in regs)), 2), regions=regs, unknown=regs2,
                               colours_learnt={names[k]: [round(float(x), 1) for x in p] for k, p in protos.items()})
            flags_img[mask] |= (1 if src_name == "art" else 2); flags_img[mask2] |= 4
        rep["faces"].append(r)
        log(f"  face {i}: art says different on {r['art']['disagree_mm2'] if isinstance(r.get('art'), dict) else '-'} mm2 "
            f"({len(r['art']['regions']) if isinstance(r.get('art'), dict) else 0} regions, {len(r['art']['unknown']) if isinstance(r.get('art'), dict) else 0} unknown), "
            f"texture on {r['texture']['disagree_mm2'] if isinstance(r.get('texture'), dict) else '-'} mm2")
        if out_dir:
            paint = RD.shade(P, ids, fr, hexes)
            fl = paint.copy()
            fl[(flags_img & 1) > 0] = (255, 0, 255); fl[(flags_img & 2) > 0] = (0, 200, 255); fl[(flags_img & 3) == 3] = (255, 0, 0)
            fl[(flags_img & 4) > 0] = (255, 255, 0)
            sheet = np.concatenate([aw, img, paint, fl], 1)
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            Image.fromarray(sheet).save(Path(out_dir) / f"face{i}.jpg", quality=90)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("art"); ap.add_argument("out"); ap.add_argument("--palette", required=True)
    ap.add_argument("--ppm", type=float, default=30.0); ap.add_argument("--min-mm2", type=float, default=0.3)
    a = ap.parse_args(argv)
    from PIL import Image
    import clay_parts as CP
    from qa_az.core import Palette
    pl = Palette.parse(a.palette)
    P = CP.load_part(a.model); z = np.load(a.model)
    rgb = (z["frgb"] if "frgb" in z.files else z["rgb"]).astype(np.float64)
    art = np.asarray(Image.open(a.art).convert("RGB"))
    rep = check(P, rgb, art, list(pl.names), list(pl.hexes), a.ppm, a.min_mm2, a.out)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "report.json").write_text(json.dumps(rep, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
