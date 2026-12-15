"""face_gate.py: a pass/fail GATE for the three face faults the owner circled on 2026-12-15 (reusable, any figurine).

  wall     pale hair-wall rim: skin-painted sculpted hair wall next to the hair body (face_features.wall_faces:
           skin within 1.2 mm of the main hair whose normal deviates > 18 deg from the 1.2 mm-smoothed surface,
           connected to the hair edge, above the eye line).  A piece >= --wall-min mm2 is a finding.
  corner   skin wedge at an eye corner: skin inside the closed eye outline (convex hull of white + iris + lash and the
           clay-snapped landmark corners, below the lash), within 0.3 eye of the corner (face_features.eye_corners,
           detect only).  >= --corner-min mm2 is a finding.
  eye      skin inside the SCULPTED eye opening (added 2026-12-15): the almond between the lid margins is traced on
           the clay by scripts/eye_opening.py (never from the paint), the non-eye colour inside it is measured.
           >= --eye-min mm2 (0.15 = one nozzle dot) is a finding.  The corner check above closes the hull of the PAINT,
           so a white that fills only the cornea (couple bust groom r3c / r3d) had no wedge and passed.  White on the
           lids is reported as a non-printable finding (the printed teal bust has some).  --style pixar: report only.
  brow     ragged brow tail: in the face view, (a) brow-coloured fragments within 0.6 mm of the brow's outer third
           that are not part of the brow or the hair body, (b) the brow's outline off its own 0.1 mm-smoothed outline
           in the outer third, (c) a brow that runs into the hair body.
The faces are found with MediaPipe on the texture (frgb / rgb) when the npz has one, else on the paint itself.
usage: python scripts/qa/face_gate.py MESH.npz --palette "skin=#..,black=#..,white=#..,..." [--out F.json]
           [--wall-min 0.25] [--corner-min 0.04] [--brow-min 0.04] [--eye-min 0.15] [--no-eyes] [--style semi_real|pixar]
           [--exclude glasses.npy]
Exit 1 when any finding is printable (FAIL).  Findings carry `at` (mm, mesh frame), `area_mm2`, `spread_mm`, `type`.

STATUS 2026-12-15: REPORT ONLY, not a pass/fail gate yet.  On the 47 owner face circles it hits 24/47 (brow 11/12, eye
4/11, hairline 7/22, lash 2/2); with the old checks + clay lines 45/47 (was 44/47).  But it FAILS every figurine with a
face (27/27 circle meshes): brow_tail fires on almost every brow (0.025-0.07 mm2, fixed brows not lower than circled
ones) and hair_wall_rim finds 10-48 mm2 along whole hairlines of the gown couple and football (one big piece whose
centre + spread "hits" circles far away).  It DOES separate the saree bride rounds: face2 (wall + corners + brows) ->
face3 (corners + brows) -> corner rule A/B/C (brows only).  Next: wall pieces as sample points (not one centre),
brow roughness per mm of outline, thresholds calibrated on the accepted set.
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


def hair_label(img, lab_img, ok, sk, wh, bk):
    import colorspace
    Lab = colorspace.srgb_to_lab(img.reshape(-1, 3)).astype(np.float64).reshape(img.shape)
    dk = ok & (Lab[..., 0] < 30) & ~np.isin(lab_img, [sk, wh])
    if dk.sum() > 300:
        cnt = np.bincount(lab_img[dk]); top = int(cnt.argmax())
        if top != bk and cnt[top] > 0.6 * dk.sum():
            return top
    return bk


def brow_findings(P, ids, fr, lab_img, ok, Lm, hb, ppm, iod, sk, log=print):
    import face_features as FF
    out = []
    iod_px = iod * ppm
    hair = ok & (lab_img == hb)
    labh, nh = ndi.label(hair)
    big = np.zeros_like(hair)
    if nh:
        ar = np.bincount(labh.ravel()); ar[0] = 0
        big = np.isin(labh, np.flatnonzero(ar >= (3.0 * ppm) ** 2))
    mid_x = (Lm[FF.EYE["R"]].mean(0)[0] + Lm[FF.EYE["L"]].mean(0)[0]) / 2
    for side in ("R", "L"):
        poly = FF._poly_mask(ids.shape, Lm[FF.BROW[side]])
        eyes = ndi.binary_dilation(FF._poly_mask(ids.shape, Lm[FF.EYE[side]]), iterations=max(int(0.05 * iod_px), 1))
        reg = ndi.binary_dilation(poly, iterations=max(int(0.15 * iod_px), 2)) & ok & ~eyes
        bm = reg & hair
        if bm.sum() < 0.05 * ppm ** 2:
            continue
        main = FF._largest(bm, must=poly)
        # brow runs into the hair body: the brow's component in the whole hair mask is a big hair body
        comp_id = np.unique(labh[main & (labh > 0)])
        merged = bool(np.isin(comp_id, np.unique(labh[big & (labh > 0)])).any()) if big.any() else False
        bl = Lm[FF.BROW[side]]
        outer = bl[np.argmax(np.abs(bl[:, 0] - mid_x))]; inner = bl[np.argmin(np.abs(bl[:, 0] - mid_x))]
        ax = (outer - inner); Lb = max(np.linalg.norm(ax), 1.0); ax /= Lb
        yy, xx = np.mgrid[:ids.shape[0], :ids.shape[1]]
        tt = ((xx - inner[0]) * ax[0] + (yy - inner[1]) * ax[1]) / Lb
        tail = tt > 0.62
        # (b) outline roughness in the tail: brow vs its own smoothed shape
        sd = ndi.distance_transform_edt(main) - ndi.distance_transform_edt(~main)
        sm = ndi.gaussian_filter(sd, 0.1 * ppm) > 0
        rough = (main ^ sm) & tail
        r_mm2 = float(rough.sum()) / ppm ** 2
        # (a) fragments beside the tail: brow-coloured pieces that are neither the brow nor the hair body
        near = ndi.binary_dilation(main & tail, iterations=max(int(0.6 * ppm), 1)) & ok
        frag = near & hair & ~main & ~big
        lf, nf = ndi.label(frag)
        frs = []
        for k in range(1, nf + 1):
            m = lf == k; a = float(m.sum()) / ppm ** 2
            if a >= 0.01:
                frs.append((a, m))
        ys_, xs_ = np.nonzero(main & tail)
        if not len(xs_):
            continue
        j = int(np.argmax(tt[ys_, xs_])); px = (ys_[j], xs_[j])
        at = P.cent[ids[px]] if ids[px] >= 0 else None
        info = dict(side=side, tail_rough_mm2=round(r_mm2, 3), fragments=len(frs), fragments_mm2=round(sum(a for a, _ in frs), 3),
                    runs_into_hair=merged)
        log(f"  brow {side}: {info}")
        a_tot = r_mm2 + sum(a for a, _ in frs)
        if at is None or (a_tot < 0.01 and not merged):
            continue
        out.append(dict(type="brow_tail", at=[round(float(x), 3) for x in at], area_mm2=round(a_tot, 3),
                        spread_mm=round(0.4 * Lb / ppm, 2), **info))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mesh"); ap.add_argument("--palette", required=True); ap.add_argument("--out")
    ap.add_argument("--wall-min", type=float, default=0.25); ap.add_argument("--corner-min", type=float, default=0.04)
    ap.add_argument("--brow-min", type=float, default=0.04); ap.add_argument("--ppm", type=float, default=50.0)
    ap.add_argument("--eye-min", type=float, default=0.15); ap.add_argument("--no-eyes", action="store_true")
    ap.add_argument("--style", default="semi_real"); ap.add_argument("--exclude", help="bool per face: glasses, hidden in the eye trace")
    ap.add_argument("--no-wall", action="store_true"); ap.add_argument("--no-corners", action="store_true"); ap.add_argument("--no-brows", action="store_true")
    a = ap.parse_args(argv)
    import clay_parts as CP
    import face_features as FF
    from qa_az import render as RD
    from qa_az.core import Palette
    t0 = time.time()
    pl = Palette.parse(a.palette); names = list(pl.names); hexes = list(pl.hexes)
    K = {n: names.index(n) for n in ("skin", "black", "white") if n in names}
    if len(K) < 3:
        raise SystemExit("face_gate: the palette needs skin, black and white")
    P = CP.load_part(a.mesh); z = np.load(a.mesh)
    L = P.L.astype(np.int64)
    src = "texture"
    if "frgb" in z.files or "rgb" in z.files:
        rgb = (z["frgb"] if "frgb" in z.files else z["rgb"]).astype(np.float64)
        if len(rgb) != len(L):
            rgb = None
    else:
        rgb = None
    if rgb is None:
        pal = np.array([[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in hexes], float)
        rgb = pal[np.clip(L, 0, len(pal) - 1)]; src = "paint"
    det, mp = FF._detector()
    E = RD.EmbreeIds(P.V, P.F)
    found = FF.find_faces(RD, E, P, rgb, det, mp, log=print)
    findings = []; faces_rep = []
    for i, f in enumerate(found):
        got = FF.face_view(RD, E, P, rgb, det, mp, f, a.ppm)
        if got is None:
            faces_rep.append(dict(at=f["p"].tolist(), status="no landmarks at zoom")); continue
        img, ids, fr, Lm, yaw = got
        # a hand or a knee is not a face (face_features.face_sane: eyes level, nose below, eyes unlike the skin)
        sane, why = FF.face_sane(img, ids, Lm)
        if not sane:
            faces_rep.append(dict(at=f["p"].tolist(), status=f"rejected: not a face ({why})")); print(f"  face {i}: rejected ({why})"); continue
        ok = ids >= 0
        lab_img = np.where(ok, L[np.clip(ids, 0, None)], -1)
        hb = hair_label(img, lab_img, ok, K["skin"], K["white"], K["black"])
        fd = dict(at=[float(x) for x in f["p"]], iod_mm=float(f["iod"]), up=fr["u"].tolist(), view_d=fr["d"].tolist(),
                  hair_lab=hb, skin_lab=K["skin"], landmarks_3d=FF._landmarks_3d(P, ids, Lm))
        rep = dict(at=fd["at"], iod_mm=round(fd["iod_mm"], 2), hair_lab=hb, view_yaw=yaw)
        if not a.no_wall:
            prot = z["protect"].astype(bool) if "protect" in z.files and len(z["protect"]) == len(L) else None
            _, wr = FF.hair_wall(P, L, [fd], protect=prot, detect_only=True, log=lambda *_: None)
            for w in wr:
                for pc in w.get("pieces", []):
                    if pc["area_mm2"] >= 0.05:
                        findings.append(dict(type="hair_wall_rim", printable=pc["area_mm2"] >= a.wall_min, **pc))
                rep["wall_mm2"] = w.get("wall_mm2")
        if not a.no_corners:
            Kc = dict(K); Kc["black"] = hb
            _, cr = FF.eye_corners(P, L, [fd], Kc, detect_only=True, log=lambda *_: None)
            for c in cr:
                if "skipped" in c:
                    rep[f"corner_{c['side']}"] = c["skipped"]; continue
                for end in ("inner", "outer"):
                    ar = c[f"wedge_{end}_mm2"]
                    if ar >= 0.01:
                        findings.append(dict(type="eye_corner_wedge", side=c["side"], end=end, at=c[f"at_{end}"], area_mm2=ar,
                                             spread_mm=0.5, printable=ar >= a.corner_min))
                rep[f"corner_{c['side']}"] = dict(inner=c["wedge_inner_mm2"], outer=c["wedge_outer_mm2"], from_=c.get("corner_from"))
        if not a.no_eyes:
            import eye_opening as EO
            efr = EO.frame_from_landmarks(fd["landmarks_3d"], fr["d"], fr["s"], fr["u"])
            keep = ~np.load(a.exclude).astype(bool) if a.exclude else None
            if efr is None:
                rep["eye_open"] = "eye landmarks not on the mesh"
            else:
                rep["eye_open"] = {}
                for k_, t_ in EO.trace_person(P.V, P.F, efr, keep=keep, cent=P.cent).items():
                    if t_ is None:
                        rep["eye_open"][k_] = "no eyeball surface traced"; continue
                    ck = EO.check_paint(t_, L, K["skin"], K["white"], (hb, K["black"], K["white"]), max_skin=a.eye_min)
                    gate = ck["verdict"] != "UNSURE" and not a.style.startswith("pixar")
                    rep["eye_open"][k_] = dict(W=ck["W_mm"], H=ck["H_mm"], skin_inside=ck["skin_inside_mm2"],
                                               white_on_lids=ck["white_outside_mm2"], lid_support=ck["lid_support"], verdict=ck["verdict"])
                    at = [round(float(x), 3) for x in t_["frame"]["eye"]]
                    if ck["skin_inside_mm2"] >= 0.05:
                        findings.append(dict(type="eye_skin_inside", side=k_, at=at, area_mm2=ck["skin_inside_mm2"],
                                             spread_mm=round(0.5 * ck["W_mm"], 2), lid_support=ck["lid_support"],
                                             printable=bool(gate and ck["skin_inside_mm2"] > a.eye_min)))
                    if ck["white_outside_mm2"] >= a.eye_min:
                        findings.append(dict(type="eye_white_on_lid", side=k_, at=at, area_mm2=ck["white_outside_mm2"],
                                             spread_mm=round(0.5 * ck["W_mm"] + 1.0, 2), printable=False))
        if not a.no_brows:
            for b in brow_findings(P, ids, fr, lab_img, ok, Lm, hb, fr["ppm"] if "ppm" in fr else a.ppm, fd["iod_mm"], K["skin"]):
                b["printable"] = bool(b["area_mm2"] >= a.brow_min or b["runs_into_hair"])
                findings.append(b)
        faces_rep.append(rep)
        print(f"  face {i}: {rep}")
    n_p = sum(1 for x in findings if x.get("printable"))
    res = dict(mesh=str(a.mesh), source=src, faces=faces_rep, findings=findings, printable=n_p,
               verdict="FAIL" if n_p else "PASS", seconds=round(time.time() - t0, 1))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, default=float))
    print(f"face_gate {res['verdict']}: {n_p} printable of {len(findings)} findings "
          f"({', '.join(sorted(set(x['type'] for x in findings if x.get('printable'))))}) in {res['seconds']} s")
    return 1 if n_p else 0


if __name__ == "__main__":
    sys.exit(main())
