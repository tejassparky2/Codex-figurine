#!/usr/bin/env python3
"""Whole-head hair-edge quality check: catches jagged hairlines, sideburns, beard edges, brows, and ear rims.

Why (owner couple r7, 2026-12-05: "Hairs looks jagged"):
  Couple r6 passed all 43 circles.json fixtures because fixtures only inspect previously circled points.
  This checker automatically finds every head frame from the painted mesh (no face_rgb.npy needed),
  measures EVERY skin|black edge around each head by anatomical zone (hairline, sideburns, beard, brows,
  ear_rims, eye_lash, back_hair), and flags:
    - geodesic wiggle (rad/mm, using local smoothed surface normals around the full 360 deg head);
    - notches (in-surface tangent-plane teeth deeper than 0.15 mm against a 2.0 mm quadratic fit);
    - slivers (thin skin/black strips width < 0.25 mm, perimeter >= 0.80 mm, area 0.01..0.50 mm2);
    - specks  (tiny skin/black islands along skin|black boundaries, area 0.005..0.50 mm2).

  Outputs worst spots as 3D points (JSON report) and a visibility-tested 4-yaw marked render per head.
  Exit code: 0 = OK, 1 = WARN (jagged hair/beard/brow edges detected).

Usage:
  python scripts/hair_edge_score.py model.npz [more.npz ...] --palette palette.json --names skin,black,white,... \
      [--job JOB.yaml] [--report out.json] [--sheet dir/] [--circles circles_r7_parts.json] [--no-render]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pipeline import boundary as B  # noqa: E402
from pipeline import model as MD  # noqa: E402
from pipeline.camera import Camera  # noqa: E402
from pipeline.render import Renderer  # noqa: E402
import face_trace_gemini as FT  # noqa: E402  (written against Gemini round 4 face_trace)
import speed  # noqa: E402

# ------------------------------------------------------------------ Calibration thresholds ---
# Calibrated on couple r6 (owner "Hairs looks jagged", 8 circles) vs approved & printed jobs
# (teal_shirt_bust_130, white_tee_jeans_130, family_70th grandpa/dad/girl/boy).
NOTCH_DEPTH_MM = 0.15          # teeth deeper than 0.15 mm in the tangent plane
NOTCH_NDOT_MIN = 0.70          # reject steep 3D geometric fold corners (not paint sawtooth)
SG2_WINDOW_MM = 2.0            # quadratic Savitzky-Golay baseline window (fits smooth arcs cleanly)
RMS_WINDOW_MM = 1.0            # 1 mm quadratic RMS (matches pipeline/boundary.py)
WIG_SIGMA_MM = 0.30            # geodesic turning smoothing (matches pipeline/boundary.py)
WIG_WINDOW_MM = 4.0            # sliding window for local wiggle hotspots
STEP_MM = 0.05                 # arc-length resampling step

SLIVER_MAX_AREA_MM2 = 0.50
SLIVER_MIN_AREA_MM2 = 0.01
SLIVER_MAX_WIDTH_MM = 0.25
SLIVER_MIN_PERIM_MM = 0.80
SPECK_MIN_AREA_MM2 = 0.005
SPECK_MAX_AREA_MM2 = 0.50

# Zone WARN thresholds (any one triggers zone WARN)
ZONE_WIG_WARN = 0.35           # rad/mm (for zones with length >= 8 mm)
ZONE_WIG_MIN_LEN = 8.0         # mm
ZONE_RMS_WARN = 0.036          # mm (coarse sawtooth along a zone >= 12 mm with wig >= 0.22)
ZONE_NOTCH_WARN = 4            # >= 4 smooth-surface teeth > 0.15 mm in one zone
ZONE_SLIVER_WARN = 2           # >= 2 slivers in one zone (or >= 1 prominent front sliver >= 0.03 mm2)
ZONE_SLIVER_PROM_MM2 = 0.03    # prominent front/side sliver area threshold
ZONE_SPECK_WARN = 3            # >= 3 specks (>= 0.005 mm2) in one zone

# Local 3D spot emission thresholds
LOC_WIG_SPOT = 0.85            # rad/mm for emitting a local wiggle hotspot on any hair zone
LOC_WIG_WARN_ZONE = 0.45       # rad/mm inside an already-WARN zone (marks full jagged hairline span)
LOC_RMS_SPOT = 0.038           # mm (3 mm window quadratic RMS -> catches fine sawtooth hairlines like groom-1!)
SPOT_NMS_MM = 2.2              # spatial deduplication radius per defect kind

# Zones audited for hair/face edges
PRIMARY_ZONES = ("hairline", "sideburns", "beard", "brows", "ear_rims")
ALL_ZONES = ("hairline", "sideburns", "beard", "brows", "ear_rims", "eye_lash", "back_hair", "glasses_frame")


def _resolve_indices(hexes: list[str], names_map: dict[str, list[str]] | None, explicit_names: list[str] | None = None):
    """Find (skin_idx, black_idx, white_idx) from explicit names, JOB/palette mapping, or hex heuristics."""
    skin_i = black_i = white_i = None
    if explicit_names:
        low = [n.strip().lower() for n in explicit_names]
        for k, nm in enumerate(low):
            if skin_i is None and nm == "skin":
                skin_i = k
            elif black_i is None and nm in ("black", "hair", "dark"):
                black_i = k
            elif white_i is None and nm == "white":
                white_i = k
    if names_map and hexes:
        mdl_stub = MD.Model(np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32),
                            np.zeros(0, np.int16), hexes)
        if skin_i is None:
            skin_i = MD.colour_index(mdl_stub, names_map, "skin")
        if black_i is None:
            black_i = MD.colour_index(mdl_stub, names_map, "black")
        if white_i is None:
            white_i = MD.colour_index(mdl_stub, names_map, "white")
    # Hex fallback when names are not provided (e.g. standalone 3MF check)
    if hexes and (skin_i is None or black_i is None or white_i is None):
        rgbs = np.array([MD.hex_rgb(h) for h in hexes], dtype=np.float64)
        lum = rgbs @ np.array([0.299, 0.587, 0.114])
        if black_i is None:
            k = int(np.argmin(lum))
            if lum[k] < 65.0:
                black_i = k
        if white_i is None:
            chroma = rgbs.max(1) - rgbs.min(1)
            cand = np.flatnonzero((lum > 205.0) & (chroma < 30.0))
            if len(cand):
                white_i = int(cand[np.argmax(lum[cand])])
        if skin_i is None:
            # Typical apricot / warm beige skin target (#DEA485 / #E6BAA8 / #B79A77 Matte Beige)
            ref = np.array([220.0, 175.0, 145.0])
            d = np.linalg.norm(rgbs - ref[None], axis=1)
            k = int(np.argmin(d))
            if d[k] < 85.0 and k not in (black_i, white_i):
                skin_i = k
    return skin_i, black_i, white_i


def _auto_find_heads(V, F, L, skin_idx, black_idx, white_idx, style="pixar",
                     cen_all=None, person=None, person_order=None, ref_heads=None):
    """Detect all heads automatically from painted labels + geometry (no face_rgb.npy required).

    Supports single-person parts, busts, and multi-person one-piece meshes (without person.npy).
    """
    if ref_heads:
        return {k: {**v} for k, v in ref_heads.items()}, None

    if cen_all is None:
        cen_all, _, _ = speed.face_geometry(V, F)

    if person is not None and person_order:
        heads = {}
        for pidx, pid in enumerate(person_order):
            hd = FT.detect_head_auto(
                V, F, L, None, person == pidx, skin_idx, black_idx, white_idx,
                style=style, cen_all=cen_all,
            )
            if hd is not None:
                heads[pid] = hd
        return heads, person

    # Auto-discover whether this mesh holds 1 head or multiple heads (e.g. one-piece couple or group)
    head_masks = []
    if white_idx is not None and black_idx is not None:
        wf = np.flatnonzero(L == white_idx)
        if len(wf) >= 20:
            # Build connected components of white faces and keep eye-sized pieces adjacent to black
            nv = len(V)
            Fw = F[wf]
            Pw = V[Fw]
            ar_w = 0.5 * np.linalg.norm(np.cross(Pw[:, 1] - Pw[:, 0], Pw[:, 2] - Pw[:, 0]), axis=1)
            E = np.vstack([np.sort(Fw[:, [0, 1]], 1), np.sort(Fw[:, [1, 2]], 1), np.sort(Fw[:, [2, 0]], 1)])
            ef = np.tile(np.arange(len(wf), dtype=np.int64), 3)
            key = E[:, 0].astype(np.int64) * nv + E[:, 1]
            o = np.argsort(key)
            ks = key[o]
            idx = np.flatnonzero(ks[:-1] == ks[1:])
            a, b = ef[o[idx]], ef[o[idx + 1]]
            ncc, cc = connected_components(
                coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(len(wf), len(wf))),
                directed=False,
            )
            car = np.bincount(cc, weights=ar_w, minlength=ncc)
            # Mark vertices touched by black faces
            blk_v = np.zeros(nv, bool)
            bf = np.flatnonzero(L == black_idx)
            if len(bf):
                blk_v[F[bf].ravel()] = True
            eye_cands = []
            for ci in range(ncc):
                if not (0.25 <= car[ci] <= 48.0):
                    continue
                fc = wf[cc == ci]
                if not blk_v[F[fc].ravel()].any():
                    continue
                pt = cen_all[fc].mean(0)
                eye_cands.append((pt, float(car[ci])))
            # Cluster nearby white pieces belonging to the same eye (within 6.5 mm, |dz| < 4.5 mm)
            used = [False] * len(eye_cands)
            eye_clusters = []
            for i in range(len(eye_cands)):
                if used[i]:
                    continue
                grp = [i]
                used[i] = True
                changed = True
                while changed:
                    changed = False
                    for j in range(len(eye_cands)):
                        if used[j]:
                            continue
                        pj = eye_cands[j][0]
                        if any(np.linalg.norm(pj - eye_cands[g][0]) <= 6.5 and abs(pj[2] - eye_cands[g][0][2]) <= 4.5 for g in grp):
                            grp.append(j)
                            used[j] = True
                            changed = True
                tot_a = sum(eye_cands[g][1] for g in grp)
                c_pt = sum(eye_cands[g][0] * eye_cands[g][1] for g in grp) / max(tot_a, 1e-9)
                eye_clusters.append((c_pt, tot_a))
            # Pair eyes into heads: mutual nearest neighbor with D in [6, 30] mm and |dz| < 0.45*D
            if len(eye_clusters) >= 4:
                pts_e = np.array([e[0] for e in eye_clusters])
                dmat = np.linalg.norm(pts_e[:, None] - pts_e[None, :], axis=2)
                np.fill_diagonal(dmat, 1e9)
                # Keep pairs where |dz| <= 0.45*d and 6 <= d <= 30
                paired = set()
                head_centers = []
                # Sort all valid pairs by distance
                cand_pairs = []
                for i in range(len(pts_e)):
                    for j in range(i + 1, len(pts_e)):
                        d_ij = float(dmat[i, j])
                        if 6.0 <= d_ij <= 30.0 and abs(pts_e[i, 2] - pts_e[j, 2]) <= 0.45 * d_ij:
                            cand_pairs.append((d_ij, i, j))
                cand_pairs.sort()
                for d_ij, i, j in cand_pairs:
                    if i in paired or j in paired:
                        continue
                    paired.add(i); paired.add(j)
                    head_centers.append((0.5 * (pts_e[i] + pts_e[j]), d_ij))
                # Keep head centers that are well-separated (> 18 mm apart)
                if len(head_centers) >= 2:
                    # Sort left-to-right by X
                    head_centers.sort(key=lambda x: float(x[0][0]))
                    hc_arr = np.array([h[0] for h in head_centers])
                    # Voronoi in XY + local radius cap around each head center
                    d_xy = np.linalg.norm(cen_all[:, None, :2] - hc_arr[None, :, :2], axis=2)
                    nearest = np.argmin(d_xy, axis=1)
                    for hi, (hc, d_io) in enumerate(head_centers):
                        pm = (nearest == hi) & (np.linalg.norm(cen_all - hc[None], axis=1) <= max(3.5 * d_io, 42.0))
                        if pm.sum() >= 200:
                            head_masks.append((f"head_{hi + 1}", pm))

    if not head_masks:
        head_masks = [("head_1", np.ones(len(F), bool))]

    heads = {}
    person_out = np.full(len(F), -1, np.int8) if len(head_masks) > 1 else None
    for idx_h, (pid, pm) in enumerate(head_masks):
        hd = FT.detect_head_auto(
            V, F, L, None, pm, skin_idx, black_idx, white_idx if white_idx is not None else -1,
            style=style, cen_all=cen_all,
        )
        if hd is not None:
            heads[pid] = hd
            if person_out is not None:
                person_out[pm] = idx_h
    return heads, person_out


def _detect_glasses_auto(V, F, L, cen, org, eu, ev, en, D, skin_idx, black_idx, white_idx,
                         explicit_glasses: bool = False):
    """Detect whether a head wears black glasses frames and return a per-face bool mask for the frame.

    Geometric cue: a solid black bridge sitting right across the nose-bridge CENTERLINE
    (|u| <= 0.08*D, |v| <= 0.22*D, h >= +0.06*D) never occurs on bare faces (even wide Pixar lashes
    stay at |u| > 0.14*D).
    """
    nf = len(F)
    rel = cen - org[None]
    u = (rel @ eu) / D
    v = (rel @ ev) / D
    h = (rel @ en) / D
    is_blk = L == black_idx

    bridge_f = is_blk & (np.abs(u) <= 0.08) & (v >= -0.20) & (v <= 0.22) & (h >= 0.06)
    has_glasses = explicit_glasses
    if not has_glasses and bridge_f.sum() >= 10:
        P_br = V[F[bridge_f]]
        ar_br = 0.5 * np.linalg.norm(np.cross(P_br[:, 1] - P_br[:, 0], P_br[:, 2] - P_br[:, 0]), axis=1)
        # Also verify the black bridge connects to rims on BOTH left and right sides of the nose
        has_l = bool((is_blk & (u > 0.10) & (u < 0.28) & (v >= -0.22) & (v <= 0.24) & (h >= 0.06)).any())
        has_r = bool((is_blk & (u < -0.10) & (u > -0.28) & (v >= -0.22) & (v <= 0.24) & (h >= 0.06)).any())
        if float(ar_br.sum()) >= 0.25 and has_l and has_r:
            has_glasses = True

    if not has_glasses:
        return False, np.zeros(nf, bool)

    # Mark glasses-frame region: black faces in the front eye-rim / bridge / temple-arm envelope
    # (excludes top scalp hairline v > 0.40 and jaw beard v < -0.50; includes protruding rims & arms)
    in_rim_box = (np.abs(u) <= 1.25) & (v >= -0.45) & (v <= 0.38) & (h >= -0.45)
    # Exclude inner iris/pupil touching white sclera if needed; keep frame rims + arms
    gl_mask = is_blk & in_rim_box
    # Also include thin black temple arms running from rim toward ears (0.75 <= |u| <= 1.45, -0.15 <= v <= 0.25, -0.95 <= h <= 0.1)
    gl_arm = is_blk & (np.abs(u) >= 0.72) & (np.abs(u) <= 1.50) & (v >= -0.18) & (v <= 0.28) & (h >= -0.95) & (h <= 0.15)
    gl_mask |= gl_arm
    return True, gl_mask


def _classify_zone(u: float, v: float, h: float, is_glasses_edge: bool = False) -> str:
    """Scale-normalized head coords (units of interocular distance D) -> anatomical zone."""
    if is_glasses_edge:
        return "glasses_frame"
    if h < -1.15:
        return "back_hair"
    if abs(u) > 0.92 and -0.65 <= v <= 0.60 and -1.15 <= h <= -0.15:
        return "ear_rims"
    if v < -0.25:
        return "beard"
    if abs(u) <= 0.85 and 0.18 <= v <= 0.58 and h > -0.20:
        return "brows"
    if abs(u) <= 0.88 and -0.25 <= v < 0.18 and h > -0.15:
        return "eye_lash"
    if v > 0.45:
        return "hairline"
    return "sideburns"


def _nms_spots(spots: list[dict], radius_mm: float = SPOT_NMS_MM) -> list[dict]:
    """Spatial non-maximum suppression per kind so nearby duplicate points collapse cleanly."""
    if not spots:
        return []
    ordered = sorted(spots, key=lambda s: -float(s["severity"]))
    kept = []
    for sp in ordered:
        p = np.asarray(sp["at"], dtype=np.float64)
        k = sp["kind"]
        if any(
            s["kind"] == k and float(np.linalg.norm(p - np.asarray(s["at"], dtype=np.float64))) < radius_mm
            for s in kept
        ):
            continue
        kept.append(sp)
    return kept


def score_head_edges(V, F, L, hd: dict, skin_idx: int, black_idx: int, white_idx: int | None = None,
                     cen_all=None, person_mask=None, explicit_glasses: bool = False):
    """Score EVERY skin|black edge on ONE head.

    Returns dict with per-zone stats, head summary, WARN status, and worst 3D spot coordinates.
    """
    V = np.asarray(V, np.float64)
    F = np.asarray(F, np.int64)
    L = np.asarray(L, np.int64)
    if cen_all is None:
        cen_all, _, _ = speed.face_geometry(V, F)

    org = np.asarray(hd["origin"], np.float64)
    eu = np.asarray(hd["right"], np.float64)
    ev = np.asarray(hd["up"], np.float64)
    en = np.asarray(hd["normal"], np.float64)
    D = float(hd["interocular_mm"])

    rel_f = cen_all - org[None]
    uf = (rel_f @ eu) / D
    vf = (rel_f @ ev) / D
    hf = (rel_f @ en) / D
    in_head = (np.abs(uf) <= 1.85) & (vf >= -1.65) & (vf <= 1.75) & (hf >= -2.20) & (hf <= 1.25)
    if person_mask is not None:
        in_head &= person_mask

    has_glasses, gl_full = _detect_glasses_auto(
        V, F, L, cen_all, org, eu, ev, en, D, skin_idx, black_idx, white_idx,
        explicit_glasses=explicit_glasses,
    )

    sb_f = np.flatnonzero(in_head & ((L == skin_idx) | (L == black_idx)))
    zones = {
        zn: {
            "length_mm": 0.0, "wiggle": 0.0, "max_loc_wiggle": 0.0, "rms_mm": 0.0,
            "notches": 0, "max_notch_mm": 0.0, "slivers": 0, "specks": 0, "warn": False,
            "reasons": [],
            "_wig_num": 0.0, "_rms_num": 0.0,
        }
        for zn in ALL_ZONES
    }
    raw_spots: list[dict] = []

    if len(sb_f) < 10:
        return {
            "status": "OK", "warn": False, "D_mm": round(D, 2),
            "origin": [round(float(x), 2) for x in org],
            "normal": [round(float(x), 4) for x in en],
            "has_glasses": bool(has_glasses),
            "summary": {"length_mm": 0.0, "wiggle": 0.0, "rms_mm": 0.0, "notches": 0, "slivers": 0, "specks": 0},
            "zones": {}, "warn_zones": [], "spots": [],
        }

    Fs = F[sb_f]
    Ls = L[sb_f]
    gl_s = gl_full[sb_f]
    P = V[Fs]
    cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    nrm = cr / np.maximum(2.0 * ar[:, None], 1e-12)
    nv = len(V)

    # Fast vectorized interior adjacency on skin|black head faces
    E = np.vstack([np.sort(Fs[:, [0, 1]], 1), np.sort(Fs[:, [1, 2]], 1), np.sort(Fs[:, [2, 0]], 1)])
    ef = np.tile(np.arange(len(sb_f), dtype=np.int64), 3)
    key = E[:, 0].astype(np.int64) * nv + E[:, 1]
    o = np.argsort(key)
    ks = key[o]
    idx = np.flatnonzero(ks[:-1] == ks[1:])
    a, b = ef[o[idx]], ef[o[idx + 1]]
    diff = Ls[a] != Ls[b]
    same = ~diff

    if not diff.any():
        return {
            "status": "OK", "warn": False, "D_mm": round(D, 2),
            "origin": [round(float(x), 2) for x in org],
            "normal": [round(float(x), 4) for x in en],
            "has_glasses": bool(has_glasses),
            "summary": {"length_mm": 0.0, "wiggle": 0.0, "rms_mm": 0.0, "notches": 0, "slivers": 0, "specks": 0},
            "zones": {}, "warn_zones": [], "spots": [],
        }

    # 1. Connected components of skin & black in the head -> slivers and specks!
    ncc, cc = connected_components(
        coo_matrix((np.ones(int(same.sum()), np.int8), (a[same], b[same])), shape=(len(sb_f), len(sb_f))),
        directed=False,
    )
    cc_ar = np.bincount(cc, weights=ar, minlength=ncc)
    cc_lab = np.zeros(ncc, np.int64)
    cc_lab[cc] = Ls
    cc_gl = np.bincount(cc, weights=gl_s.astype(np.float64) * ar, minlength=ncc) / np.maximum(cc_ar, 1e-12)
    ev_sb = E[o[idx[diff]]]
    fa_d, fb_d = a[diff], b[diff]
    elen = np.linalg.norm(V[ev_sb[:, 0]] - V[ev_sb[:, 1]], axis=1)
    cc_per = np.zeros(ncc, np.float64)
    np.add.at(cc_per, cc[fa_d], elen)
    np.add.at(cc_per, cc[fb_d], elen)

    # Check if a black component touches white sclera (so a real iris/lash >= 0.5mm2 isn't flagged;
    # small < 0.5mm2 detached slivers/specks near the eye ARE still flagged!).
    for ci in range(ncc):
        area_c = float(cc_ar[ci])
        per_c = float(cc_per[ci])
        if per_c < 0.15 or area_c >= SPECK_MAX_AREA_MM2:
            continue
        f_i = sb_f[cc == ci]
        pt = cen_all[f_i].mean(0)
        rel = pt - org
        is_gl_c = bool(has_glasses and (cc_gl[ci] > 0.35 or (abs((rel @ eu) / D) <= 1.15 and -0.42 <= (rel @ ev) / D <= 0.32 and (rel @ en) / D >= -0.35 and cc_lab[ci] == skin_idx and per_c > 0.5)))
        zn = _classify_zone(float((rel @ eu) / D), float((rel @ ev) / D), float((rel @ en) / D), is_gl_c)
        width_c = 2.0 * area_c / max(per_c, 1e-9)
        col_nm = "black" if cc_lab[ci] == black_idx else "skin"
        # In the eye_lash zone, ignore tiny < 0.025 mm2 triple-junction crumbs (keep real slivers like r7-r7bride-2 0.032 mm2!)
        if zn == "eye_lash" and area_c < 0.025:
            continue
        if area_c >= SLIVER_MIN_AREA_MM2 and width_c < SLIVER_MAX_WIDTH_MM and per_c >= SLIVER_MIN_PERIM_MM:
            zones[zn]["slivers"] += 1
            if zn != "glasses_frame":
                raw_spots.append({
                    "kind": "sliver", "zone": zn,
                    "at": [round(float(x), 3) for x in pt],
                    "severity": round(per_c / max(width_c, 0.02) + 10.0 * area_c, 2),
                    "detail": f"{col_nm} sliver {area_c:.3f} mm2 (w={width_c:.2f} mm, per={per_c:.2f} mm)",
                })
        elif area_c >= SPECK_MIN_AREA_MM2:
            zones[zn]["specks"] += 1
            if zn != "glasses_frame":
                raw_spots.append({
                    "kind": "speck", "zone": zn,
                    "at": [round(float(x), 3) for x in pt],
                    "severity": round(2.0 + 20.0 * area_c, 2),
                    "detail": f"{col_nm} speck {area_c:.3f} mm2 (per={per_c:.2f} mm)",
                })

    # 2. Boundary chains -> local geodesic wiggle, tangent-plane SG2 notches (> 0.15 mm), RMS!
    nrm_e = nrm[fa_d] + nrm[fb_d]
    vn = np.zeros((nv, 3), np.float64)
    np.add.at(vn, ev_sb[:, 0], nrm_e)
    np.add.at(vn, ev_sb[:, 1], nrm_e)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

    # Per-vertex glasses edge flag (edge whose black side is on the detected glasses frame)
    gl_edge = gl_s[fa_d] | gl_s[fb_d]
    v_gl_cnt = np.zeros(nv, np.int32)
    v_tot_cnt = np.zeros(nv, np.int32)
    np.add.at(v_tot_cnt, ev_sb[:, 0], 1); np.add.at(v_tot_cnt, ev_sb[:, 1], 1)
    if gl_edge.any():
        np.add.at(v_gl_cnt, ev_sb[gl_edge, 0], 1); np.add.at(v_gl_cnt, ev_sb[gl_edge, 1], 1)
    v_is_gl = v_gl_cnt > (0.5 * v_tot_cnt)

    chains = B._chains(ev_sb, V)
    win_sg = int(round(SG2_WINDOW_MM / STEP_MM)) | 1
    win_r = int(round(RMS_WINDOW_MM / STEP_MM)) | 1
    win_w = int(round(WIG_WINDOW_MM / STEP_MM))

    chain_records = []
    for ch in chains:
        closed = len(ch) > 3 and ch[0] == ch[-1]
        vids = ch[:-1] if closed else ch
        P0 = V[vids]
        N0 = vn[vids]
        G0 = v_is_gl[vids].astype(np.float64)
        if closed:
            P0 = np.r_[P0, P0[:1]]
            N0 = np.r_[N0, N0[:1]]
            G0 = np.r_[G0, G0[:1]]
        seg = np.linalg.norm(np.diff(P0, axis=0), axis=1)
        s_arc = np.r_[0.0, np.cumsum(seg)]
        ln = float(s_arc[-1])
        if ln < 1.0:
            continue
        n_pts = max(int(round(ln / STEP_MM)), 4)
        t = np.linspace(0.0, ln, n_pts, endpoint=not closed)
        Q = np.stack([np.interp(t, s_arc, P0[:, k]) for k in range(3)], 1)
        Nq = np.stack([np.interp(t, s_arc, N0[:, k]) for k in range(3)], 1)
        Nq /= np.maximum(np.linalg.norm(Nq, axis=1, keepdims=True), 1e-12)
        Gq = np.interp(t, s_arc, G0) > 0.5
        mode_g = "wrap" if closed else "nearest"
        Nq = gaussian_filter1d(Nq, 0.5 / STEP_MM, axis=0, mode=mode_g)
        Nq /= np.maximum(np.linalg.norm(Nq, axis=1, keepdims=True), 1e-12)

        # Geodesic turning (local surface normal n(s))
        Qw = gaussian_filter1d(Q, WIG_SIGMA_MM / STEP_MM, axis=0, mode=mode_g)
        Qw_ext = np.r_[Qw, Qw[:2]] if closed else Qw
        Nq_ext = np.r_[Nq, Nq[:1]] if closed else Nq[1:-1]
        d = np.diff(Qw_ext, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        crw = np.cross(d[:-1], d[1:])
        ang = np.arctan2((crw * Nq_ext[:len(crw)]).sum(1), (d[:-1] * d[1:]).sum(1))

        loc_wig = np.zeros(len(Q), np.float64)
        if len(ang) >= win_w:
            cs_abs = np.r_[0.0, np.cumsum(np.abs(ang))]
            cs_net = np.r_[0.0, np.cumsum(ang)]
            w = np.maximum((cs_abs[win_w:] - cs_abs[:-win_w]) - np.abs(cs_net[win_w:] - cs_net[:-win_w]), 0.0) / (win_w * STEP_MM)
            loc_wig[win_w // 2 : win_w // 2 + len(w)] = w
            # Fill endpoints cleanly for closed/short boundaries
            loc_wig[:win_w // 2] = w[0]
            loc_wig[win_w // 2 + len(w):] = w[-1]
        elif len(ang):
            w0 = max(float(np.abs(ang).sum()) - abs(float(ang.sum())), 0.0) / max(len(ang) * STEP_MM, 1e-9)
            loc_wig[:] = w0

        # Tangent-plane quadratic Savitzky-Golay residual -> true notch depth (mm)
        if len(Q) > win_sg + 2:
            S2 = savgol_filter(Q, win_sg, 2, axis=0, mode="wrap" if closed else "interp")
            T2 = (np.roll(S2, -1, 0) - np.roll(S2, 1, 0)) if closed else np.gradient(S2, axis=0)
            T2 /= np.maximum(np.linalg.norm(T2, axis=1, keepdims=True), 1e-12)
            Bin = np.cross(Nq, T2)
            Bin /= np.maximum(np.linalg.norm(Bin, axis=1, keepdims=True), 1e-12)
            lat = ((Q - S2) * Bin).sum(1)
            if not closed:
                lat[:win_sg // 2] = 0.0
                lat[-(win_sg // 2):] = 0.0
        else:
            lat = np.zeros(len(Q), np.float64)

        # 1.0 mm quadratic RMS + 3.0 mm sliding-window local RMS (exposes fine sawtooth stretches!)
        if len(Q) > win_r + 2:
            Sr = savgol_filter(Q, win_r, 2, axis=0, mode="wrap" if closed else "interp")
            rvec = np.linalg.norm(Q - Sr, axis=1)
            if not closed:
                rvec[:win_r // 2] = 0.0
                rvec[-(win_r // 2):] = 0.0
        else:
            rvec = np.zeros(len(Q), np.float64)
        win_lr = int(round(3.0 / STEP_MM))
        if len(rvec) >= win_lr:
            cs_r2 = np.r_[0.0, np.cumsum(rvec * rvec)]
            lr = np.sqrt(np.maximum(cs_r2[win_lr:] - cs_r2[:-win_lr], 0.0) / win_lr)
            loc_rms = np.zeros(len(Q), np.float64)
            loc_rms[win_lr // 2 : win_lr // 2 + len(lr)] = lr
            loc_rms[:win_lr // 2] = lr[0]
            loc_rms[win_lr // 2 + len(lr):] = lr[-1]
        else:
            loc_rms = np.full(len(Q), float(np.sqrt(np.mean(rvec * rvec))) if len(rvec) else 0.0, np.float64)

        # Per-point zone classification
        rel_q = Q - org[None]
        uq = (rel_q @ eu) / D
        vq = (rel_q @ ev) / D
        hq = (rel_q @ en) / D
        z_arr = [_classify_zone(float(u_), float(v_), float(h_), bool(g_)) for u_, v_, h_, g_ in zip(uq, vq, hq, Gq)]

        # Smooth-surface notches (> NOTCH_DEPTH_MM, local normal fold ndot_min >= NOTCH_NDOT_MIN)
        ab = np.abs(lat) > NOTCH_DEPTH_MM
        starts = np.flatnonzero(ab & ~np.r_[False, ab[:-1]])
        ends = np.flatnonzero(ab & ~np.r_[ab[1:], False])
        for s0, e0 in zip(starts, ends):
            pk = int(s0 + np.argmax(np.abs(lat[s0:e0 + 1])))
            lo_n = max(0, pk - 16)
            hi_n = min(len(Nq), pk + 17)
            ndot_min = float((Nq[lo_n:hi_n] @ Nq[pk]).min())
            if ndot_min < NOTCH_NDOT_MIN:
                continue
            zn = z_arr[pk]
            depth = float(abs(lat[pk]))
            zones[zn]["notches"] += 1
            if depth > zones[zn]["max_notch_mm"]:
                zones[zn]["max_notch_mm"] = depth
            if zn not in ("glasses_frame", "eye_lash"):
                raw_spots.append({
                    "kind": "notch", "zone": zn,
                    "at": [round(float(x), 3) for x in Q[pk]],
                    "severity": round(depth * 40.0, 2),
                    "detail": f"notch depth {depth:.3f} mm (> {NOTCH_DEPTH_MM:.2f} mm)",
                })

        # Accumulate per-zone length, wiggle, RMS
        for ip, zn in enumerate(z_arr):
            zd = zones[zn]
            zd["length_mm"] += STEP_MM
            zd["_wig_num"] += float(loc_wig[ip]) * STEP_MM
            zd["_rms_num"] += float(rvec[ip] ** 2) * STEP_MM
            if loc_wig[ip] > zd["max_loc_wiggle"]:
                zd["max_loc_wiggle"] = float(loc_wig[ip])
        chain_records.append((Q, loc_wig, loc_rms, z_arr))

    # 3. Finalize per-zone averages & WARN verdicts
    warn_zones = []
    out_zones = {}
    for zn in ALL_ZONES:
        zd = zones[zn]
        ln = zd["length_mm"]
        if ln < 0.5 and zd["specks"] == 0 and zd["slivers"] == 0 and zd["notches"] == 0:
            continue
        mw = zd["_wig_num"] / max(ln, 1e-9) if ln > 0 else 0.0
        mr = math.sqrt(zd["_rms_num"] / max(ln, 1e-9)) if ln > 0 else 0.0
        zd["length_mm"] = round(ln, 2)
        zd["wiggle"] = round(mw, 3)
        zd["max_loc_wiggle"] = round(zd["max_loc_wiggle"], 3)
        zd["rms_mm"] = round(mr, 4)
        zd["max_notch_mm"] = round(zd["max_notch_mm"], 3)
        zd.pop("_wig_num", None)
        zd.pop("_rms_num", None)

        reasons = []
        if zn != "glasses_frame":
            if zn != "eye_lash":
                if ln >= ZONE_WIG_MIN_LEN and mw >= ZONE_WIG_WARN:
                    reasons.append(f"wiggle {mw:.2f} >= {ZONE_WIG_WARN:.2f} rad/mm")
                if ln >= 12.0 and mr >= ZONE_RMS_WARN and mw >= 0.22:
                    reasons.append(f"sawtooth rms {mr:.3f} >= {ZONE_RMS_WARN:.3f} mm")
                if zd["notches"] >= ZONE_NOTCH_WARN:
                    reasons.append(f"{zd['notches']} notches > {NOTCH_DEPTH_MM:.2f} mm")
            if zd["slivers"] >= ZONE_SLIVER_WARN:
                reasons.append(f"{zd['slivers']} slivers")
            elif zd["slivers"] >= 1 and zn in PRIMARY_ZONES + ("eye_lash",):
                # Prominent front/side sliver (>= 0.03 mm2) is immediately owner-visible (r7-r7bride-1, r7-r7bride-2)
                has_prom = any(
                    sp["kind"] == "sliver" and sp["zone"] == zn and float(sp["detail"].split()[2]) >= ZONE_SLIVER_PROM_MM2
                    for sp in raw_spots
                )
                if has_prom:
                    reasons.append(f"prominent sliver (>= {ZONE_SLIVER_PROM_MM2:.2f} mm2)")
            if zd["specks"] >= ZONE_SPECK_WARN:
                reasons.append(f"{zd['specks']} specks")
        zd["warn"] = bool(reasons)
        zd["reasons"] = reasons
        if zd["warn"]:
            warn_zones.append(zn)
        out_zones[zn] = zd

    # 4. Emit local wiggle & fine-sawtooth RMS hotspots along chains (marks full jagged hairline span!)
    warn_set = set(warn_zones)
    step_sample = max(1, int(round(1.5 / STEP_MM)))
    for Q, loc_wig, loc_rms, z_arr in chain_records:
        for ip in range(0, len(Q), step_sample):
            zn = z_arr[ip]
            if zn in ("glasses_frame", "eye_lash"):
                continue
            w = float(loc_wig[ip])
            r_loc = float(loc_rms[ip])
            in_wz = zn in warn_set
            thr_w = LOC_WIG_WARN_ZONE if in_wz else LOC_WIG_SPOT
            thr_r = 0.026 if in_wz else LOC_RMS_SPOT
            if w >= thr_w or (r_loc >= thr_r and (in_wz or w >= 0.25)):
                raw_spots.append({
                    "kind": "wiggle", "zone": zn,
                    "at": [round(float(x), 3) for x in Q[ip]],
                    "severity": round(max(w * 4.0, r_loc * 100.0), 2),
                    "detail": f"local wiggle {w:.2f} rad/mm, sawtooth rms {r_loc:.3f} mm",
                })

    spots = _nms_spots(raw_spots, radius_mm=SPOT_NMS_MM)

    # Head-level aggregate over non-glasses hair/face zones
    eval_zones = [zn for zn in out_zones if zn not in ("glasses_frame", "eye_lash")]
    tot_len = sum(out_zones[zn]["length_mm"] for zn in eval_zones)
    head_wig = sum(out_zones[zn]["wiggle"] * out_zones[zn]["length_mm"] for zn in eval_zones) / max(tot_len, 1e-9)
    head_rms = math.sqrt(sum((out_zones[zn]["rms_mm"] ** 2) * out_zones[zn]["length_mm"] for zn in eval_zones) / max(tot_len, 1e-9))
    head_notches = sum(out_zones[zn]["notches"] for zn in eval_zones)
    head_slivers = sum(out_zones[zn]["slivers"] for zn in out_zones if zn != "glasses_frame")
    head_specks = sum(out_zones[zn]["specks"] for zn in out_zones if zn != "glasses_frame")

    # Head WARN if any zone warned, or aggregate hair defects cross limits
    head_warn = bool(warn_zones) or (head_notches >= 8) or (head_slivers >= 2) or (head_specks >= 5)

    return {
        "status": "WARN" if head_warn else "OK",
        "warn": bool(head_warn),
        "D_mm": round(D, 2),
        "origin": [round(float(x), 2) for x in org],
        "normal": [round(float(x), 4) for x in en],
        "has_glasses": bool(has_glasses),
        "summary": {
            "length_mm": round(tot_len, 2),
            "wiggle": round(head_wig, 3),
            "rms_mm": round(head_rms, 4),
            "notches": int(head_notches),
            "slivers": int(head_slivers),
            "specks": int(head_specks),
        },
        "zones": out_zones,
        "warn_zones": warn_zones,
        "spots": spots,
    }


def _make_head_cam(hd: dict, yaw_deg: float, size: int = 512) -> Camera:
    """Create a perspective camera looking at one head from yaw_deg in the head's own frame."""
    org = np.asarray(hd["origin"], np.float64)
    eu = np.asarray(hd["right"], np.float64)
    ev = np.asarray(hd["up"], np.float64)
    en = np.asarray(hd["normal"], np.float64)
    D = float(hd["interocular_mm"])

    tgt = org + 0.05 * D * ev - 0.35 * D * en
    a = math.radians(yaw_deg)
    # Camera forward direction (from eye toward target): yaw=0 looks along -en (front of face!)
    fwd = -(math.cos(a) * en + math.sin(a) * eu)
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, ev)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    up /= np.linalg.norm(up)

    span = 3.4 * D
    fov = math.radians(18.0)
    dist = (span / 2.0) / math.tan(fov / 2.0) + 2.5 * D
    eye = tgt - fwd * dist
    return Camera(
        eye.tolist(), fwd.tolist(), right.tolist(), up.tolist(),
        fov, int(size), int(size),
        near=max(dist * 0.2, 1.0), far=dist * 3.0 + 10.0 * D,
        view={"name": f"yaw{yaw_deg:+.0f}", "yaw": float(yaw_deg)},
    )


def render_marked_head(V, F, L, hexes: list[str], hd: dict, head_res: dict, out_path: Path,
                       title: str = "", size: int = 440):
    """Render 4 head views (0, -45, +45, 180 in head frame) with visibility-checked markers for worst spots."""
    mdl = MD.Model(np.asarray(V, np.float32), np.asarray(F, np.int32), np.asarray(L, np.int16), hexes)
    R = Renderer(mdl, hexes)
    cen, _, _ = speed.face_geometry(V, F)
    spots = head_res.get("spots", [])

    # Colour key per defect kind
    colors = {
        "notch": (235, 35, 35),     # red
        "wiggle": (215, 40, 215),   # magenta
        "sliver": (255, 130, 0),    # orange
        "speck": (235, 215, 0),     # yellow
    }
    views = [("Front 0", 0.0), ("Right -45", -45.0), ("Left +45", 45.0), ("Back 180", 180.0)]
    panels = []
    for label, yaw in views:
        cam = _make_head_cam(hd, yaw, size=size)
        img = R.colour(cam, lit=True, ss=2)
        ids = R.ids(cam)
        pil = Image.fromarray(img)
        draw = ImageDraw.Draw(pil)
        draw.rectangle([0, 0, size, 22], fill=(25, 25, 28))
        draw.text((8, 5), label, fill=(240, 240, 245))
        if spots:
            pts = np.array([s["at"] for s in spots], dtype=np.float64)
            proj = cam.project(pts)
            eye = np.asarray(cam.eye, np.float64)
            fwd = np.asarray(cam.f, np.float64)
            for s, (px, py, dep) in zip(spots, proj):
                ix, iy = int(round(px)), int(round(py))
                if not (4 <= ix < size - 4 and 24 <= iy < size - 4):
                    continue
                # Visibility test via GPU face-id buffer (checks a 3x3 patch around pixel)
                patch = ids[max(0, iy - 1):min(size, iy + 2), max(0, ix - 1):min(size, ix + 2)]
                vis = patch[patch >= 0]
                if not len(vis):
                    continue
                z_vis = float(np.min((cen[vis] - eye[None]) @ fwd))
                if dep > z_vis + 1.8:
                    continue
                col = colors.get(s["kind"], (255, 0, 0))
                rad = 7 if s["kind"] in ("notch", "sliver") else 5
                draw.ellipse([ix - rad, iy - rad, ix + rad, iy + rad], outline=col, width=2)
        panels.append(pil)

    # Assemble 4-panel horizontal strip with header bar
    hdr = 38
    sheet = Image.new("RGB", (size * len(panels), size + hdr), (20, 20, 24))
    dr = ImageDraw.Draw(sheet)
    st = head_res["status"]
    sm = head_res["summary"]
    wz = ", ".join(head_res["warn_zones"]) if head_res["warn_zones"] else "none"
    banner_col = (235, 70, 70) if head_res["warn"] else (90, 215, 110)
    dr.text(
        (10, 6),
        f"{title} [{st}]  wig={sm['wiggle']:.3f} rms={sm['rms_mm']:.4f} notches={sm['notches']} slivers={sm['slivers']} specks={sm['specks']}  warn_zones=[{wz}]",
        fill=banner_col,
    )
    dr.text(
        (10, 22),
        "Legend: RED=notch(>0.15mm)  MAGENTA=high-wiggle  ORANGE=sliver  YELLOW=speck",
        fill=(210, 210, 215),
    )
    for idx_p, pan in enumerate(panels):
        sheet.paste(pan, (idx_p * size, hdr))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    # Release GPU context cleanly
    R.ctx.release()
    return out_path


def evaluate_circles_recall(heads_report: dict, circles_path: Path, model_filter: str = "") -> dict:
    """Evaluate what fraction of circles in `circles_path` are hit by flagged 3D spots (3D sphere OR view ray)."""
    d = json.loads(circles_path.read_text(encoding="utf-8"))
    all_spots = []
    for h in heads_report.values():
        all_spots.extend(h.get("spots", []))
    pts_sp = np.array([s["at"] for s in all_spots], dtype=np.float64) if all_spots else np.zeros((0, 3))

    rows = []
    for fx in d.get("fixtures", []):
        fid = fx.get("id", "?")
        if model_filter and model_filter.lower() not in fid.lower() and model_filter.lower() not in str(fx.get("part", "")).lower():
            continue
        r = float(fx.get("radius", 2.0)) + 0.5
        c_pts = [np.asarray(fx["at"], float)] + [np.asarray(q, float) for q in fx.get("more_at", [])]
        vd = fx.get("view_dir")
        if vd is not None:
            vd = np.asarray(vd, float)
            vd /= max(float(np.linalg.norm(vd)), 1e-12)
        matched = []
        if len(pts_sp):
            for si, sp in enumerate(all_spots):
                p = pts_sp[si]
                hit = False
                for q in c_pts:
                    if float(np.linalg.norm(p - q)) <= r:
                        hit = True
                        break
                    if vd is not None:
                        rel = p - q
                        proj = float(rel @ vd)
                        perp = float(np.linalg.norm(rel - proj * vd))
                        if perp <= r and abs(proj) <= 15.0:
                            hit = True
                            break
                if hit:
                    matched.append(sp["kind"])
        rows.append({
            "id": fid,
            "hit": bool(matched),
            "spot_count": len(matched),
            "kinds": sorted(set(matched)),
        })
    n_hit = sum(1 for x in rows if x["hit"])
    return {"hits": n_hit, "total": len(rows), "details": rows}


def score_model_file(path: Path, palette=None, names=None, job_yaml: Path | None = None,
                     style: str = "pixar", person_path: Path | None = None,
                     person_order: list[str] | None = None, glasses_set: set[str] | None = None,
                     sheet_dir: Path | None = None, no_render: bool = False):
    """Score one .npz or .3mf file -> dict(file, status, warn, heads, elapsed_s, renders)."""
    t0 = time.perf_counter()
    hexes = MD.read_palette(palette) if palette else []
    names_map = {}
    explicit_names = None
    if job_yaml and job_yaml.is_file():
        from pipeline import job as JB
        jd = JB.load(job_yaml)
        if not hexes:
            import kit
            hexes = [hx for _, _, hx in kit._palette(jd)]
        names_map = JB.palette_hexes(jd)
        style = str(jd.get("style", style))
    if names:
        if isinstance(names, str) and "," in names and "=" not in names and not Path(names).is_file():
            explicit_names = [x.strip() for x in names.split(",")]
        else:
            names_map = MD.merge_names(names_map, MD.read_names(names, palette))

    mdl = MD.load(path, palette=hexes or None)
    V = np.asarray(mdl.V, np.float64)
    F = np.asarray(mdl.F, np.int64)
    L = np.asarray(mdl.L, np.int64)
    hexes_use = mdl.hexes or hexes

    skin_i, black_i, white_i = _resolve_indices(hexes_use, names_map, explicit_names)
    if skin_i is None or black_i is None:
        return {
            "file": str(path), "status": "SKIP", "warn": False,
            "note": f"missing skin ({skin_i}) or black ({black_i}) in palette",
            "heads": {}, "renders": [], "elapsed_s": round(time.perf_counter() - t0, 2),
        }

    person = None
    if person_path and person_path.is_file():
        pb = np.load(person_path).astype(np.int8)
        person = pb if len(pb) == len(F) else None
    elif path.suffix.lower() == ".npz":
        with np.load(path) as z:
            if "person" in z.files and len(z["person"]) == len(F):
                person = np.asarray(z["person"], np.int8)

    cen_all, _, _ = speed.face_geometry(V, F)
    heads, person_used = _auto_find_heads(
        V, F, L, skin_i, black_i, white_i, style=style,
        cen_all=cen_all, person=person, person_order=person_order,
    )
    FT._release_gl_ortho()

    heads_out = {}
    renders = []
    any_warn = False
    for hi, (pid, hd) in enumerate(heads.items()):
        pm = (person_used == hi) if (person_used is not None and person_order is None) else (
            (person_used == person_order.index(pid)) if (person_used is not None and person_order and pid in person_order) else None
        )
        exp_gl = bool(glasses_set and pid in glasses_set)
        res = score_head_edges(
            V, F, L, hd, skin_i, black_i, white_i,
            cen_all=cen_all, person_mask=pm, explicit_glasses=exp_gl,
        )
        heads_out[pid] = res
        if res["warn"]:
            any_warn = True
        if sheet_dir is not None and not no_render and hexes_use:
            r_path = Path(sheet_dir) / f"{path.stem}_{pid}_hair_edge.png"
            render_marked_head(V, F, L, hexes_use, hd, res, r_path, title=f"{path.stem} / {pid}")
            renders.append(str(r_path))

    return {
        "file": str(path),
        "status": "WARN" if any_warn else "OK",
        "warn": bool(any_warn),
        "skin_idx": int(skin_i),
        "black_idx": int(black_i),
        "heads": heads_out,
        "renders": renders,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="+", type=Path, help="one or more .npz or .3mf files")
    ap.add_argument("--palette", help="palette.json or comma hex list")
    ap.add_argument("--names", help="comma colour names in label order, or circles.json / JOB.yaml")
    ap.add_argument("--job", type=Path, help="optional JOB.yaml (supplies palette, names, style)")
    ap.add_argument("--style", choices=("pixar", "semi_real"), default="pixar")
    ap.add_argument("--person", type=Path, help="optional per-face person.npy")
    ap.add_argument("--person-order", help="comma person ids matching person.npy")
    ap.add_argument("--glasses", default="", help="comma person ids wearing glasses")
    ap.add_argument("--report", type=Path, help="write JSON report")
    ap.add_argument("--sheet", type=Path, help="directory for marked 4-yaw head renders")
    ap.add_argument("--circles", type=Path, help="optional circles.json to report hit rate")
    ap.add_argument("--no-render", action="store_true", help="skip marked renders")
    args = ap.parse_args(argv)

    pord = [x.strip() for x in args.person_order.split(",") if x.strip()] if args.person_order else None
    gset = {x.strip() for x in args.glasses.split(",") if x.strip()}

    all_reports = []
    combined_heads = {}
    any_warn = False
    for m in args.models:
        rep = score_model_file(
            m, palette=args.palette, names=args.names, job_yaml=args.job, style=args.style,
            person_path=args.person, person_order=pord, glasses_set=gset,
            sheet_dir=args.sheet, no_render=args.no_render,
        )
        all_reports.append(rep)
        if rep["warn"]:
            any_warn = True
        for pid, h in rep["heads"].items():
            combined_heads[f"{m.stem}:{pid}"] = h
            sm = h["summary"]
            wz = ",".join(h["warn_zones"]) if h["warn_zones"] else "-"
            print(
                f"{h['status']:4s} {m.name}:{pid:8s} (D={h['D_mm']:4.1f}mm{' gl' if h['has_glasses'] else ''}) "
                f"wig={sm['wiggle']:.3f} rms={sm['rms_mm']:.4f} notches={sm['notches']:2d} "
                f"slivers={sm['slivers']:2d} specks={sm['specks']:3d} spots={len(h['spots']):2d} "
                f"warn_zones=[{wz}] ({rep['elapsed_s']:.1f}s)"
            )
            for zn, zd in h["zones"].items():
                mark = "!" if zd["warn"] else " "
                print(
                    f"  {mark} {zn:13s}: len={zd['length_mm']:5.1f} wig={zd['wiggle']:.3f} "
                    f"maxLW={zd['max_loc_wiggle']:.2f} rms={zd['rms_mm']:.4f} "
                    f"notches={zd['notches']:2d} slivers={zd['slivers']:2d} specks={zd['specks']:3d}"
                    + (f"  <- {'; '.join(zd['reasons'])}" if zd["reasons"] else "")
                )

    out_doc = {
        "status": "WARN" if any_warn else "OK",
        "warn": bool(any_warn),
        "models": all_reports,
    }
    if args.circles and args.circles.is_file():
        rec = evaluate_circles_recall(combined_heads, args.circles)
        out_doc["circles_recall"] = rec
        print(f"CIRCLES RECALL: {rec['hits']}/{rec['total']} hit")
        for row in rec["details"]:
            print(f"  {'HIT ' if row['hit'] else 'MISS'} {row['id']:16s} spots={row['spot_count']:2d} kinds={row['kinds']}")

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(out_doc, indent=1), encoding="utf-8")

    # Summary line (last line parsed by fig.py gate)
    tot_n = sum(h["summary"]["notches"] for h in combined_heads.values())
    tot_sl = sum(h["summary"]["slivers"] for h in combined_heads.values())
    tot_sp = sum(h["summary"]["specks"] for h in combined_heads.values())
    warn_h = [k for k, h in combined_heads.items() if h["warn"]]
    print(
        f"HAIR_EDGE {'WARN' if any_warn else 'OK'}: {len(warn_h)}/{len(combined_heads)} head(s) flagged "
        f"(notches={tot_n}, slivers={tot_sl}, specks={tot_sp})"
        + (f" [{', '.join(warn_h)}]" if warn_h else "")
    )
    return 1 if any_warn else 0


if __name__ == "__main__":
    raise SystemExit(main())
