"""face_features.py: paint the FACE features of a coloured figurine as smooth designed shapes (experimental).

Why (measured 2026-12-15, docs/perfect_colour/README.md): the texture-driven first pass misses most face edges
(skin|black recall at 0.4 mm 0.32-0.73, skin|white 0.0-0.9): Tripo paints brows faint brown, eye whites grey, teeth
shaded.  Generic clay signals do not mark them either.  Accepted faces were always DESIGNED.  This tool does that for
any figurine, with no per-model numbers:
  1 find every face: MediaPipe face landmarks (Apache-2.0) on front renders of the model's own texture
  2 per face, in a zoomed front render (--ppm px per mm):
       brows   the dark part of the texture inside the landmark brow band (darker than the skin around it), one
               smooth blob per brow, at least --min-w mm wide
       eyes    opening = landmark eye polygon -> white; iris = landmark iris circle clipped by the opening -> black;
               upper lash = a --lash mm band on the upper lid -> black.  --style pixar: bigger iris + one catchlight
       teeth   inside the open mouth polygon, the bright low-chroma texture -> white (one smooth blob)
     every shape is smoothed at print resolution (Gaussian --sigma mm on its signed distance) before it is lifted
  3 lift: every mesh face seen from the front whose centre falls in a shape takes the shape's colour.
Skipped, and reported: a feature already covered by another colour (sunglasses), a closed mouth, a face not found.
Opt-in fix parts (2026-12-15, owner: "make our tools strong ... eyes face eyebrows eyeedges hair edges"):
  wall     the sculpted hair WALL painted skin (pale hairline rim) -> hair  (hair_wall; OFF by default: it also eats
           forehead creases and strand ends on mala / saree groom)
  corners  the designed eye-corner rule: the lash end meets the lower lid in one point; skin wedges inside the closed
           eye outline -> white, optional tapered black join (eye_corners; --corner-length/--corner-width)
  Run on accepted paint with `--parts wall` or `--parts corners --refine-edge 0 --no-clay-snap`: only the changed
  faces and 0.5 mm round them are cut.  Faces that fail face_sane (a hand read as a face) are skipped.

usage: python scripts/auto/face_features.py IN.npz OUT.npz --palette "skin=#..,black=#..,white=#.." [--style semi_real|pixar]
           [--parts brows,eyes,teeth] [--ppm 40] [--report R.json] [--debug DIR]
IN.npz: v, f, l, and the texture per face (frgb or rgb).  OUT.npz: the same + new l, `protect` (designed faces).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
sys.path.insert(0, str(ROOT / "scripts" / "auto"))
import colorspace  # noqa: E402

MODEL = ROOT / "tools" / "models" / "face_landmarker.task"
BROW = dict(R=[70, 63, 105, 66, 107, 55, 65, 52, 53, 46], L=[300, 293, 334, 296, 336, 285, 295, 282, 283, 276])
EYE = dict(R=[33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246],
           L=[362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398])
UPPER = dict(R=[33, 246, 161, 160, 159, 158, 157, 173, 133], L=[362, 398, 384, 385, 386, 387, 388, 466, 263])
IRIS = dict(R=[468, 469, 470, 471, 472], L=[473, 474, 475, 476, 477])
MOUTH_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]


def _detector(n=8):
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=str(MODEL)), num_faces=n, min_face_detection_confidence=0.3))
    return det, mp


def _tex_render(RD, E, P, rgb, d, centre, hw, hh, ppm):
    ids, fr = RD.ortho(E, P, d, centre, hw, hh, ppm)
    ok = ids >= 0
    img = np.full(ids.shape + (3,), 235, np.uint8)
    sh = 0.6 + 0.4 * np.abs(P.normal[ids[ok]] @ fr["d"])
    img[ok] = np.clip(rgb[ids[ok]] * sh[:, None], 0, 255)
    return img, ids, fr


def _detect(det, mp, img, min_px=700):
    from PIL import Image
    k = max(1, int(np.ceil(min_px / max(img.shape[:2]))))
    big = np.asarray(Image.fromarray(img).resize((img.shape[1] * k, img.shape[0] * k), Image.LANCZOS))
    R = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(big)))
    return [np.array([[p.x * img.shape[1], p.y * img.shape[0]] for p in f]) for f in R.face_landmarks]


def find_faces(RD, E, P, rgb, det, mp, log=print):
    """coarse search: front renders of horizontal bands of the figure -> face centres (3D) and eye distance (mm)."""
    lo, hi = P.V.min(0), P.V.max(0)
    H = hi[2] - lo[2]; Wd = hi[0] - lo[0]
    found = []
    win = max(0.30 * H, 25.0)
    zs = np.arange(hi[2] - win / 2, lo[2] + win / 4, -win / 2)
    xs = np.arange(lo[0] + win / 2, hi[0] - win / 4, win / 2) if Wd > win * 1.2 else [(lo[0] + hi[0]) / 2]
    for zc in zs:
        for xc in xs:
            c = np.array([xc, (lo[1] + hi[1]) / 2, zc])
            ppm = 700.0 / win
            for yaw0 in (0, -35, 35):
                img, ids, fr = _tex_render(RD, E, P, rgb, RD.view_dir(yaw0, 0), c, win / 2, win / 2, ppm)
                for L in _detect(det, mp, img):
                    eye_r, eye_l = L[EYE["R"]].mean(0), L[EYE["L"]].mean(0)
                    iod = np.linalg.norm(eye_r - eye_l) / ppm
                    mid = (eye_r + eye_l) / 2
                    px = np.clip(np.round(mid).astype(int), 0, [ids.shape[1] - 1, ids.shape[0] - 1])
                    fid = ids[px[1], px[0]]
                    if fid < 0 or iod < 2.0:
                        continue
                    p3 = P.cent[fid]
                    hit = [q for q in found if np.linalg.norm(p3 - q["p"]) <= 0.8 * max(iod, q["iod"])]
                    if not hit:
                        found.append(dict(p=p3, iod=float(iod)))
                    elif iod > hit[0]["iod"]:                  # the squarer view shows the wider eye distance
                        hit[0].update(p=p3, iod=float(iod))
    log(f"  faces found: {len(found)} (eye distances {[round(f['iod'], 1) for f in found]} mm)")
    return found


PROTECT_BROWS = True   # brows keep their smooth texture shape: clay_snap chased the strand valleys of sculpted brows (mala, teal: ragged)
GATES = {}          # tag -> ("dark", L_skin, min_dL) | ("hair"|"skin", proto_skin, proto_hair): per-face texture test at lift time
BROW_FACING = -0.45  # brows are lifted only on faces whose smoothed normal faces the view this much (--brow-facing)
KEEP = None         # bool per face of the mesh being painted: faces that no step may repaint (--keep-labels / --keep-mask)


def restore_keep(L_out, L_in, parent, keep_in, keep_ids=()):
    """--keep-labels / --keep-mask, applied LAST (after clay_snap and edge_cut): every output face whose parent in IN is
    kept gets its IN label back, and no other face may carry a kept label it did not have in IN.  So jewellery, bindi
    and sindoor stay exactly as in IN, triangle for triangle (saree bride 2026-12-15: the face step on the first-pass
    paint lost the bindi and turned the nath to skin).  -> (new labels, number of faces restored)"""
    L_out = np.asarray(L_out).copy()
    Lp = np.asarray(L_in)[parent]
    kp = np.asarray(keep_in, bool)[parent]
    bad = (kp & (L_out != Lp))
    if len(keep_ids):
        bad |= (~kp & np.isin(L_out, list(keep_ids)) & (L_out != Lp))
    L_out[bad] = Lp[bad]
    return L_out, int(bad.sum())


def _gate(tag, labf, idx):
    g = GATES.get(tag)
    if g is None or labf is None:
        return np.ones(len(idx), bool)
    if g[0] == "dark":
        return (g[1] - labf[idx, 0]) > g[2]
    ds = np.linalg.norm(labf[idx] - g[1], axis=1); dh = np.linalg.norm(labf[idx] - g[2], axis=1)
    return dh < ds if g[0] == "hair" else ds <= dh


def _asym(L):
    """0 = the face looks straight at the camera (nose tip midway between the eyes), in eye distances."""
    er, el = L[EYE["R"]].mean(0), L[EYE["L"]].mean(0)
    return float(abs(L[4][0] - (er[0] + el[0]) / 2) / max(np.linalg.norm(er - el), 1e-6))


def face_view(RD, E, P, rgb, det, mp, f, ppm, yaws=(0, -20, 20, -40, 40, -60, 60)):
    """the zoomed render that looks most squarely at this face (heads are often turned) -> img, ids, frame, landmarks, yaw."""
    hw = 1.6 * f["iod"]
    centre = f["p"] + np.array([0, 0, -0.15 * f["iod"]])
    best = None
    for yaw in yaws:
        img, ids, fr = _tex_render(RD, E, P, rgb, RD.view_dir(yaw, 0), centre, hw, hw, min(ppm, 16.0))
        Ls = _detect(det, mp, img)
        if not Ls:
            continue
        c = np.array(img.shape[1::-1]) / 2
        Lm = min(Ls, key=lambda q: np.linalg.norm(q[EYE["R"] + EYE["L"]].mean(0) - c))
        a_ = _asym(Lm)
        if best is None or a_ < best[0]:
            best = (a_, yaw)
        if a_ < 0.06:
            break
    if best is None:
        return None
    yaw = best[1]
    for dy in (-10, 10):                                         # one refinement step
        img, ids, fr = _tex_render(RD, E, P, rgb, RD.view_dir(yaw + dy, 0), centre, hw, hw, min(ppm, 16.0))
        Ls = _detect(det, mp, img)
        if Ls:
            a_ = min(_asym(q) for q in Ls)
            if a_ < best[0]:
                best = (a_, yaw + dy)
    img, ids, fr = _tex_render(RD, E, P, rgb, RD.view_dir(best[1], 0), centre, hw, hw, ppm)
    Ls = _detect(det, mp, img)
    if not Ls:
        return None
    c = np.array(img.shape[1::-1]) / 2
    return img, ids, fr, min(Ls, key=lambda q: np.linalg.norm(q[EYE["R"] + EYE["L"]].mean(0) - c)), best[1]


def face_sane(img, ids, Lm):
    """MediaPipe also 'finds' faces on hands and knees.  A real face here has (1) the two eyes about level, (2) eyes
    that differ from the skin round them (white, iris or lash: texture or paint), (3) a nose below the eye line.
    -> (ok, reason)."""
    er, el = Lm[EYE["R"]].mean(0), Lm[EYE["L"]].mean(0)
    iod = np.linalg.norm(er - el)
    if iod < 4 or abs(er[1] - el[1]) > 0.35 * iod:
        return False, f"eyes not level ({abs(er[1] - el[1]) / max(iod, 1e-6):.2f} of the eye distance)"
    if (Lm[4][1] - (er[1] + el[1]) / 2) < 0.2 * iod:
        return False, "no nose below the eyes"
    import colorspace
    Lab = colorspace.srgb_to_lab(img.reshape(-1, 3)).astype(np.float64).reshape(img.shape)
    ok = ids >= 0
    d = []
    for side in ("R", "L"):
        op = _poly_mask(img.shape, Lm[EYE[side]]) & ok
        ring = ndi.binary_dilation(op, iterations=max(int(0.18 * iod), 2)) & ~ndi.binary_dilation(op, iterations=max(int(0.06 * iod), 1)) & ok
        if op.sum() < 10 or ring.sum() < 10:
            continue
        # the eye holds pixels unlike the ring: spread of L inside vs the ring's median
        d.append(np.percentile(np.abs(Lab[..., 0][op] - np.median(Lab[..., 0][ring])), 90))
    if d and max(d) < 12:
        return False, f"eyes look like the skin round them (dL p90 {max(d):.1f})"
    return True, ""


def _poly_mask(shape, pts):
    from PIL import Image, ImageDraw
    m = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(map(float, p)) for p in pts], fill=255)
    return np.asarray(m) > 0


def _smooth(mask, sigma_px, min_w_px=0.0):
    """smooth a shape at print resolution: Gaussian on its signed distance; optional minimum width by dilation."""
    if not mask.any():
        return mask
    sd = ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask)
    out = ndi.gaussian_filter(sd, sigma_px) > 0
    if min_w_px > 0 and out.any():
        thin = out & ~ndi.binary_opening(out, iterations=max(1, int(round(min_w_px / 2))))
        if thin.any():
            out |= ndi.binary_dilation(thin, iterations=max(1, int(round(min_w_px / 4))))
    return out


def _largest(mask, must=None):
    lab, n = ndi.label(mask)
    if n == 0:
        return np.zeros_like(mask)
    if must is not None and (lab[must] > 0).any():
        ids_, cnt = np.unique(lab[must & (lab > 0)], return_counts=True)
        return lab == ids_[cnt.argmax()]
    return lab == (np.bincount(lab.ravel())[1:].argmax() + 1)


def _brow_band(blob, lm, ppm, min_w_mm, max_w_mm):
    """one clean brow from a ragged dark blob: a cubic centre line through the blob, a band of the blob's own median
    thickness (clamped to min_w .. max_w), tapered to 55 % at the two ends, round caps.  Stays inside the landmark
    brow's left-right extent so it cannot run into the hair."""
    ys, xs = np.nonzero(blob)
    if len(xs) < 30:
        return None, 0.0
    x0 = max(xs.min(), int(lm[:, 0].min() - 0.06 * np.ptp(lm[:, 0]))); x1 = min(xs.max(), int(lm[:, 0].max() + 0.06 * np.ptp(lm[:, 0])))
    cols = np.arange(x0, x1 + 1)
    cy = np.full(len(cols), np.nan); th = np.zeros(len(cols))
    for i, x in enumerate(cols):
        col = np.flatnonzero(blob[:, x])
        if len(col):
            cy[i] = col.mean(); th[i] = len(col)
    good = np.isfinite(cy)
    if good.sum() < 8 or (x1 - x0) < 0.8 * ppm:
        return None, 0.0
    co = np.polyfit(cols[good], cy[good], 3 if good.sum() > 12 else 2, w=np.sqrt(th[good]))
    for _ in range(2):                                           # robust refit
        r = np.abs(np.polyval(co, cols[good]) - cy[good]); keep = r <= max(2.5 * np.median(r), 1.0)
        if keep.sum() >= 8:
            co = np.polyfit(cols[good][keep], cy[good][keep], 3 if keep.sum() > 12 else 2, w=np.sqrt(th[good][keep]))
    T = float(np.clip(np.median(th[good]) / ppm, min_w_mm, max_w_mm))
    u = (cols - x0) / max(x1 - x0, 1)
    half = 0.5 * T * ppm * (0.55 + 0.45 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7)
    yc = np.polyval(co, cols)
    yy = np.arange(blob.shape[0])[:, None]
    band = np.zeros_like(blob)
    band[:, cols] = np.abs(yy - yc[None, :]) <= half[None, :]
    return band, T


def hairline(Lab, lab_img, ok, sk, bk, ppm, a, sig, keep_out=None):
    """the skin|hair edge follows the TEXTURE: inside a band round the current edge every pixel goes to the side whose
    colour (learnt in this view, away from the edge) its texture is nearer to; then one smooth line."""
    skin = ok & (lab_img == sk); hair = ok & (lab_img == bk)
    er = max(int(round(0.5 * ppm)), 2)
    s_in, h_in = ndi.binary_erosion(skin, iterations=er), ndi.binary_erosion(hair, iterations=er)
    if s_in.sum() < 200 or h_in.sum() < 200:
        return [], "skipped: no skin or no hair in view"
    f = ndi.gaussian_filter(Lab, (0.06 * ppm, 0.06 * ppm, 0)).copy(); f[..., 0] *= 1.0
    ps, ph = np.median(f[s_in], 0), np.median(f[h_in], 0)
    if np.linalg.norm(ps - ph) < 12:
        return [], "skipped: hair and skin texture too alike"
    edge = (ndi.binary_dilation(skin, iterations=1) & hair) | (ndi.binary_dilation(hair, iterations=1) & skin)
    # only LARGE hair bodies define the hairline (not lashes, brows, irises)
    labh, nh = ndi.label(hair)
    if nh:
        big = np.flatnonzero(np.bincount(labh.ravel())[1:] >= (3.0 * ppm) ** 2) + 1
        edge &= ndi.binary_dilation(np.isin(labh, big), iterations=2)
    band = ndi.binary_dilation(edge, iterations=max(int(round(a.hair_band * ppm)), 2)) & (skin | hair)
    if keep_out is not None:
        band &= ~keep_out
    if band.sum() < 50:
        return [], "skipped: no skin|hair edge in view"
    ds = np.linalg.norm(f - ps, axis=2); dh = np.linalg.norm(f - ph, axis=2)
    want_hair = np.where(band, dh < ds, hair)
    want_hair = _smooth(want_hair, sig * 1.5) & (skin | hair)
    to_hair = band & want_hair & skin; to_skin = band & ~want_hair & hair
    info = dict(edge_mm=round(float(edge.sum()) / ppm, 1), to_hair_mm2=round(float(to_hair.sum()) / ppm ** 2, 2),
                to_skin_mm2=round(float(to_skin.sum()) / ppm ** 2, 2))
    GATES["hairline+"] = ("hair", ps, ph); GATES["hairline-"] = ("skin", ps, ph)
    return [(to_hair, bk, "hairline+"), (to_skin, sk, "hairline-")], info


def design_face(img, lab_img, ok, L, ppm, K, style, parts, a, rep):
    """-> list of (mask, label index, tag).  img = texture render, lab_img = current labels per pixel."""
    out = []
    sk, bk, wh = K["skin"], K["black"], K["white"]
    Lab = colorspace.srgb_to_lab(img.reshape(-1, 3)).astype(np.float64).reshape(img.shape)
    iod_px = np.linalg.norm(L[EYE["R"]].mean(0) - L[EYE["L"]].mean(0))
    sig = a.sigma * ppm
    # the label the first pass gave the HAIR of this head (it may have named it after another dark spool: teal bust,
    # hair came out as "shirt" and both eyes were skipped as "covered").  Colour names do not matter, regions do.
    dk = ok & (Lab[..., 0] < 30) & ~np.isin(lab_img, [sk, wh])
    if dk.sum() > 300:
        cnt = np.bincount(lab_img[dk]); top = int(cnt.argmax())
        if top != bk and cnt[top] > 0.6 * dk.sum():
            rep["hair_label"] = top; bk = top; K["black"] = top
    skin_px = ok & (lab_img == sk)
    eye_masks = {}
    if "eyes" in parts:
        for side in ("R", "L"):
            op = _poly_mask(img.shape, L[EYE[side]])
            cover = lab_img[op & ok]
            if len(cover) < 20:
                rep[f"eye_{side}"] = "skipped: not visible"; continue
            other = np.mean(~np.isin(cover, [sk, bk, wh]))
            if other > 0.3 or (np.mean(cover == bk) > 0.85 and np.mean(lab_img[ndi.binary_dilation(op, iterations=int(0.12 * iod_px)) & ok] == bk) > 0.8):
                rep[f"eye_{side}"] = "skipped: covered (glasses?)"; continue
            op = _smooth(op, sig * 0.6)
            ic = L[IRIS[side][0]]; ir = np.mean(np.linalg.norm(L[IRIS[side][1:]] - ic, axis=1))
            w = np.ptp(L[EYE[side]][:, 0]); h = np.ptp(L[EYE[side]][:, 1])
            r = max(ir, 0.5 * h) * (1.25 if style == "pixar" else 1.0)
            r = min(r, 0.5 * w * 0.62)
            yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
            iris = ((xx - ic[0]) ** 2 + (yy - ic[1]) ** 2 <= r ** 2) & op
            # upper lash: a band on the upper lid, growing upward
            up = L[UPPER[side]]
            lash_w = max(a.lash * ppm, 2.0)
            band = np.zeros(img.shape[:2], bool)
            from PIL import Image, ImageDraw
            m = Image.new("L", (img.shape[1], img.shape[0]), 0)
            ImageDraw.Draw(m).line([tuple(map(float, p - [0, lash_w / 2])) for p in up], fill=255, width=int(round(lash_w)), joint="curve")
            band = np.asarray(m) > 0
            lash_src = "designed band"
            if a.lash_shape == "texture" and skin_px.sum() > 50:
                # the texture decides where the lash is thick and where it ends, but never more than --lash-max above the lid
                # (teal bust: the shaded eye socket made a 1.7 mm band over the whole lid)
                near = ndi.binary_dilation(band, iterations=max(int(round((a.lash_max - a.lash) * ppm)), 1)) & ok & ~ndi.binary_erosion(op, iterations=2)
                Lsk = np.median(Lab[..., 0][skin_px & ndi.binary_dilation(op, iterations=int(0.4 * iod_px))]) if (skin_px & ndi.binary_dilation(op, iterations=int(0.4 * iod_px))).any() else np.median(Lab[..., 0][skin_px])
                dk = Lsk - ndi.gaussian_filter(Lab[..., 0], max(sig * 0.4, 0.8))
                v = dk[near]
                if len(v) > 20 and np.percentile(v, 90) >= a.brow_min_dl * 1.5:
                    t = 0.5 * np.percentile(v, 95)
                    cand_l = (dk > t) & near
                    lab_l, nl = ndi.label(cand_l | (band & near))
                    keep_ids = np.unique(lab_l[band & near]); keep_ids = keep_ids[keep_ids > 0]
                    tex_l = np.isin(lab_l, keep_ids) & cand_l
                    if tex_l.sum() > 0.4 * band.sum():
                        band = tex_l; lash_src = f"texture darkness > {t:.1f} L"
            band = _smooth(band, sig * 0.5, a.lash * ppm)
            out.append((op, wh, f"eye_{side}_white")); out.append((iris, bk, f"eye_{side}_iris")); out.append((band & ~op | (band & op & False), bk, f"eye_{side}_lash"))
            if style == "pixar":
                cr = 0.3 * r
                cat = (xx - (ic[0] - 0.42 * r)) ** 2 + (yy - (ic[1] - 0.42 * r)) ** 2 <= cr ** 2
                out.append((cat & iris, wh, f"eye_{side}_catch"))
            eye_masks[side] = op | band
            rep[f"eye_{side}"] = dict(w_mm=round(w / ppm, 2), h_mm=round(h / ppm, 2), iris_r_mm=round(r / ppm, 2), lash_mm=round(lash_w / ppm, 2), lash=lash_src)
    if "hair" in parts:
        shp, info = hairline(Lab, lab_img, ok, sk, bk, ppm, a, sig, keep_out=None)
        out = shp + out                                         # hair first: eyes and brows are painted over it
        rep["hairline"] = info
    if "brows" in parts:
        for side in ("R", "L"):
            poly = _poly_mask(img.shape, L[BROW[side]])
            grow = int(round(0.10 * iod_px))
            reg = ndi.binary_dilation(poly, iterations=max(grow, 2)) & ok
            if side in eye_masks:
                reg &= ~ndi.binary_dilation(eye_masks[side], iterations=max(int(0.03 * iod_px), 1))
            cover = lab_img[poly & ok]
            if len(cover) < 20 or np.mean(~np.isin(cover, [sk, bk])) > 0.3:
                rep[f"brow_{side}"] = "skipped: covered or not visible"; continue
            ring = ndi.binary_dilation(poly, iterations=int(0.35 * iod_px)) & ~ndi.binary_dilation(poly, iterations=grow * 2) & skin_px
            if ring.sum() < 50:
                rep[f"brow_{side}"] = "skipped: no skin around"; continue
            Ls = np.median(Lab[..., 0][ring])
            # darkness at BROW scale (0.12 mm blur): a brow drawn as separate hair strands is one shape, not shreds
            # (mala: strand texture gave a brow in 6 pieces; the accepted one is a solid band)
            dark = Ls - ndi.gaussian_filter(Lab[..., 0], max(sig * 0.5, 0.12 * ppm, 1.0))
            v = dark[reg]
            hi = np.percentile(v, 92)
            if hi < a.brow_min_dl:
                # the texture has no visible brow: use the landmark band itself, thinned
                blob = ndi.binary_erosion(poly, iterations=max(int(0.015 * iod_px), 1)); src = "landmark band (texture brow not visible)"
            else:
                t = max(0.45 * hi, a.brow_min_dl * 0.6)
                blob = _largest(ndi.binary_closing((dark > t) & reg, iterations=max(int(0.15 * ppm), 1)) & reg, must=poly); src = f"texture darkness > {t:.1f} L"
                if blob.sum() < 0.25 * poly.sum():
                    blob |= ndi.binary_erosion(poly, iterations=max(int(0.02 * iod_px), 1)); src += " + landmark band"
            if a.brow_shape == "band":
                band, t_mm = _brow_band(blob, L[BROW[side]], ppm, max(a.min_w, a.brow_w * iod_px / ppm), 0.15 * iod_px / ppm)
                if band is not None:
                    blob = band; src += f"; designed band {t_mm:.2f} mm thick"
            gap_mm = getattr(a, "brow_hair_gap", 0.0)
            if gap_mm > 0:
                # the brow tail ends BEFORE the hair, with skin between (owner circles, saree bride 2026-12-15: brow tails
                # ran into the temple hair as ragged black pieces)
                labh, nh = ndi.label(ok & (lab_img == bk))
                if nh:
                    big = np.flatnonzero(np.bincount(labh.ravel())[1:] >= (3.0 * ppm) ** 2) + 1
                    hb = np.isin(labh, big) & ~ndi.binary_dilation(poly, iterations=max(int(0.02 * iod_px), 1))
                    hgap = ndi.binary_dilation(hb, iterations=max(int(round(gap_mm * ppm)), 1))
                    blob = _largest(blob & ~hgap, must=poly) if (blob & ~hgap).any() else blob
                    src += f"; >= {gap_mm} mm from the hair"
            blob = _smooth(ndi.binary_fill_holes(blob), sig, a.min_w * ppm) & ok
            if gap_mm > 0 and nh:
                blob &= ~ndi.binary_dilation(hb, iterations=max(int(round(0.6 * gap_mm * ppm)), 1))
            GATES.pop(f"brow_{side}", None)       # no per-triangle darkness test (it shredded strand brows); _lift keeps
            #                                       brows off faces that are edge-on to the camera instead
            out.append((blob, bk, f"brow_{side}"))
            rep[f"brow_{side}"] = dict(area_mm2=round(float(blob.sum()) / ppm ** 2, 2), source=src, dL_p92=round(float(hi), 1))
    if "teeth" in parts:
        mp_ = L[MOUTH_IN]
        open_mm = (np.ptp(mp_[:, 1])) / ppm
        if open_mm < a.mouth_open:
            rep["teeth"] = f"skipped: mouth closed ({open_mm:.2f} mm)"
        else:
            reg = _poly_mask(img.shape, mp_) & ok
            Lc = Lab[..., 0]; ch = np.hypot(Lab[..., 1], Lab[..., 2])
            Ls = np.median(Lc[skin_px]) if skin_px.any() else 60.0
            cs = np.median(ch[skin_px]) if skin_px.any() else 25.0
            tooth = reg & (Lc > Ls + 4) & (ch < cs * 0.75)
            if tooth.sum() < 0.08 * max(reg.sum(), 1):
                rep["teeth"] = "skipped: no bright teeth in the mouth"
            else:
                tooth = _smooth(ndi.binary_closing(tooth, iterations=max(int(0.1 * ppm), 1)), sig * 0.7) & reg
                out.append((tooth, wh, "teeth"))
                rep["teeth"] = dict(area_mm2=round(float(tooth.sum()) / ppm ** 2, 2), open_mm=round(float(open_mm), 2))
    return out


def _landmarks_3d(P, ids, Lm):
    """MediaPipe landmarks (pixels of a face view) -> 3D points on the mesh (None where the pixel shows nothing)."""
    out = []
    for x, y in Lm[:478]:
        xi, yi = int(round(x)), int(round(y))
        if 0 <= yi < ids.shape[0] and 0 <= xi < ids.shape[1] and ids[yi, xi] >= 0:
            out.append([round(float(c), 4) for c in P.cent[ids[yi, xi]]])
        else:
            out.append(None)
    return out


def _lift(P, fr, ids, ok, shapes, L_new, protect, depth, labf=None, guard=None):
    """paint every mesh face on the front surface of this view whose centre falls in a shape.  Front surface = within
    `depth` mm behind the first hit at its pixel (keeps grazing faces; a ray test per face left holes there)."""
    from qa_az import render as RD
    d = fr["d"]
    rel = P.cent - fr["centre"]
    cand = np.flatnonzero((np.abs(rel @ fr["s"]) < fr["half_w"]) & (np.abs(rel @ fr["u"]) < fr["half_h"]) & (P.normal @ d < 0.15))
    px = np.round(RD.project(fr, P.cent[cand])).astype(int)
    inside = (px[:, 0] >= 0) & (px[:, 0] < ids.shape[1]) & (px[:, 1] >= 0) & (px[:, 1] < ids.shape[0])
    cand, px = cand[inside], px[inside]
    dep_px = np.where(ok, (P.cent[np.clip(ids, 0, None)] - fr["centre"]) @ d, np.inf)
    dep_px = ndi.minimum_filter(dep_px, size=3)
    vis = ((P.cent[cand] - fr["centre"]) @ d - dep_px[px[:, 1], px[:, 0]]) < depth
    cand, px = cand[vis], px[vis]
    n = 0; facing = None
    for mask, lab, tag in shapes:
        if tag.startswith("brow_"):
            # brows stay off surface that is edge-on to the camera (the temple).  Facing is judged on the SMOOTHED surface
            # (0.3 mm blur in the image): per-triangle normals cut slits between sculpted brow strands (mala, teal)
            if facing is None:
                fimg = np.where(ok, P.normal[np.clip(ids, 0, None)] @ d, 0.0)
                wgt = ndi.gaussian_filter(ok.astype(float), 0.3 * fr["ppm"]) if "ppm" in fr else None
                sgm = 0.3 * (fr["ppm"] if "ppm" in fr else ids.shape[1] / (2 * fr["half_w"]))
                facing = ndi.gaussian_filter(fimg, sgm) / np.maximum(ndi.gaussian_filter(ok.astype(float), sgm), 1e-6)
            mask = mask & (facing < BROW_FACING)
        hit = mask[px[:, 1], px[:, 0]]
        hit[hit] = _gate(tag, labf, cand[hit])
        if guard is not None:
            hit &= ~guard[cand]
        if KEEP is not None:
            hit &= ~KEEP[cand]
        if protect is not None and tag.startswith("hairline"):
            hit &= ~protect[cand]
        L_new[cand[hit]] = lab; n += int(hit.sum())
        # protected = designed shapes the clay has no line for (iris, catchlight, lash, teeth).  Brows, eye whites and
        # the hairline stay free: clay_snap moves their edges to the clay valley beside them
        if protect is not None and not tag.startswith(("hairline",) if PROTECT_BROWS else ("hairline", "brow_")) and not tag.endswith("_white"):
            protect[cand[hit]] = True
    return n


def _sub(P, sel):
    """sub-mesh of the selected faces -> (Part, face index into P)."""
    from qa_az.core import Part
    fi = np.flatnonzero(sel)
    vid, inv = np.unique(P.F[fi].ravel(), return_inverse=True)
    return Part(P.V[vid], inv.reshape(-1, 3), P.L[fi]), fi


def _comps(n, fa, fb, m):
    """connected components of the faces in bool mask m (face adjacency fa-fb)."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    e = m[fa] & m[fb]
    G = sp.coo_matrix((np.ones(int(e.sum())), (fa[e], fb[e])), shape=(n, n))
    return connected_components(G, directed=False)[1]


def wall_faces(Q, Lq, hair, skin, centre, up, prot=None, reach=1.2, deg=18.0, sr=1.2, above=0.5, not_hair=None, tilt=0.0):
    """the sculpted HAIR WALL that is painted skin: skin faces within `reach` mm of the main hair body whose normal
    deviates > `deg` from the normal smoothed over ~`sr` mm, connected to the hair boundary through such faces, above
    the eye line (`above` mm over the face centre along `up`; sideburns and cheeks are never touched).
    Q = head sub-mesh (Part), Lq its labels.  -> (wall bool per Q face, d = distance to the hair boundary, info)."""
    import scipy.sparse as sp
    from scipy.spatial import cKDTree
    E = Q.edges(); fa, fb = E["fa"], E["fb"]; n = len(Q.F)
    prot = np.zeros(n, bool) if prot is None else prot
    hm = (Lq == hair) & ~prot
    if not_hair is not None:                                 # brows, lashes, glasses round the eyes are not the hair body
        hm &= ~not_hair
    comp = _comps(n, fa, fb, hm)
    cnt = np.bincount(comp[hm], weights=Q.area[hm], minlength=comp.max() + 1) if hm.any() else np.zeros(1)
    if not hm.any() or cnt.max() < 20.0:
        return np.zeros(n, bool), np.full(n, np.inf), dict(skipped="no main hair body (< 20 mm2) near this face")
    main = hm & (comp == int(cnt.argmax()))
    # smoothed vertex normals: Jacobi averaging on the vertex graph, ~ (sr / edge)^2 steps (hair_wall.py, face3)
    V, F = Q.V, Q.F
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], fn)
    ev = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(2 * len(ev)), (np.r_[ev[:, 0], ev[:, 1]], np.r_[ev[:, 1], ev[:, 0]])), shape=(len(V), len(V))).tocsr()
    A.data[:] = 1.0
    deg_v = np.asarray(A.sum(1)).ravel(); deg_v[deg_v == 0] = 1
    W = (sp.diags(1.0 / deg_v) @ A).tocsr()
    el = float(np.median(np.linalg.norm(V[E["e"][:, 0]] - V[E["e"][:, 1]], axis=1)))
    it = int(min(1500, (sr / max(el, 1e-4)) ** 2))
    s = vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    for _ in range(it):
        s = W @ s
    s /= np.maximum(np.linalg.norm(s, axis=1), 1e-12)[:, None]
    fs = s[F].mean(1); fs /= np.maximum(np.linalg.norm(fs, axis=1), 1e-12)[:, None]
    dev = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", Q.normal, fs), -1, 1)))
    hb = np.unique(np.r_[fa[main[fa] & (Lq[fb] == skin)], fb[main[fb] & (Lq[fa] == skin)]])
    if not len(hb):
        return np.zeros(n, bool), np.full(n, np.inf), dict(skipped="hair has no skin edge")
    d, ih = cKDTree(Q.cent[hb]).query(Q.cent, distance_upper_bound=reach + 0.61)
    upz = (Q.cent - centre) @ up
    # optional lean test (--wall-lean): + the normal leans TOWARD the hair (the skin side of the hairline groove), - away
    # from it, 0 off (face3 = off).  Measured 2026-12-15 (wall mm2 at lean -0.7 / 0 / +0.7): saree bride face2 3.8 /
    # 14.6 / 11.4; mala 9.8 / 102.8 / 89.7; saree groom 4.1 / 54.3 / 39.4: no lean separates the bride's rim from the
    # sculpted strand ends (mala) and forehead creases (groom), so the wall step is OFF by default.
    g = np.zeros_like(Q.cent); okd = np.isfinite(d)
    g[okd] = Q.cent[hb[ih[okd]]] - Q.cent[okd]
    g -= np.einsum("ij,ij->i", g, fs)[:, None] * fs
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    lean = np.einsum("ij,ij->i", Q.normal - fs, g)
    away = (lean * np.sign(tilt) > abs(tilt) * np.sin(np.radians(deg))) if tilt != 0 else np.ones(n, bool)
    near_prot = np.zeros(n, bool)
    if prot.any():                                          # designed shapes (brows, lashes) and 0.3 mm round them
        dp, _ = cKDTree(Q.cent[prot]).query(Q.cent, distance_upper_bound=0.3); near_prot = np.isfinite(dp)
    cand = (Lq == skin) & (d <= reach) & (dev > deg) & (upz > above) & ~near_prot & (away | (d < 0.06) if tilt else True)
    seed = cand & (d < 0.12)
    c2 = _comps(n, fa, fb, cand)
    wall = cand & np.isin(c2, np.unique(c2[seed]))
    return wall, d, dict(edge_mm=round(el, 3), iters=it, main_hair_mm2=round(float(Q.area[main].sum()), 1),
                         wall_mm2=round(float(Q.area[wall].sum()), 2), fa=fa, fb=fb, near_prot=near_prot, upz=upz, main=main)


def hair_wall(P, L, faces, protect=None, keep=None, reach=1.2, deg=18.0, sr=1.2, smooth_r=0.15, pocket=2.5, head_r=2.4,
              above=0.5, lean=0.0, detect_only=False, log=print):
    """--parts wall (owner circles, saree bride 2026-12-15: a pale skin rim along the whole hairline).  The rim is the
    SCULPTED hair wall painted skin; clay_snap reached only 56-61 % there.  Per face found: paint the wall hair, fill
    skin pockets ENCLOSED by hair (< `pocket` mm2), majority-smooth the new edge (R `smooth_r` mm, 3 rounds; only
    faces that were skin may change, so no hair strand, brow or lash is ever eaten).  -> (labels, report list)."""
    from scipy.spatial import cKDTree
    L = np.asarray(L).copy(); reps = []
    for f in faces:
        if "hair_lab" not in f or "up" not in f:
            continue
        hair, skin, iod = int(f["hair_lab"]), int(f["skin_lab"]), float(f["iod_mm"])
        if hair == skin:
            continue
        centre = np.asarray(f["at"], float); up = np.asarray(f["up"], float)
        sel = np.linalg.norm(P.cent - centre, axis=1) < head_r * iod
        if sel.sum() < 100:
            continue
        Q, fi = _sub(P, sel); Lq = L[fi]
        pq = np.zeros(len(fi), bool)
        if protect is not None:
            pq |= protect[fi]
        if keep is not None:
            pq |= keep[fi]
        nh = np.zeros(len(fi), bool)
        lm = f.get("landmarks_3d")
        if lm is not None:                                   # brows, eyes (and glasses rims round them) are not hair
            for side in ("R", "L"):
                ep = np.array([lm[i] for i in EYE[side] if lm[i] is not None]); bp = np.array([lm[i] for i in BROW[side] if lm[i] is not None])
                if len(ep):
                    nh |= np.linalg.norm(Q.cent - ep.mean(0), axis=1) < 0.45 * iod
                if len(bp):
                    nh |= cKDTree(bp).query(Q.cent, distance_upper_bound=0.14 * iod)[0] < np.inf
        wall, d, info = wall_faces(Q, Lq, hair, skin, centre, up, pq, reach, deg, sr, above, not_hair=nh, tilt=lean)
        if "skipped" in info:
            reps.append(dict(at=f["at"], **info)); continue
        fa, fb, upz, near_prot = info.pop("fa"), info.pop("fb"), info.pop("upz"), info.pop("near_prot"); info.pop("main")
        if detect_only:                                      # the gate: wall pieces, not painted
            c4 = _comps(len(Q.F), fa, fb, wall)
            ar4 = np.bincount(c4[wall], weights=Q.area[wall], minlength=c4.max() + 1)
            for ci in np.flatnonzero(ar4 > 0):
                m4 = wall & (c4 == ci)
                k4 = np.flatnonzero(m4)[np.argmin(np.linalg.norm(Q.cent[m4] - Q.cent[m4].mean(0), axis=1))]
                info.setdefault("pieces", []).append(dict(at=[round(float(x), 3) for x in Q.cent[k4]], area_mm2=round(float(ar4[ci]), 3),
                                                          spread_mm=round(float(np.linalg.norm(Q.cent[m4] - Q.cent[k4], axis=1).max()), 2)))
            reps.append(dict(at=f["at"], **info)); continue
        L2 = Lq.copy(); L2[wall] = hair
        free = (Lq == skin) & (d <= reach + 0.4) & (upz > above) & ~pq & ~near_prot   # faces the smoothing may decide
        bi = np.flatnonzero(free)
        nb = cKDTree(Q.cent).query_ball_point(Q.cent[bi], smooth_r, workers=-1) if len(bi) else []

        def majority():
            # area-weighted share of hair among ALL faces within R (hair faces count as hair); only free faces change
            if not len(bi):
                return
            ish = (L2 == hair).astype(np.float64) * Q.area
            fr_ = np.array([ish[x].sum() / max(Q.area[x].sum(), 1e-12) for x in nb])
            L2[bi] = np.where(fr_ > 0.5, hair, skin)

        def pockets():
            sk = (L2 == skin)
            c3 = _comps(len(Q.F), fa, fb, sk)
            ca = np.bincount(c3[sk], weights=Q.area[sk], minlength=c3.max() + 1)
            # enclosed = every non-skin neighbour of the pocket is hair or a protected / kept face (sindoor at the
            # parting), and at least half of them are hair
            e1 = sk[fa] & ~sk[fb]; e2 = sk[fb] & ~sk[fa]
            pc = np.r_[c3[fa[e1]], c3[fb[e2]]]; nf = np.r_[fb[e1], fa[e2]]
            nh = np.bincount(pc, weights=(L2[nf] == hair).astype(float), minlength=len(ca))
            other = np.bincount(pc, weights=((L2[nf] != hair) & ~pq[nf]).astype(float), minlength=len(ca))
            pk = sk & (ca[c3] < pocket) & (other[c3] == 0) & (nh[c3] > 0) & (d <= reach + 0.6) & (upz > above) & ~pq
            nall = np.bincount(pc, minlength=len(ca)).astype(float)
            pk &= (nh[c3] >= 0.5 * nall[c3])
            L2[pk] = hair
            return float(Q.area[pk].sum())

        p0 = pockets()
        for _ in range(3):
            majority()
        p1 = pockets(); majority(); p2 = pockets()
        ch = L2 != Lq
        L[fi] = L2
        info.update(at=[round(float(x), 2) for x in centre], to_hair_mm2=round(float(Q.area[ch & (L2 == hair)].sum()), 2),
                    to_skin_mm2=round(float(Q.area[ch & (L2 == skin)].sum()), 2), pockets_mm2=round(p0 + p1 + p2, 2))
        reps.append(info)
        log(f"  hair wall: {info}")
    return L, reps


CORNER_IDS = dict(R=(133, 33), L=(362, 263))          # (inner, outer) eye-corner landmarks


def _resample(img, p0, ex, ey, T, S, order=0, cval=-1):
    """sample an image on the rectified eye grid: pixel = p0 + t ex + s ey (x, y order)."""
    X = p0[0] + T[None, :] * ex[0] + S[:, None] * ey[0]
    Y = p0[1] + T[None, :] * ex[1] + S[:, None] * ey[1]
    return ndi.map_coordinates(img, [Y, X], order=order, cval=cval, mode="constant")


def eye_corners(P, L, faces, K, protect=None, keep=None, length=0.6, width=0.42, taper=1.0, reach=0.45, ppm=100.0,
                kv=1.5, snap=0.15, fill=True, depth=0.35, detect_only=False, debug=None, log=print):
    """--parts corners: the DESIGNED eye-corner rule (owner circles, saree bride 2026-12-15: skin wedges at the lower
    inner and lower outer corners of both eyes, between the end of the upper lash and the lower lid).
    Per eye, in a rectified view along the eye axis (t along the eye from inner to outer corner, s down, `ppm` px/mm):
      corner C   = the landmark eye corner moved onto the deepest clay valley within `snap` mm (curvature < -kv 1/mm,
                   sigma 0.12: the lid-margin loop closes there); the landmark itself when no valley is that deep
      outline    = the convex hull of the eye paint (white + iris + lash) and both corners, plus the region under the
                   lash and above one cubic through the bottom of the open eye pinned at both corners (the lower lid
                   follows its own curve to the corner, never below the paint where the eye is open);
                   U(t) = lower edge of the lash, past the lash end a straight line down to the corner (a point)
      fill       = skin inside the outline and below the lash -> white (opened by 0.05 mm: no sub-resolution slivers)
      join       = a black taper along the outline's lower edge from each corner inward: `width` mm at C (>= 0.4
                   prints), 0 after `length` mm (0 = fill only): the lash end meets the lower lid in one clean point.
    detect_only: paint nothing, report the skin inside the closed outline per corner (the gate's "corner wedge").
    -> (labels, report list)."""
    from qa_az import render as RD
    import clay_lines as CL
    L = np.asarray(L).copy(); reps = []
    E = RD.EmbreeIds(P.V, P.F)
    for f in faces:
        sk, wh = K["skin"], K["white"]
        bk = int(f.get("hair_lab", K["black"]))                  # the label the eye black was painted with
        lm = f.get("landmarks_3d"); d = f.get("view_d")
        if lm is None or d is None:
            continue
        d = np.asarray(d, float)
        for side in ("R", "L"):
            iin, iout = CORNER_IDS[side]
            pts = [lm[i] for i in EYE[side] if lm[i] is not None]
            if lm[iin] is None or lm[iout] is None or len(pts) < 8:
                reps.append(dict(side=side, skipped="corner landmarks not on the mesh")); continue
            c_in, c_out = np.asarray(lm[iin]), np.asarray(lm[iout])
            elen = float(np.linalg.norm(c_out - c_in))
            centre = np.mean(pts, 0)
            hw = 0.5 * elen + reach + 0.6; hh = 0.45 * elen + 0.5
            ids, fr = RD.ortho(E, P, d, centre, hw, hh, ppm)
            ok = ids >= 0
            if ok.mean() < 0.5:
                reps.append(dict(side=side, skipped="eye not seen")); continue
            lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
            # clay curvature in the eye window (valley < 0)
            box = np.linalg.norm(P.cent - centre, axis=1) < hw + 0.5
            Q, bi = CL.crop(P, P.cent[box].min(0) - 0.01, P.cent[box].max(0) + 0.01)
            kap = np.zeros(len(P.F), np.float32); kap[bi] = CL.curvature(Q, 0.12)[0]
            kimg = np.where(ok, kap[np.clip(ids, 0, None)], 0.0)
            pi, po = RD.project(fr, c_in)[0], RD.project(fr, c_out)[0]
            ex = (po - pi) / max(np.linalg.norm(po - pi), 1e-9); ey = np.array([-ex[1], ex[0]])
            if ey[1] < 0:
                ey = -ey                                          # s grows DOWN the face
            p0 = pi
            Ln = np.linalg.norm(po - pi)
            T = np.arange(-reach * ppm - 0.4 * ppm, Ln + reach * ppm + 0.4 * ppm + 1)
            S = np.arange(-0.45 * elen * ppm, 0.45 * elen * ppm + 1)
            g = _resample(lab.astype(float), p0, ex, ey, T, S).astype(int)
            gk = _resample(kimg.astype(float), p0, ex, ey, T, S, order=1, cval=0.0)
            eye = (g == wh) | (g == bk)
            cc, nc = ndi.label(eye)
            if nc == 0:
                reps.append(dict(side=side, skipped="no eye paint")); continue
            wcnt = np.bincount(cc[g == wh], minlength=nc + 1); wcnt[0] = 0
            if wcnt.max() < 0.05 * ppm ** 2:
                reps.append(dict(side=side, skipped="no eye white")); continue
            em = cc == int(wcnt.argmax())
            W_ = em & (g == wh); B_ = em & (g == bk)
            cols_w = np.flatnonzero(W_.any(0))
            if len(cols_w) < 0.3 * ppm:
                reps.append(dict(side=side, skipped="eye white too small")); continue
            # the eye outline = the convex hull of the painted eye (white + iris + lash).  Where the lash runs past the
            # white at a corner, the hull edge from the lash tip to the white closes the corner; the skin inside it is the
            # wedge the owner circles.  (2-D closing could not: the corner is convex; 2026-12-15 face3.)
            from skimage.morphology import convex_hull_image
            Sg = np.broadcast_to(S[:, None], g.shape); Tg = np.broadcast_to(T[None, :], g.shape)
            # keep the eye paint within `reach` of the landmark corners (a brow or hair touching the lash is cut off)
            em &= (Tg >= -reach * ppm) & (Tg <= Ln + reach * ppm)
            em = _largest(em, must=W_)
            W_ = em & (g == wh); B_ = em & (g == bk)
            top_w = np.where(W_.any(0), np.where(W_, Sg, np.inf).min(0), np.inf)
            # columns between white columns with no white (a Pixar iris filling the whole opening): the top of the white
            # is interpolated, else the whole iris counted as lash and the fill went UNDER the eye (white tee 2026-12-15)
            # a white top in the LOWER half of the column's eye paint is the sliver under the iris, not the upper outline
            etop_ = np.where(em.any(0), np.where(em, Sg, np.inf).min(0), np.nan)
            ebot_ = np.where(em.any(0), np.where(em, Sg, -np.inf).max(0), np.nan)
            low_ = np.isfinite(top_w) & np.isfinite(etop_) & (top_w > etop_ + 0.5 * (ebot_ - etop_))
            top_w[low_] = np.inf
            cw_ = np.flatnonzero(np.isfinite(top_w))
            if len(cw_) >= 2:
                mid_ = np.arange(cw_[0], cw_[-1] + 1)
                top_w[mid_] = np.interp(mid_, cw_, top_w[cw_])
            lash = B_ & (Sg < top_w[None, :] - 0.02 * ppm)
            if lash.sum() < 0.02 * ppm ** 2:
                reps.append(dict(side=side, skipped="no lash")); continue
            # the corners: the landmark eye corners (texture), moved onto the deepest clay valley within `snap` mm (the
            # clay decides: the lid-margin loop closes there, see face2/eyes_kappa.jpg).  The hull is taken over the eye
            # paint AND both corners, so the wedge between the lash end, the white and the corner is inside it.
            cpts = []
            for tl in (0.0, Ln):
                j0 = int(np.argmin(np.abs(T - tl))); i0 = int(np.argmin(np.abs(S - 0.0)))
                r = int(round(snap * ppm))
                win = gk[max(i0 - r, 0):i0 + r + 1, max(j0 - r, 0):j0 + r + 1]
                yy_, xx_ = np.mgrid[:win.shape[0], :win.shape[1]]
                disk = (yy_ + max(i0 - r, 0) - i0) ** 2 + (xx_ + max(j0 - r, 0) - j0) ** 2 <= r * r
                wv_ = np.where(disk, win, 0.0)
                if wv_.min() < -kv:
                    k_ = np.unravel_index(int(wv_.argmin()), wv_.shape)
                    cpts.append((max(i0 - r, 0) + k_[0], max(j0 - r, 0) + k_[1], "clay"))
                else:
                    cpts.append((i0, j0, "landmark"))
            em_c = em.copy()
            for i_, j_, _ in cpts:
                em_c[i_, j_] = True
            hull = convex_hull_image(em_c)
            U = np.where(lash.any(0), np.where(lash, Sg, -np.inf).max(0), np.nan)
            okU = np.isfinite(U)
            Ui = np.interp(T, T[okU], U[okU])
            # past the end of the lash the upper outline runs straight from the lash tip down to the corner point, so the
            # eye closes in a point (not a block)
            jl0, jl1 = np.flatnonzero(okU)[[0, -1]]
            (ci0, cj0, _), (ci1, cj1, _) = cpts
            if cj0 < jl0:                                         # inner corner beyond the lash start
                seg = np.arange(cj0, jl0 + 1); Ui[seg] = np.interp(T[seg], [T[cj0], T[jl0]], [S[ci0] - 0.5, Ui[jl0]])
                Ui[:cj0] = np.inf
            if cj1 > jl1:                                         # outer corner beyond the lash end
                seg = np.arange(jl1, cj1 + 1); Ui[seg] = np.interp(T[seg], [T[jl1], T[cj1]], [Ui[jl1], S[ci1] - 0.5])
                Ui[cj1 + 1:] = np.inf
            # the lower lid near the corners follows the lid's own curve, not the hull's straight chord: one cubic through
            # the bottom of the open eye (columns open > 45 % of the widest) pinned at the two corners, never more than
            # 0.05 mm below the paint where the eye is open (the lower lid rim stays skin)
            opn = em & ~lash
            bot = np.where(opn.any(0), np.where(opn, Sg, -np.inf).max(0), np.nan)
            topo = np.where(opn.any(0), np.where(opn, Sg, np.inf).min(0), np.nan)
            hgt = bot - topo; full = np.isfinite(hgt) & (hgt > 0.45 * np.nanmax(hgt))
            if full.sum() >= 6:
                tc_ = [T[cpts[0][1]], T[cpts[1][1]]]; sc_ = [S[cpts[0][0]], S[cpts[1][0]]]
                w_ = np.r_[np.ones(int(full.sum())), [2.0 * full.sum()] * 2]
                co = np.polyfit(np.r_[T[full], tc_], np.r_[bot[full], sc_], 3, w=w_)
                Dc = np.polyval(co, T)
                Dc = np.where(np.isfinite(bot) & full, np.minimum(Dc, bot), Dc)   # no sliver under the open eye (mala)
                inside = (T >= min(tc_)) & (T <= max(tc_))
                hull = hull | (inside[None, :] & (Sg > Ui[None, :]) & (Sg <= Dc[None, :]))
            H = np.where(hull.any(0), np.where(hull, Sg, -np.inf).max(0), np.nan)
            cols = np.flatnonzero(hull.any(0))
            cor = dict(inner=(float(T[cols[0]]), float(Ui[cols[0]])), outer=(float(T[cols[-1]]), float(Ui[cols[-1]])))
            fill_m = hull & (g == sk) & (Sg > Ui[None, :])
            join = np.zeros_like(fill_m)
            if length > 0:
                for end, sgn in (("inner", -1), ("outer", +1)):
                    tc = cor[end][0]
                    u = np.abs(T - tc) / ppm
                    inward = (T <= tc) if sgn > 0 else (T >= tc)
                    wv = np.where(inward & (u <= length) & np.isfinite(H), width * np.clip(1 - u / length, 0, 1) ** taper, 0.0) * ppm
                    Hn = np.nan_to_num(H, nan=-1e9)
                    # inside the outline only (from its lower edge up): nothing black spills below the eye
                    join |= (Sg <= Hn[None, :]) & (Sg >= Hn[None, :] - wv[None, :]) & (wv[None, :] > 0) & (Sg > Ui[None, :])
                join &= (g == sk) | (g == wh)
                # only join pieces that touch the lash / iris black (white tee: loose black specks at the lower corners)
                lj, nj = ndi.label(join | B_, structure=np.ones((3, 3)))
                keep_j = np.unique(lj[B_]); join &= np.isin(lj, keep_j[keep_j > 0])
            # the fill is printed: nothing thinner than ~0.1 mm (sub-resolution slivers along the lid)
            fill_m = ndi.binary_opening(fill_m, iterations=max(int(round(0.05 * ppm)), 1)) if fill_m.any() else fill_m
            fill_m &= ~join
            # per corner wedge area (the gate number): skin inside the closed outline within 0.3 eye of each corner
            q = []
            for end in ("inner", "outer"):
                near_c = np.abs(T - cor[end][0])[None, :] < 0.3 * Ln
                q.append(round(float((fill_m & near_c).sum()) / ppm ** 2, 3))
            rp = dict(side=side, eye_mm=round(elen, 2), corner_t_mm=[round(cor["inner"][0] / ppm, 2), round((cor["outer"][0] - Ln) / ppm, 2)],
                      wedge_inner_mm2=q[0], wedge_outer_mm2=q[1], fill_mm2=round(float(fill_m.sum()) / ppm ** 2, 3),
                      join_mm2=round(float(join.sum()) / ppm ** 2, 3), corner_from=[c_[2] for c_ in cpts],
                      at_inner=[round(float(x), 3) for x in c_in], at_outer=[round(float(x), 3) for x in c_out])
            D = H
            reps.append(rp)
            log(f"  eye corners {side}: {rp}")
            if debug:
                from PIL import Image
                im = np.full(g.shape + (3,), 200, np.uint8)
                im[g == sk] = (230, 186, 168); im[g == bk] = (20, 20, 20); im[g == wh] = (255, 255, 255)
                im[fill_m] = (120, 200, 255); im[join] = (255, 0, 0)
                for t_i in range(len(T)):
                    for yv, col in ((D[t_i], (0, 160, 0)), (Ui[t_i], (200, 0, 200))):
                        if not np.isfinite(yv):
                            continue
                        si = int(round(yv - S[0]))
                        if 0 <= si < len(S):
                            im[si, t_i] = col
                kk = np.clip(-gk / 3, 0, 1)
                kim = (255 - 255 * np.stack([kk, kk, 0 * kk], -1)).astype(np.uint8)
                Path(debug).mkdir(parents=True, exist_ok=True)
                Image.fromarray(np.concatenate([im, kim], 0)).resize((im.shape[1] * 2, im.shape[0] * 2 * 2), Image.NEAREST).save(
                    Path(debug) / f"corner_{len(reps)}_{side}.png")
            if detect_only:
                continue
            # back to the eye view: every pixel -> (t, s) -> masks; then paint the mesh faces seen there
            yy, xx = np.mgrid[:ids.shape[0], :ids.shape[1]]
            rel = np.stack([xx - p0[0], yy - p0[1]], -1)
            ti = np.round(rel @ ex - T[0]).astype(int); si = np.round(rel @ ey - S[0]).astype(int)
            inn = (ti >= 0) & (ti < len(T)) & (si >= 0) & (si < len(S))
            def back(m):
                o = np.zeros(ids.shape, bool); o[inn] = m[si[inn], ti[inn]]; return o
            shp = []
            if fill:
                shp.append((back(fill_m), wh, f"eye_{side}_cornerfill_white"))
            if length > 0:
                shp.append((back(join), bk, f"eye_{side}_cornerjoin"))
            pr = protect if protect is not None else np.zeros(len(P.F), bool)
            gd = keep if keep is not None else None
            fr["ppm"] = ppm
            _lift(P, fr, ids, ok, shp, L, pr, depth, None, gd)
    return L, reps


def mesh_smooth(P, L0, L_new, protect, sigma=0.15, drift=0.2, reach=1.0, log=print):
    """the lifted edges are stair-stepped where the surface is oblique to the view: smooth them ON THE MESH
    (scripts/auto/edge_lock.smooth_pairs: heat-smoothed signed distance), only near what this tool repainted."""
    import edge_lock as ELK
    from scipy.spatial import cKDTree
    ch = np.flatnonzero(L_new != L0)
    if not len(ch):
        return L_new
    lo, hi = P.cent[ch].min(0) - 3, P.cent[ch].max(0) + 3
    box = np.flatnonzero(((P.cent >= lo) & (P.cent <= hi)).all(1))
    from qa_az.core import Part
    vid, inv = np.unique(P.F[box].ravel(), return_inverse=True)
    Q = Part(P.V[vid], inv.reshape(-1, 3), L_new[box])
    c = ELK.Ctx(Q)
    near = np.isfinite(cKDTree(P.cent[ch]).query(Q.cent, distance_upper_bound=reach)[0])
    Ls = ELK.smooth_pairs(c, Q.L.copy(), near, band=0.6, sigma=sigma, drift=drift)
    out = L_new.copy(); out[box] = Ls
    log(f"  on-mesh smoothing: {int((out != L_new).sum())} faces, {P.area[out != L_new].sum():.2f} mm2")
    return out


def run(P, rgb, names, style="semi_real", parts=("hair", "brows", "eyes", "teeth"), a=None, log=print, debug=None):
    from qa_az import render as RD
    K = {n: names.index(n) for n in ("skin", "black", "white") if n in names}
    K0 = K
    if len(K) < 3:
        raise SystemExit("face_features: the palette needs skin, black and white")
    det, mp = _detector()
    E = RD.EmbreeIds(P.V, P.F)
    L_new = P.L.copy(); protect = np.zeros(len(P.F), bool)
    labf = colorspace.srgb_to_lab(np.asarray(rgb, np.float64)).astype(np.float64)
    GATES.clear()
    report = dict(faces=[])
    for i, f in enumerate(find_faces(RD, E, P, rgb, det, mp, log)):
        ppm = a.ppm
        got = face_view(RD, E, P, rgb, det, mp, f, ppm)
        if got is None:
            report["faces"].append(dict(at=f["p"].tolist(), status="landmarks not found at zoom")); log(f"  face {i}: landmarks not found at zoom"); continue
        img, ids, fr, Lm, yaw = got
        ok = ids >= 0
        sane, why = face_sane(img, ids, Lm)
        if not sane:
            # a hand or a knee read as a face (teal bust, gown groom 2026-12-15): nothing is painted there
            report["faces"].append(dict(at=f["p"].tolist(), status=f"rejected: not a face ({why})")); log(f"  face {i}: rejected, not a face ({why})"); continue
        if getattr(a, "flat_texture", False):
            # design from the texture itself, not the shaded render: shading darkened the oblique temple, and the brow
            # darkness test then grew the brow tail down the temple (saree bride 2026-12-15)
            img = np.full(ids.shape + (3,), 235, np.uint8); img[ok] = np.clip(rgb[ids[ok]], 0, 255).astype(np.uint8)
        lab_img = np.where(ok, L_new[np.clip(ids, 0, None)], -1)
        rep = dict(at=[round(float(x), 2) for x in f["p"]], iod_mm=round(f["iod"], 2), view_yaw=yaw)
        K = dict(K0)
        shapes = design_face(img, lab_img, ok, Lm, ppm, K, style, parts, a, rep)
        rep.update(hair_lab=int(K["black"]), skin_lab=int(K["skin"]), up=[round(float(x), 5) for x in fr["u"]],
                   view_d=[round(float(x), 5) for x in fr["d"]], view_centre=[round(float(x), 4) for x in fr["centre"]],
                   landmarks_3d=_landmarks_3d(P, ids, Lm))
        n_set = _lift(P, fr, ids, ok, shapes, L_new, protect, a.depth, labf)
        if "hair" in parts:                                     # the temples: two more views, hairline only
            for dy in (-45, 45):
                img2, ids2, fr2 = _tex_render(RD, E, P, rgb, RD.view_dir(yaw + dy, 0), fr["centre"], fr["half_w"], fr["half_h"], ppm)
                ok2 = ids2 >= 0
                if getattr(a, "flat_texture", False):
                    img2 = np.full(ids2.shape + (3,), 235, np.uint8); img2[ok2] = np.clip(rgb[ids2[ok2]], 0, 255).astype(np.uint8)
                lab2 = np.where(ok2, L_new[np.clip(ids2, 0, None)], -1)
                Lab2 = colorspace.srgb_to_lab(img2.reshape(-1, 3)).astype(np.float64).reshape(img2.shape)
                prot2 = np.zeros(ids2.shape, bool); prot2[ok2] = protect[ids2[ok2]]
                shp2, info2 = hairline(Lab2, lab2, ok2, K["skin"], K["black"], ppm, a, a.sigma * ppm,
                                       keep_out=ndi.binary_dilation(prot2, iterations=max(int(0.3 * ppm), 1)))
                rep[f"hairline_yaw{dy:+d}"] = info2
                n_set += _lift(P, fr2, ids2, ok2, shp2, L_new, None, a.depth, labf, protect)
        rep["faces_painted"] = n_set
        report["faces"].append(rep)
        log(f"  face {i}: " + "; ".join(f"{k} {v}" for k, v in rep.items() if k not in ("at", "landmarks_3d", "up", "view_d", "view_centre")))
        if debug:
            from PIL import Image
            ov = img.copy()
            for mask, lab, tag in shapes:
                edge = mask & ~ndi.binary_erosion(mask)
                ov[edge] = (0, 255, 0) if lab == K["black"] else (255, 0, 255)
            Path(debug).mkdir(parents=True, exist_ok=True); Image.fromarray(ov).save(Path(debug) / f"face{i}.jpg", quality=90)
    if a.mesh_smooth:
        sm = mesh_smooth(P, P.L, L_new, protect, sigma=a.mesh_sigma, drift=a.mesh_drift, log=log)
        protect |= (sm != L_new) & False
        L_new = sm
    return L_new, protect, report


def prerefine(inp, tmp, a, log=print):
    """Triangles on a face that are longer than --refine-edge are split (conforming 1 -> 4, surface unchanged) BEFORE the
    design is painted: a 2.5 mm iris on 0.2-0.3 mm triangles comes out as a polygon with spikes, and no edge smoothing
    brings the circle back (saree bride, 307 k faces).  The proven decal_refine step, done automatically.
    -> path of the refined npz, or None when nothing needed refining."""
    import clay_parts as CP
    import decal_refine as DR
    from qa_az import render as RD
    P = CP.load_part(inp)
    z = np.load(inp)
    rgb = (z["frgb"] if "frgb" in z.files else z["rgb"]).astype(np.float64)
    det, mp = _detector()
    found = find_faces(RD, RD.EmbreeIds(P.V, P.F), P, rgb, det, mp, log=lambda *_: None)
    if not found:
        return None
    V, F = P.V.copy(), P.F.copy()
    par = np.arange(len(F))
    n0 = len(F)
    for level in range(a.refine_levels):
        tri = V[F]; cent = tri.mean(1)
        el = np.maximum.reduce([np.linalg.norm(tri[:, i] - tri[:, (i + 1) % 3], axis=1) for i in range(3)])
        sel = np.zeros(len(F), bool)
        for f in found:
            sel |= np.linalg.norm(cent - f["p"], axis=1) < a.refine_reach * f["iod"]
        sel &= el > a.refine_edge
        if sel.sum() < 50 or sel.sum() > 700_000:
            break
        V, F, _, par = DR.refine(V, F, np.zeros(len(F), np.int8), par, sel)
    if len(F) == n0:
        return None
    keep = {}
    vk = "v" if "v" in z.files else "vertices"; fk = "f" if "f" in z.files else "faces"
    for k in z.files:
        v = z[k]
        keep[k] = v[par] if (k not in (vk, fk) and getattr(v, "shape", None) and len(v) == n0) else v
    keep[vk] = V.astype(z[vk].dtype); keep[fk] = F.astype(z[fk].dtype)
    if "parent" not in z.files:
        keep["parent"] = par
    a.refine_parent = par                                        # refined face -> IN face (for --keep-*)
    np.savez(tmp, **keep)
    log(f"  refined the faces: {n0} -> {len(F)} triangles (edges > {a.refine_edge} mm within {a.refine_reach} eye distances)")
    return tmp


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--palette", required=True)
    ap.add_argument("--style", default="semi_real", choices=["semi_real", "pixar"])
    ap.add_argument("--parts", default="hair,brows,eyes,teeth",
                    help="hair (texture hairline), wall (sculpted hair wall painted skin -> hair), brows, eyes, corners "
                         "(designed eye-corner closure, see --corner-*), teeth")
    ap.add_argument("--ppm", type=float, default=40.0)
    ap.add_argument("--corner-length", type=float, default=0.6, help="eye corners: black join along the lower lid, mm (0 = fill only)")
    ap.add_argument("--corner-width", type=float, default=0.42, help="eye corners: join width at the corner, mm (>= 0.4 prints)")
    ap.add_argument("--corner-taper", type=float, default=1.0, help="eye corners: taper exponent of the join (1 = straight)")
    ap.add_argument("--corner-reach", type=float, default=0.45, help="eye corners: the corner may sit this far from the landmark corner, mm")
    ap.add_argument("--corner-ppm", type=float, default=100.0, help="eye corners: px per mm of the rectified eye view")
    ap.add_argument("--no-corner-fill", action="store_true", help="eye corners: do not fill the skin inside the closed outline")
    ap.add_argument("--wall-reach", type=float, default=1.2, help="hair wall: skin this near the hair may turn hair, mm")
    ap.add_argument("--wall-deg", type=float, default=18.0, help="hair wall: normal deviation from the smoothed surface, deg")
    ap.add_argument("--wall-sr", type=float, default=1.2, help="hair wall: smoothing radius of the reference surface, mm")
    ap.add_argument("--wall-smooth", type=float, default=0.15, help="hair wall: majority-smoothing radius, mm (0.30 left a skin tooth)")
    ap.add_argument("--wall-lean", type=float, default=0.0, help="hair wall: + only faces leaning toward the hair, - away, 0 off")
    ap.add_argument("--wall-pocket", type=float, default=2.5, help="hair wall: fill skin pockets enclosed by hair below this, mm2")
    ap.add_argument("--sigma", type=float, default=0.12, help="edge smoothing of every shape, mm")
    ap.add_argument("--lash-max", type=float, default=0.75, help="mm, widest texture-following lash")
    ap.add_argument("--lash", type=float, default=0.45, help="upper lash width, mm (0.40-0.50 prints; thinner vanishes)")
    ap.add_argument("--min-w", type=float, default=0.45, help="minimum brow width, mm")
    ap.add_argument("--brow-min-dl", type=float, default=6.0, help="a texture brow must be this much darker (L) than the skin around")
    ap.add_argument("--mouth-open", type=float, default=0.8, help="teeth only when the mouth opening is at least this, mm")
    ap.add_argument("--brow-w", type=float, default=0.095, help="least brow thickness as a share of the eye distance")
    ap.add_argument("--depth", type=float, default=0.6, help="paint faces up to this far behind the front surface, mm")
    ap.add_argument("--brow-shape", default="texture", choices=["texture", "band"],
                    help="texture (default, owner 2026-12-15: brows and lashes follow the texture) or a designed band")
    ap.add_argument("--lash-shape", default="texture", choices=["texture", "band"])
    ap.add_argument("--hair-band", type=float, default=1.2, help="hairline: faces this near the skin|hair edge may change, mm")
    ap.add_argument("--mesh-sigma", type=float, default=0.25); ap.add_argument("--mesh-drift", type=float, default=0.35)
    ap.add_argument("--mesh-smooth", action="store_true", help="old per-face smoothing of the painted edges (edge_cut replaces it)")
    ap.add_argument("--no-clay-snap", action="store_true", help="do not move the face edges to the clay valleys (clay_snap.py)")
    ap.add_argument("--no-cut", action="store_true", help="do not cut the triangles along the smoothed edges (edge_cut.py)")
    ap.add_argument("--face-reach", type=float, default=2.6, help="snap and cut within this many eye distances of a face")
    ap.add_argument("--refine-edge", type=float, default=0.09, help="split face triangles longer than this, mm (0 = off)")
    ap.add_argument("--refine-levels", type=int, default=2); ap.add_argument("--refine-reach", type=float, default=1.7)
    ap.add_argument("--report"); ap.add_argument("--debug")
    ap.add_argument("--brow-clay", action="store_true", help="let clay_snap move the brow edge to the clay pad (smooth pads only)")
    ap.add_argument("--flat-texture", action="store_true", help="design brows/lashes/hairline from the unshaded texture (no view shading)")
    ap.add_argument("--brow-facing", type=float, default=-0.45, help="brows only on faces facing the view at least this "
                    "(smoothed normal . view dir); -0.15 keeps the brow tail whole where the temple turns away")
    ap.add_argument("--brow-hair-gap", type=float, default=0.0, help="mm of skin kept between a brow and the hair (0 = off)")
    ap.add_argument("--snap-reach", type=float, default=0.9, help="clay_snap: an edge may move this far (mm) to reach a valley")
    ap.add_argument("--snap-min-valley", type=float, default=0.6, help="clay_snap moves a colour pair only if this share of its new edge is on a valley")
    ap.add_argument("--keep-labels", help="comma list of palette names (e.g. gold,red,green) whose faces stay EXACTLY as in "
                    "IN: jewellery, bindi, sindoor.  No step paints them, none paints into them; restored by parent at the end")
    ap.add_argument("--keep-mask", help=".npy, bool per IN face: these faces stay exactly as in IN")
    ap.add_argument("--keep-ring", type=float, default=0.4, help="mm: clay_snap / edge_cut leave faces this near kept faces alone")
    a = ap.parse_args(argv)
    global PROTECT_BROWS, KEEP, BROW_FACING
    BROW_FACING = a.brow_facing
    PROTECT_BROWS = not a.brow_clay
    import clay_parts as CP
    from qa_az.core import Palette
    t0 = time.time()
    names = list(Palette.parse(a.palette).names)
    z_in = np.load(a.inp)
    lk_in = [k for k in z_in.files if k.lower() == "l"][0]
    L_in = z_in[lk_in].astype(np.int64); n_in = len(L_in)
    keep_ids = [names.index(n) for n in a.keep_labels.split(",")] if a.keep_labels else []
    keep_in = np.isin(L_in, keep_ids) if keep_ids else np.zeros(n_in, bool)
    if a.keep_mask:
        km = np.load(a.keep_mask).astype(bool)
        if len(km) != n_in:
            raise SystemExit(f"face_features: --keep-mask has {len(km)} faces, IN has {n_in}")
        keep_in |= km
    z_in.close()
    tmp = None
    a.refine_parent = None
    if a.refine_edge > 0:
        tmp = prerefine(a.inp, str(a.out) + ".refined.tmp.npz", a)
        if tmp:
            a.inp = tmp
    par_in = a.refine_parent if a.refine_parent is not None else np.arange(n_in)
    KEEP = keep_in[par_in] if keep_in.any() else None
    P = CP.load_part(a.inp)
    z = np.load(a.inp)
    rgb = (z["frgb"] if "frgb" in z.files else z["rgb"]).astype(np.float64)
    L, protect, rep = run(P, rgb, names, a.style, tuple(a.parts.split(",")), a, debug=a.debug)
    keep = {k: z[k] for k in z.files}
    lk = [k for k in z.files if k.lower() == "l"][0]
    if "protect" in keep:
        protect |= keep["protect"].astype(bool)
    keep[lk] = L.astype(z[lk].dtype); keep["protect"] = protect
    faces = [f for f in rep["faces"] if "iod_mm" in f]
    if faces and not (a.no_clay_snap and a.no_cut and not {"wall", "corners"} & set(a.parts.split(","))):
        import clay_snap as CS
        import edge_cut as EC
        V_, F_ = P.V, P.F
        zone = np.zeros(len(F_), bool)
        for f in faces:
            zone |= np.linalg.norm(P.cent - np.asarray(f["at"]), axis=1) < a.face_reach * f["iod_mm"]
        if KEEP is not None and KEEP.any():
            # kept faces and a ring round them are not snapped or cut (restore_keep makes it exact afterwards)
            from scipy.spatial import cKDTree
            kz = np.flatnonzero(KEEP & zone)
            if len(kz):
                zi = np.flatnonzero(zone)
                d_, _ = cKDTree(P.cent[kz]).query(P.cent[zi], distance_upper_bound=a.keep_ring)
                zone[zi[np.isfinite(d_)]] = False
            zone &= ~KEEP
        L = L.astype(np.int64)
        fix_only = not ({"hair", "brows", "eyes", "teeth"} & set(a.parts.split(",")))
        if not a.no_clay_snap:
            # designed shapes (iris, lash, catchlight, teeth outline) have no clay line: nothing within 1 mm of them is
            # snapped, except the skin|white edge (eye corners, tooth row), which goes to the lid / lip valley
            from scipy.spatial import cKDTree
            pr = np.flatnonzero(protect & zone)
            near = np.isfinite(cKDTree(P.cent[pr]).query(P.cent, distance_upper_bound=1.0)[0]) if len(pr) else np.zeros(len(F_), bool)
            L, srep = CS.snap_region(V_, F_, L, zone & ~near, min_valley=a.snap_min_valley, reach=a.snap_reach)
            sk, wh = names.index("skin"), names.index("white")
            if near.any():
                L, srep2 = CS.snap_region(V_, F_, L, zone & near & ~protect & np.isin(L, (sk, wh)), pairs={tuple(sorted((sk, wh)))}, reach=0.5)
                srep = srep + [dict(r, where="beside designed shapes") for r in srep2]
            rep["clay_snap"] = srep; keep[lk] = L.astype(z[lk].dtype)
        if "wall" in a.parts.split(","):
            L, rep["hair_wall"] = hair_wall(P, L, faces, protect, KEEP, reach=a.wall_reach, deg=a.wall_deg, sr=a.wall_sr,
                                            smooth_r=a.wall_smooth, pocket=a.wall_pocket, lean=a.wall_lean)
            keep[lk] = L.astype(z[lk].dtype)
        if "corners" in a.parts.split(","):
            Kc = {n: names.index(n) for n in ("skin", "black", "white")}
            L, rep["eye_corners"] = eye_corners(P, L, faces, Kc, protect, KEEP, length=a.corner_length, width=a.corner_width,
                                                taper=a.corner_taper, reach=a.corner_reach, ppm=a.corner_ppm,
                                                fill=not a.no_corner_fill, debug=a.debug)
            keep[lk] = L.astype(z[lk].dtype)
        if fix_only:
            # a fix on accepted paint (wall / corners only): cut only round what this run changed, leave the rest as is
            from scipy.spatial import cKDTree
            chg = np.flatnonzero(L != P.L)
            zone &= np.isfinite(cKDTree(P.cent[chg]).query(P.cent, distance_upper_bound=0.5)[0]) if len(chg) else False
        if not a.no_cut:
            nF = len(F_)
            # pass 1: take out the triangle / pixel staircase everywhere (small, cannot leave a valley: drift 0.12 mm);
            # pass 2: the real smoothing, pinned where the edge lies in a clay valley
            V1, F1, L1, par1 = EC.cut_region(V_, F_, L, zone, sigma=0.10, drift=0.12, band=0.4, valley_k0=0)
            V2, F2, L2, par = EC.cut_region(V1, F1, L1, zone[par1])
            par = par1[par]
            for k in list(keep):
                v = keep[k]
                if k not in ("v", "f") and getattr(v, "shape", None) and len(v) == nF:
                    keep[k] = v[par]
            vk = "v" if "v" in z.files else "vertices"; fk = "f" if "f" in z.files else "faces"
            keep[vk] = V2.astype(z[vk].dtype); keep[fk] = F2.astype(z[fk].dtype); keep[lk] = L2.astype(z[lk].dtype)
            keep["parent"] = z["parent"][par] if "parent" in z.files and len(z["parent"]) == nF else par
            par_in = par_in[par]
            rep["faces_out"] = int(len(F2))
    if keep_in.any():
        lk2 = [k for k in keep if k.lower() == "l"][0]
        Lr, nres = restore_keep(keep[lk2].astype(np.int64), L_in, par_in, keep_in, keep_ids)
        keep[lk2] = Lr.astype(keep[lk2].dtype)
        keep["protect"] = keep["protect"].astype(bool) | keep_in[par_in]
        rep["keep"] = dict(labels=a.keep_labels, in_faces=int(keep_in.sum()), restored_faces=nres)
        print(f"  keep: {int(keep_in.sum())} IN faces kept exactly; {nres} output faces restored")
    np.savez(a.out, **keep)
    if tmp:
        z.close(); Path(tmp).unlink(missing_ok=True)
    rep["seconds"] = round(time.time() - t0, 1); rep["changed_faces"] = int((L != P.L).sum())
    print(f"{a.out}: {len(rep['faces'])} faces, {rep['changed_faces']} mesh faces repainted, {rep['seconds']} s")
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
