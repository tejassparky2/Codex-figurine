"""Rigorous single-defect, clean-reference stress test (V3) for Change 2B (optical-flow alignment).

Compares three exact gate versions side-by-side without changing any gate thresholds:
  - baseline : git 7ab9567 (original approved_match.py)
  - c1_3     : git d427933 (Change 1 anchors + Change 3 confidence diagnostics)
  - c1_2b_3  : d427933 + Change 2B (lighting-invariant flat-to-flat flow + disagreement down-weight + silhouette guard)

Key calibration upgrade over V1/V2:
  - Uses compact paint-bleed patches touching the target boundary/feature and accounts for the
    1-pixel anti-aliasing edge widening of 2x supersampled renders so that EVERY >=0.6 mm2 case
    produces a verified baseline FAIL* detection (and sub-0.6 cases sit cleanly at 0.25-0.50 mm2).
  - Tests ALL 7 mandatory defect categories across wedding-couple and man-with-drink-r2,
    multiple camera angles (front, 3/4, back), zero-drift & 1.2 mm smooth drift, and BOTH
    fixed-camera and independently solved-camera configurations.
  - Also includes targeted real-photo single-defect boundary stress cases (reported separately
    from clean-reference synthetic controls).
"""
import argparse
import concurrent.futures
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SDIR = Path(__file__).resolve().parent
GATES = {
    'baseline': SDIR / 'gates' / 'gate_baseline.py',
    'c1_3': SDIR / 'gates' / 'gate_1_3.py',
    'c1_2b_3': SDIR / 'gates' / 'gate_1_2b_3.py',
}

sys.path.insert(0, str(ROOT / 'wedding-u1-skill' / 'coloring'))
from approved_match import Raster, edges, hex_rgb, load_model  # noqa: E402


def render_shaded(raster, mesh, labels, palette, cam, size, light_dir=(-.35, -.85, .45), drift_mm=0.0):
    """Render 2x supersampled shaded approved image matching selftest lighting; optional smooth 2D drift."""
    W, H = size
    big = {k: (v * 2 if k in ('s', 'tx', 'ty') else v) for k, v in cam.items()}
    ids2 = raster.ids(big, (2 * W, 2 * H))
    pal = np.array([hex_rgb(h) for h in palette], 'f4')
    R = Raster.rotation(cam['yaw'], cam['pitch'], cam['roll'])
    light_cam = np.array(light_dir, 'f4')
    light_cam /= np.linalg.norm(light_cam)
    light_world = R.T @ light_cam
    shade = .78 + .22 * np.clip(mesh.face_normals @ light_world, 0, 1)
    img2 = np.full(ids2.shape + (3,), 255., 'f4')
    m = ids2 >= 0
    img2[m] = pal[labels[ids2[m]]] * shade[ids2[m], None]
    img = cv2.resize(np.clip(img2, 0, 255).astype('u1'), (W, H), interpolation=cv2.INTER_AREA)
    ids = ids2[::2, ::2]
    shade_map = np.zeros((H, W), 'f4')
    m1 = ids >= 0
    shade_map[m1] = shade[ids[m1]]
    if drift_mm > 0:
        gx, gy = np.meshgrid(np.arange(W, dtype='f4'), np.arange(H, dtype='f4'))
        amp = drift_mm * cam['s']
        dx = amp * np.sin(2.0 * np.pi * gy / H + 0.4) * np.cos(np.pi * (gx - W / 2) / W)
        dy = 0.75 * amp * np.cos(2.0 * np.pi * gx / W - 0.3) * np.sin(np.pi * gy / H)
        img = cv2.remap(img, gx + dx, gy + dy, cv2.INTER_LINEAR, borderValue=(255, 255, 255))
    return img, ids, shade_map


def compute_post_band_mm2(ids, clean_labels, leaky_labels, cam, edge_tol_mm=0.35, aa_pad_px=1):
    """Estimate measurable core area (mm2) surviving the gate's 0.35 mm edge band + 1px AA widening."""
    clean_map = np.where(ids >= 0, np.r_[clean_labels, -1][ids], -1)
    leaky_map = np.where(ids >= 0, np.r_[leaky_labels, -1][ids], -1)
    tol = max(1, int(round(edge_tol_mm * cam['s']))) + aa_pad_px
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * tol + 1, 2 * tol + 1))
    band = cv2.dilate((edges(clean_map) | edges(leaky_map)).astype('u1'), kernel) > 0
    differ = (ids >= 0) & (clean_map != leaky_map)
    hard = differ & ~band
    px_mm2 = 1.0 / (cam['s'] ** 2)
    # Measure LARGEST single connected component (matching how the gate evaluates max_blob_mm2!)
    n, _, stats, _ = cv2.connectedComponentsWithStats(hard.astype('u1'), 8)
    max_comp_px = int(stats[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
    return float(max_comp_px * px_mm2), float(differ.sum() * px_mm2)


def find_single_defect(mesh, labels, ids, cam, from_slot, to_slot, target_core_mm2,
                       neighbor_slot=None, box=None, seed_pick='median'):
    """Grow a single compact contiguous visible defect anchored at the target boundary/feature until its
    largest connected post-band core component reaches `target_core_mm2`."""
    centers = mesh.triangles_center
    vis_counts = np.bincount(ids[ids >= 0], minlength=len(labels))
    vis_mask = vis_counts > 0
    cand_mask = vis_mask & (labels == from_slot - 1)
    if box is not None:
        x0, x1, z0, z1 = box
        cand_mask &= (centers[:, 0] >= x0) & (centers[:, 0] <= x1) & (centers[:, 2] >= z0) & (centers[:, 2] <= z1)
    if neighbor_slot is not None:
        a, b = mesh.face_adjacency.T
        nb_touch = np.zeros(len(labels), bool)
        d = ((labels[a] == from_slot - 1) & (labels[b] == neighbor_slot - 1))
        nb_touch[a[d]] = True
        d2 = ((labels[b] == from_slot - 1) & (labels[a] == neighbor_slot - 1))
        nb_touch[b[d2]] = True
        seed_pool = np.flatnonzero(cand_mask & nb_touch)
    else:
        seed_pool = np.flatnonzero(cand_mask)
    # Allow growing slightly outside box within the same slot so compact blobs don't clip artificially
    grow_pool = np.flatnonzero(vis_mask & (labels == from_slot - 1))
    if not len(seed_pool):
        raise RuntimeError(f'No seed faces for slot {from_slot}->{to_slot} nb={neighbor_slot} box={box}')
    med = np.median(centers[seed_pool], axis=0)
    seed = int(seed_pool[np.argmin(np.linalg.norm(centers[seed_pool] - med, axis=1))])
    dist_seed = np.linalg.norm(centers[grow_pool] - centers[seed], axis=1)
    ordered = grow_pool[np.argsort(dist_seed)]
    # Cap search window to reasonable local radius (<= 900 nearest faces)
    ordered = ordered[:min(len(ordered), 900)]

    lo, hi = 8, len(ordered)
    best_k = hi
    best_det = 0.0
    best_raw = 0.0
    tmp = labels.copy()
    tmp[ordered[:hi]] = to_slot - 1
    max_det, max_raw = compute_post_band_mm2(ids, labels, tmp, cam)
    if max_det < target_core_mm2:
        best_k, best_det, best_raw = hi, max_det, max_raw
    else:
        while lo <= hi:
            mid = (lo + hi) // 2
            tmp = labels.copy()
            tmp[ordered[:mid]] = to_slot - 1
            det, raw = compute_post_band_mm2(ids, labels, tmp, cam)
            if det >= target_core_mm2:
                best_k, best_det, best_raw = mid, det, raw
                hi = mid - 1
            else:
                lo = mid + 1
    patch = ordered[:best_k]
    leaky = labels.copy()
    leaky[patch] = to_slot - 1
    gt_surf = float(mesh.area_faces[patch].sum())
    gt_cent = centers[patch].mean(0)
    return leaky, patch, dict(
        from_slot=from_slot, to_slot=to_slot, neighbor_slot=neighbor_slot,
        target_core_mm2=target_core_mm2,
        gt_detectable_mm2=round(best_det, 3),
        actual_proj_mm2=round(best_raw, 3),
        surface_mm2=round(gt_surf, 3),
        face_count=int(len(patch)),
        centroid_mm=[round(float(x), 2) for x in gt_cent],
    )


def sample_clean_anchors(ids, labels, palette, shade_map, n_per_slot=3):
    """Pick clean, well-lit interior @x,y,r anchors from rendered clean ids for each visible slot."""
    anchors = {}
    for k in range(len(palette)):
        mask = (ids >= 0) & (np.r_[labels, -1][ids] == k)
        eroded = cv2.erode(mask.astype('u1'), np.ones((21, 21), 'u1')) > 0
        if eroded.sum() < 20:
            eroded = cv2.erode(mask.astype('u1'), np.ones((9, 9), 'u1')) > 0
        lit = eroded & (shade_map >= 0.88)
        pts_src = lit if lit.sum() >= 15 else (eroded if eroded.sum() >= 15 else mask)
        ys, xs = np.nonzero(pts_src)
        if len(xs) < 10:
            continue
        idx = np.linspace(0, len(xs) - 1, min(n_per_slot, len(xs)), dtype=int)
        r = 3 if eroded.sum() >= 30 else 2
        anchors[str(k + 1)] = [f'@{int(xs[i])},{int(ys[i])},{r}' for i in idx]
    return anchors


def run_gate(gate_py, mesh_p, lab_p, palette, img_p, out_dir, cam_p=None, protos_p=None, yaw_hint=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    approved_arg = f'{img_p}@{yaw_hint}' if yaw_hint is not None else str(img_p)
    cmd = [
        sys.executable, '-I', str(gate_py), str(mesh_p), str(out_dir),
        '--approved', approved_arg, '--labels', str(lab_p), '--palette', ','.join(palette),
    ]
    if cam_p is not None:
        cmd += ['--camera', str(cam_p)]
    if protos_p is not None:
        cmd += ['--prototypes', str(protos_p)]
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True)
    dt = round(time.perf_counter() - t0, 2)
    rep_p = out_dir / 'view1' / 'report.json'
    if not rep_p.exists():
        return dict(error=True, exit_code=res.returncode, stderr=res.stderr.decode('utf-8', errors='replace')[:300], runtime_s=dt)
    rep = json.loads(rep_p.read_text())
    return dict(error=False, exit_code=res.returncode, runtime_s=dt, report=rep)


def evaluate_single_defect(rep, defect_meta, clean_rep):
    """Strict attribution: did the PLANTED defect itself get detected and cause FAIL?"""
    gt_c = np.array(defect_meta['centroid_mm'])
    fs, ts = defect_meta['from_slot'], defect_meta['to_slot']
    blobs = rep['top_patches']
    # Collect ALL patches matching (from_slot, to_slot) within 5.0 mm of gt_centroid (handles split blobs!)
    matched_list = []
    other_clear = []
    for b in blobs:
        if b['centroid_mm'] is None:
            continue
        d = float(np.linalg.norm(np.array(b['centroid_mm']) - gt_c))
        if b['approved_slot'] == fs and b['model_slot'] == ts and d < 5.0:
            matched_list.append((d, b))
        elif not b['needs_review']:
            other_clear.append(b)
    # Pick largest clear match (since gate FAIL triggers on largest single blob > 0.6 mm2)
    clear_matches = [(d, b) for d, b in matched_list if not b['needs_review']]
    clear_matches.sort(key=lambda x: -x[1]['area_mm2'])
    all_matches = sorted(matched_list, key=lambda x: -x[1]['area_mm2'])
    best_d, matched = clear_matches[0] if clear_matches else (all_matches[0] if all_matches else (None, None))
    sum_clear_mm2 = round(sum(b['area_mm2'] for _, b in clear_matches), 3)
    detected_any = matched is not None
    detected_clear = bool(clear_matches)
    fig_px = max(1, rep['figure_pixels'])
    matched_pct = (100.0 * sum(b['pixels'] for _, b in clear_matches) / fig_px) if clear_matches else 0.0
    # Gate FAIL rule: largest single clear blob > 0.6 mm2 OR total clear error > 0.25%
    defect_caused_fail = bool(detected_clear and (matched['area_mm2'] > 0.6 or matched_pct > 0.25))
    area_ratio_det = round(matched['area_mm2'] / max(1e-6, defect_meta['gt_detectable_mm2']), 3) if matched else 0.0
    return dict(
        verdict=rep['verdict'],
        silhouette_iou=rep['silhouette_iou'],
        drift_rejected=bool(rep['shape_drift_mm'].get('rejected', False)),
        drift_median=rep['shape_drift_mm']['median'],
        drift_p95=rep['shape_drift_mm']['p95'],
        detected_any=detected_any,
        detected_clear=detected_clear,
        defect_caused_fail=defect_caused_fail,
        matched_mm2=matched['area_mm2'] if matched else 0.0,
        matched_sum_mm2=sum_clear_mm2,
        matched_fragments=len(clear_matches),
        area_ratio=area_ratio_det,
        dist_mm=round(best_d, 2) if best_d is not None else None,
        extra_clear_fps=len(other_clear),
        extra_clear_max_mm2=max((b['area_mm2'] for b in other_clear), default=0.0),
        clean_verdict=clean_rep['verdict'] if clean_rep else None,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--variants', nargs='*', default=['baseline', 'c1_3', 'c1_2b_3'])
    p.add_argument('--workers', type=int, default=3)
    p.add_argument('--dry-check', action='store_true')
    args = p.parse_args()

    work = SDIR / 'runs_v3'
    work.mkdir(parents=True, exist_ok=True)

    models = {}
    for key, path in [
        ('wedding', ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf'),
        ('mwd', ROOT / 'claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf'),
    ]:
        v, f, lab, pal = load_model(path)
        mesh = trimesh.Trimesh(v, f, process=False)
        mesh_p = work / f'{key}_mesh.npz'
        clean_lab_p = work / f'{key}_clean.npy'
        np.savez(mesh_p, v=v, f=f)
        np.save(clean_lab_p, lab)
        models[key] = dict(v=v, f=f, lab=lab, pal=pal, mesh=mesh, mesh_p=mesh_p, clean_lab_p=clean_lab_p)

    W, H = 900, 1200
    w_s = float(H * .8 / np.ptp(models['wedding']['v'][:, 2]))
    m_s = float(H * .8 / np.ptp(models['mwd']['v'][:, 2]))

    views = {
        'wed_front_d0':  dict(model='wedding', drift=0.0, yaw_hint=None, cam=dict(yaw=6.0, pitch=4.0, roll=1.0, s=w_s, tx=W/2+6, ty=H/2-5, k=0.003)),
        'wed_front_d12': dict(model='wedding', drift=1.2, yaw_hint=None, cam=dict(yaw=6.0, pitch=4.0, roll=1.0, s=w_s, tx=W/2+6, ty=H/2-5, k=0.003)),
        'wed_3q_d12':    dict(model='wedding', drift=1.2, yaw_hint=-28,  cam=dict(yaw=-28.0, pitch=2.0, roll=-0.5, s=w_s, tx=W/2-4, ty=H/2+4, k=0.0025)),
        'wed_back_d0':   dict(model='wedding', drift=0.0, yaw_hint=180,  cam=dict(yaw=180.0, pitch=3.0, roll=0.0, s=w_s, tx=W/2, ty=H/2, k=0.002)),
        'mwd_front_d0':  dict(model='mwd',     drift=0.0, yaw_hint=None, cam=dict(yaw=10.0, pitch=-2.0, roll=0.5, s=m_s, tx=W/2+4, ty=H/2-4, k=0.003)),
        'mwd_front_d12': dict(model='mwd',     drift=1.2, yaw_hint=None, cam=dict(yaw=10.0, pitch=-2.0, roll=0.5, s=m_s, tx=W/2+4, ty=H/2-4, k=0.003)),
        'mwd_3q_d12':    dict(model='mwd',     drift=1.2, yaw_hint=26,   cam=dict(yaw=26.0, pitch=-3.0, roll=-0.5, s=m_s, tx=W/2-3, ty=H/2+3, k=0.0025)),
    }

    for mkey in ('wedding', 'mwd'):
        md = models[mkey]
        raster = Raster(md['v'], md['f'])
        try:
            for vname, vd in views.items():
                if vd['model'] != mkey:
                    continue
                img, ids, smap = render_shaded(raster, md['mesh'], md['lab'], md['pal'], vd['cam'], (W, H), drift_mm=vd['drift'])
                img_p = work / f'{vname}_approved.png'
                cam_p = work / f'{vname}_cam.json'
                Image.fromarray(img).save(img_p)
                cam_p.write_text(json.dumps(vd['cam'], indent=1))
                vd['img_p'], vd['cam_p'], vd['ids'], vd['shade'] = img_p, cam_p, ids, smap
        finally:
            raster.ctx.release()

    # Format: (case_id, category, view_name, from_slot, to_slot, target_core_mm2, neighbor_slot, box, run_solved)
    defect_specs = [
        # Cat 1: Small leaks near garment boundaries (sub-0.6, RIGHT near 0.6 [0.85-1.2], and above-0.6!)
        ('c1_wed_border_sub04_d0',    'garment_border_sub06',  'wed_front_d0',  2, 1, 0.38, 1, (-26, -4, 18, 60), False),
        ('c1_wed_border_sub04_d12',   'garment_border_sub06',  'wed_front_d12', 2, 1, 0.38, 1, (-26, -4, 18, 60), True),
        ('c1_wed_border_near09_d0',   'garment_border_near06', 'wed_front_d0',  2, 1, 0.90, 1, (-26, -4, 18, 60), False),
        ('c1_wed_border_near09_d12',  'garment_border_near06', 'wed_front_d12', 2, 1, 0.90, 1, (-26, -4, 18, 60), True),
        # Exact analog of wedding_red_to_ivory_80 (red->ivory RIGHT next to gold border!)
        ('c1_wed_red_ivory_near10_d12','garment_border_near06','wed_front_d12', 2, 3, 1.00, 1, (-26, -4, 18, 60), True),
        ('c1_wed_coat_above22_d12',   'garment_border_above',  'wed_front_d12', 4, 1, 2.20, 1, (8, 42, 22, 72),   True),
        ('c1_mwd_collar_near10_d12',  'garment_border_near06', 'mwd_front_d12', 2, 1, 1.05, 1, (-24, 24, 118, 146), True),

        # Cat 2: Incorrect eye and eyebrow colors
        ('c2_wed_eye_near09_d12',     'eye_brow', 'wed_front_d12', 3, 5, 0.95, None, (-28, 28, 88, 114), True),
        ('c2_mwd_brow_near11_d12',    'eye_brow', 'mwd_front_d12', 2, 1, 1.10, 1,    (-26, 16, 172, 186), True),
        ('c2_mwd_iris_near09_d12',    'eye_brow', 'mwd_front_d12', 5, 1, 0.90, None, (-24, 16, 166, 178), False),

        # Cat 3: Hairline and beard-boundary mistakes (neighbor-slot bleed across hairline/beard!)
        ('c3_wed_beard_near10_d12',   'hair_beard', 'wed_front_d12', 6, 5, 1.05, 5, (2, 36, 80, 106),   True),
        ('c3_mwd_hair_near11_d12',    'hair_beard', 'mwd_front_d12', 3, 1, 1.15, 1, (-30, 26, 182, 206), True),

        # Cat 4: Hand-to-clothing color leakage (neighbor-slot bleed across hand/sleeve!)
        ('c4_wed_hand_near10_d12',    'hand_cloth', 'wed_front_d12', 5, 3, 1.05, 3, (-18, 12, 38, 70),   True),
        ('c4_mwd_hand_near12_d12',    'hand_cloth', 'mwd_front_d12', 1, 2, 1.20, 2, (-38, 38, 48, 108),  True),

        # Cat 5: Thin gold borders and jewelry (gold -> neighbor red / skin)
        ('c5_wed_goldborder_near10_d12', 'thin_gold_jewelry', 'wed_front_d12', 1, 2, 1.00, 2, (-28, -4, 16, 62),  True),
        ('c5_wed_jewelry_near09_d12',    'thin_gold_jewelry', 'wed_front_d12', 1, 5, 0.90, 5, (-34, -2, 92, 124), True),

        # Cat 7: Multiple camera angles (three-quarter & back, BOTH fixed & solved cameras!)
        ('c7_wed_3q_border_near11_d12',  'multi_angle', 'wed_3q_d12',  2, 1, 1.10, 1, (-28, -4, 16, 62), True),
        ('c7_wed_back_coat_above22_d0',  'multi_angle', 'wed_back_d0', 4, 3, 2.20, None, (-5, 44, 24, 74), True),
        ('c7_mwd_3q_hand_near12_d12',    'multi_angle', 'mwd_3q_d12',  1, 2, 1.20, 2, (-38, 38, 48, 108), True),
    ]

    calibrated = []
    print('=== CALIBRATING COMPACT SINGLE-DEFECT PATCHES (V3, AA-adjusted) ===', flush=True)
    for spec in defect_specs:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        vd = views[vname]
        md = models[vd['model']]
        leaky, patch, meta = find_single_defect(md['mesh'], md['lab'], vd['ids'], vd['cam'], fs, ts, tgt_core, nb_s, box)
        print(f'  {cid:31s}: faces={meta["face_count"]:3d} raw={meta["actual_proj_mm2"]:5.2f}mm2 '
              f'core={meta["gt_detectable_mm2"]:5.2f}mm2 (tgt {tgt_core:.2f}) slot {fs}->{ts} nb={nb_s}', flush=True)
        calibrated.append((spec, leaky, meta))

    if args.dry_check:
        return

    results = dict(clean_controls={}, defects={}, bad_anchors={}, real_photo_boundary={})

    # Helper to execute batch of gate jobs in parallel across subprocesses
    def exec_jobs(jobs):
        out_map = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_gate, *j['args'], **j['kwargs']): j['key'] for j in jobs}
            for fut in concurrent.futures.as_completed(futs):
                out_map[futs[fut]] = fut.result()
        return out_map

    # --- A. Clean Reference Controls ---
    print('\n=== RUNNING CLEAN REFERENCE CONTROLS ===', flush=True)
    clean_jobs = []
    for vname, vd in views.items():
        md = models[vd['model']]
        results['clean_controls'][vname] = {}
        for cam_mode in ('fixed', 'solved'):
            results['clean_controls'][vname][cam_mode] = {}
            for var in args.variants:
                odir = work / 'clean' / vname / cam_mode / var
                clean_jobs.append(dict(
                    key=(vname, cam_mode, var),
                    args=(GATES[var], md['mesh_p'], md['clean_lab_p'], md['pal'], vd['img_p'], odir),
                    kwargs=dict(cam_p=vd['cam_p'] if cam_mode == 'fixed' else None,
                                yaw_hint=vd['yaw_hint'] if cam_mode == 'solved' else None),
                ))
    clean_out = exec_jobs(clean_jobs)
    clean_reps = {}
    for vname in views:
        for cam_mode in ('fixed', 'solved'):
            for var in args.variants:
                rep = clean_out[(vname, cam_mode, var)].get('report')
                clean_reps[(vname, cam_mode, var)] = rep
                fp_clear = sum(not b['needs_review'] for b in rep['top_patches']) if rep else -1
                results['clean_controls'][vname][cam_mode][var] = dict(
                    verdict=rep['verdict'] if rep else 'ERR',
                    iou=rep['silhouette_iou'] if rep else 0,
                    hard_pct=rep['hard_mismatch_pct'] if rep else 0,
                    clear_fps=fp_clear,
                    max_clear_mm2=rep['largest_clear_error_mm2'] if rep else 0,
                    drift_rej=bool(rep['shape_drift_mm'].get('rejected', False)) if rep else None,
                    drift_p95=rep['shape_drift_mm']['p95'] if rep else None,
                    b_p95=rep['boundary_offset_mm']['p95'] if rep else None,
                )
                print(f'  clean {vname:14s} {cam_mode:6s} {var:8s}: {rep["verdict"]:12s} iou={rep["silhouette_iou"]:.4f} '
                      f'hard={rep["hard_mismatch_pct"]:.3f}% fp={fp_clear} max={rep["largest_clear_error_mm2"]:.2f} '
                      f'drift_rej={rep["shape_drift_mm"].get("rejected", False)}', flush=True)

    # --- B. Single-Defect Stress Cases ---
    print('\n=== RUNNING SINGLE-DEFECT STRESS CASES (19 cases, fixed + solved) ===', flush=True)
    defect_jobs = []
    meta_by_cid = {}
    for spec, leaky, meta in calibrated:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        vd = views[vname]
        md = models[vd['model']]
        lab_p = work / f'{cid}_leaky.npy'
        np.save(lab_p, leaky)
        meta_by_cid[cid] = (spec, meta)
        results['defects'][cid] = dict(category=cat, view=vname, drift_mm=vd['drift'], meta=meta, runs={})
        modes = ('fixed', 'solved') if do_solved else ('fixed',)
        for cam_mode in modes:
            results['defects'][cid]['runs'][cam_mode] = {}
            for var in args.variants:
                odir = work / 'defects' / cid / cam_mode / var
                defect_jobs.append(dict(
                    key=(cid, cam_mode, var),
                    args=(GATES[var], md['mesh_p'], lab_p, md['pal'], vd['img_p'], odir),
                    kwargs=dict(cam_p=vd['cam_p'] if cam_mode == 'fixed' else None,
                                yaw_hint=vd['yaw_hint'] if cam_mode == 'solved' else None),
                ))
    defect_out = exec_jobs(defect_jobs)
    for spec, _, meta in calibrated:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        modes = ('fixed', 'solved') if do_solved else ('fixed',)
        for cam_mode in modes:
            for var in args.variants:
                rep = defect_out[(cid, cam_mode, var)]['report']
                ev = evaluate_single_defect(rep, meta, clean_reps.get((vname, cam_mode, var)))
                results['defects'][cid]['runs'][cam_mode][var] = ev
                print(f'  {cid:31s} {cam_mode:6s} {var:8s}: {ev["verdict"]:12s} '
                      f'core={meta["gt_detectable_mm2"]:.2f}->obs={ev["matched_mm2"]:.2f}(sum={ev["matched_sum_mm2"]:.2f},n={ev["matched_fragments"]}) '
                      f'dist={str(ev["dist_mm"]):>4s} fail={str(ev["defect_caused_fail"]):5s} fp={ev["extra_clear_fps"]}', flush=True)

    # --- C. Category 6: Deliberately Incorrect Reference Anchors ---
    print('\n=== RUNNING BAD-ANCHOR CLEAN-MODEL CONTROLS ===', flush=True)
    anc_jobs = []
    anc_meta = {}
    for key, vname, bad_slot, donor_slot in [('wed_bad_anchor', 'wed_front_d12', '4', '1'), ('mwd_bad_anchor', 'mwd_front_d12', '2', '1')]:
        vd = views[vname]
        md = models[vd['model']]
        good_anc = sample_clean_anchors(vd['ids'], md['lab'], md['pal'], vd['shade'], n_per_slot=3)
        bad_anc = {k: list(v) for k, v in good_anc.items()}
        bad_pt = good_anc[donor_slot][0]
        bad_anc[bad_slot][-1] = bad_pt
        good_p = work / f'{key}_good.json'
        bad_p = work / f'{key}_bad.json'
        good_p.write_text(json.dumps(good_anc, indent=1))
        bad_p.write_text(json.dumps(bad_anc, indent=1))
        anc_meta[key] = (int(bad_slot), int(donor_slot), bad_pt)
        results['bad_anchors'][key] = dict(bad_slot=int(bad_slot), donor_slot=int(donor_slot), bad_anchor=bad_pt, runs={})
        for tag, ap in (('good_anchors', good_p), ('bad_anchor', bad_p)):
            results['bad_anchors'][key]['runs'][tag] = {}
            for var in args.variants:
                odir = work / 'anchors' / key / tag / var
                anc_jobs.append(dict(
                    key=(key, tag, var),
                    args=(GATES[var], md['mesh_p'], md['clean_lab_p'], md['pal'], vd['img_p'], odir),
                    kwargs=dict(cam_p=vd['cam_p'], protos_p=ap),
                ))
    anc_out = exec_jobs(anc_jobs)
    for key, (bad_slot, donor_slot, bad_pt) in anc_meta.items():
        for tag in ('good_anchors', 'bad_anchor'):
            for var in args.variants:
                rep = anc_out[(key, tag, var)]['report']
                flagged_bad = any(s['anchor'] == bad_pt and s['slot'] == bad_slot for s in rep['suspect_anchors'])
                results['bad_anchors'][key]['runs'][tag][var] = dict(
                    verdict=rep['verdict'],
                    suspect_count=len(rep['suspect_anchors']),
                    flagged_bad_anchor=flagged_bad,
                    amb_pct=rep['ambiguous_pct'],
                    hard_pct=rep['hard_mismatch_pct'],
                    clear_fps=sum(not b['needs_review'] for b in rep['top_patches']),
                )
                print(f'  {key:16s} {tag:12s} {var:8s}: {rep["verdict"]:12s} suspects={len(rep["suspect_anchors"])} '
                      f'flagged_bad={flagged_bad} amb={rep["ambiguous_pct"]:.2f}% hard={rep["hard_mismatch_pct"]:.3f}%', flush=True)

    # --- D. Real-Photo Single-Defect Boundary Sensitivity Check (Wedding & MWD real approved images!) ---
    print('\n=== RUNNING REAL-PHOTO BOUNDARY DEFECT STRESS CASES ===', flush=True)
    real_specs = [
        # Reproduces wedding_red_to_ivory_80 + additional boundary leaks on REAL wedding & MWD approved photos!
        ('real_wed_red_ivory_80',  'wedding', ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json',
         ROOT / 'neon works/experiment-01/baseline/wedding_reviewed/view1/camera.json',
         2, 3, 1.0, 1, (-26, -4, 18, 60)),
        ('real_wed_red_gold_120',  'wedding', ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json',
         ROOT / 'neon works/experiment-01/baseline/wedding_reviewed/view1/camera.json',
         2, 1, 1.1, 1, (-26, -4, 18, 60)),
        ('real_wed_hand_ivory',    'wedding', ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json',
         ROOT / 'neon works/experiment-01/baseline/wedding_reviewed/view1/camera.json',
         5, 3, 1.1, 3, (-18, 12, 38, 70)),
        ('real_mwd_hand_black',    'mwd', ROOT / 'claude works/man-with-drink-r2/approved-front.png',
         ROOT / 'claude works/man-with-drink-r2/anchors.json',
         ROOT / 'neon works/experiment-01/baseline/mwd_r2/view1/camera.json',
         1, 2, 1.2, 2, (-38, 38, 48, 108)),
    ]
    real_jobs = []
    real_metas = {}
    for mkey in ('wedding', 'mwd'):
        md = models[mkey]
        raster = Raster(md['v'], md['f'])
        try:
            for rcid, rk, img_p, protos_p, cam_p, fs, ts, tgt_core, nb_s, box in real_specs:
                if rk != mkey:
                    continue
                cam = json.loads(cam_p.read_text())
                W_r, H_r = Image.open(img_p).size
                ids_r = raster.ids(cam, (W_r, H_r))
                leaky, patch, meta = find_single_defect(md['mesh'], md['lab'], ids_r, cam, fs, ts, tgt_core, nb_s, box)
                lab_p = work / f'{rcid}_leaky.npy'
                np.save(lab_p, leaky)
                real_metas[rcid] = meta
                results['real_photo_boundary'][rcid] = dict(meta=meta, runs={})
                for cam_mode in ('fixed', 'solved'):
                    results['real_photo_boundary'][rcid]['runs'][cam_mode] = {}
                    for var in args.variants:
                        odir = work / 'real_boundary' / rcid / cam_mode / var
                        real_jobs.append(dict(
                            key=(rcid, cam_mode, var),
                            args=(GATES[var], md['mesh_p'], lab_p, md['pal'], img_p, odir),
                            kwargs=dict(cam_p=cam_p if cam_mode == 'fixed' else None, protos_p=protos_p),
                        ))
        finally:
            raster.ctx.release()
    real_out = exec_jobs(real_jobs)
    for rcid, meta in real_metas.items():
        for cam_mode in ('fixed', 'solved'):
            for var in args.variants:
                rep = real_out[(rcid, cam_mode, var)]['report']
                ev = evaluate_single_defect(rep, meta, None)
                results['real_photo_boundary'][rcid]['runs'][cam_mode][var] = ev
                print(f'  {rcid:24s} {cam_mode:6s} {var:8s}: {ev["verdict"]:12s} '
                      f'core={meta["gt_detectable_mm2"]:.2f}->obs={ev["matched_mm2"]:.2f}(sum={ev["matched_sum_mm2"]:.2f}) '
                      f'dist={str(ev["dist_mm"]):>4s} fail={str(ev["defect_caused_fail"]):5s}', flush=True)

    out_json = SDIR / 'stress_results_v3.json'
    out_json.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print('\nSaved', out_json)


if __name__ == '__main__':
    main()
