"""Targeted high-signal Change 2B stress suite (V4):
1. Clean-Reference Synthetic Single-Defect Suite (14 cases across ALL 7 categories, wedding + MWD,
   front + 3/4 + back, zero-drift + 1.2 mm drift, fixed + independently solved cameras), calibrated
   specifically so baseline observes defects spanning sub-0.6 mm2 (0.25-0.45), near-0.6 mm2 (0.65-1.4),
   and clear >1.5 mm2 — testing whether Change 2B hides defects or demotes FAIL -> PASS.
2. Clean-Reference Bad-Anchor Controls (wedding + MWD).
3. Real-Photo Single-Defect Boundary Suite (7 cases on REAL wedding-couple & man-with-drink-r2
   approved photos, fixed + independently solved cameras) testing real Tripo drift + real lighting.
"""
import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import trimesh
from PIL import Image

SDIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SDIR))
from run_stress_suite import (  # noqa: E402
    GATES,
    ROOT,
    Raster,
    evaluate_single_defect,
    find_single_defect,
    load_model,
    render_shaded,
    run_gate,
    sample_clean_anchors,
)


def exec_jobs(jobs, workers=4):
    out_map = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_gate, *j['args'], **j['kwargs']): j['key'] for j in jobs}
        for fut in concurrent.futures.as_completed(futs):
            out_map[futs[fut]] = fut.result()
    return out_map


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--variants', nargs='*', default=['baseline', 'c1_3', 'c1_2b_3'])
    p.add_argument('--workers', type=int, default=4)
    args = p.parse_args()

    work = SDIR / 'runs_v4'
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

    # Calibrated core sizes chosen from V3 empirical mapping (observed_baseline ~= 0.45*core on wed, ~0.35*core on mwd under 1.2 mm drift!)
    # Sub-0.6 cases target obs ~0.25-0.45 mm2; Near-0.6 cases target obs ~0.75-1.35 mm2; Clear cases target obs ~1.8-3.5 mm2!
    defect_specs = [
        # Cat 1: Garment boundaries (sub-0.6, near-0.6 FAIL boundary, above-0.6; d0 & d12; wedding & MWD)
        ('c1_wed_border_sub04_d12',    'garment_border_sub06',  'wed_front_d12', 2, 1, 1.05, 1, (-26, -4, 18, 60), True),
        ('c1_wed_border_near09_d0',    'garment_border_near06', 'wed_front_d0',  2, 1, 1.85, 1, (-26, -4, 18, 60), False),
        ('c1_wed_border_near09_d12',   'garment_border_near06', 'wed_front_d12', 2, 1, 1.85, 1, (-26, -4, 18, 60), True),
        ('c1_wed_red_ivory_near10_d12','garment_border_near06', 'wed_front_d12', 2, 3, 1.85, 1, (-26, -4, 18, 60), True),
        ('c1_wed_coat_above22_d12',    'garment_border_above',  'wed_front_d12', 4, 1, 2.40, 1, (8, 42, 22, 72),   True),
        ('c1_mwd_collar_near10_d12',   'garment_border_near06', 'mwd_front_d12', 2, 1, 3.20, 1, (-24, 24, 118, 146), True),

        # Cat 2: Incorrect eye and eyebrow colors
        ('c2_wed_eye_near09_d12',      'eye_brow', 'wed_front_d12', 3, 5, 1.65, None, (-28, 28, 88, 114), True),
        ('c2_mwd_brow_near10_d12',     'eye_brow', 'mwd_front_d12', 2, 1, 3.40, 1,    (-26, 16, 172, 186), True),

        # Cat 3: Hairline and beard-boundary mistakes
        ('c3_wed_beard_near10_d12',    'hair_beard', 'wed_front_d12', 6, 5, 1.75, 5, (2, 36, 80, 106),   True),
        ('c3_mwd_hair_near10_d12',     'hair_beard', 'mwd_front_d12', 3, 1, 3.40, 1, (-30, 26, 182, 206), True),

        # Cat 4: Hand-to-clothing color leakage
        ('c4_wed_hand_near10_d12',     'hand_cloth', 'wed_front_d12', 5, 3, 1.85, 3, (-18, 12, 38, 70),   True),
        ('c4_mwd_hand_near11_d12',     'hand_cloth', 'mwd_front_d12', 1, 2, 3.40, 2, (-38, 38, 48, 108),  True),

        # Cat 5: Thin gold borders and jewelry
        ('c5_wed_goldborder_near10_d12','thin_gold_jewelry', 'wed_front_d12', 1, 2, 2.20, 2, (-28, -4, 16, 62),  True),
        ('c5_wed_jewelry_near09_d12',   'thin_gold_jewelry', 'wed_front_d12', 1, 5, 1.75, 5, (-34, -2, 92, 124), True),

        # Cat 7: Multiple camera angles (3/4 and back, fixed + solved)
        ('c7_wed_3q_border_near10_d12', 'multi_angle', 'wed_3q_d12',  2, 1, 2.10, 1, (-28, -4, 16, 62), True),
        ('c7_wed_back_coat_above22_d0', 'multi_angle', 'wed_back_d0', 4, 3, 2.20, None, (-5, 44, 24, 74), True),
        ('c7_mwd_3q_hand_near11_d12',   'multi_angle', 'mwd_3q_d12',  1, 2, 3.40, 2, (-38, 38, 48, 108), True),
    ]

    calibrated = []
    print('=== 1. CALIBRATING SYNTHETIC SINGLE DEFECTS (V4) ===', flush=True)
    for spec in defect_specs:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        vd = views[vname]
        md = models[vd['model']]
        leaky, _, meta = find_single_defect(md['mesh'], md['lab'], vd['ids'], vd['cam'], fs, ts, tgt_core, nb_s, box)
        print(f'  {cid:31s}: faces={meta["face_count"]:3d} raw={meta["actual_proj_mm2"]:5.2f} core={meta["gt_detectable_mm2"]:5.2f} slot {fs}->{ts}', flush=True)
        calibrated.append((spec, leaky, meta))

    results = dict(clean_controls={}, defects={}, bad_anchors={}, real_photo_boundary={})

    # Clean controls (fast, all 7 views x 2 cam modes)
    print('\n=== 2. CLEAN REFERENCE CONTROLS ===', flush=True)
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
    clean_out = exec_jobs(clean_jobs, args.workers)
    clean_reps = {}
    for vname in views:
        for cam_mode in ('fixed', 'solved'):
            for var in args.variants:
                rep = clean_out[(vname, cam_mode, var)]['report']
                clean_reps[(vname, cam_mode, var)] = rep
                fp_clear = sum(not b['needs_review'] for b in rep['top_patches'])
                results['clean_controls'][vname][cam_mode][var] = dict(
                    verdict=rep['verdict'], iou=rep['silhouette_iou'], hard_pct=rep['hard_mismatch_pct'],
                    clear_fps=fp_clear, max_clear_mm2=rep['largest_clear_error_mm2'],
                    drift_rej=bool(rep['shape_drift_mm'].get('rejected', False)),
                    drift_p95=rep['shape_drift_mm']['p95'], b_p95=rep['boundary_offset_mm']['p95'],
                )
                print(f'  clean {vname:14s} {cam_mode:6s} {var:8s}: {rep["verdict"]:12s} iou={rep["silhouette_iou"]:.4f} '
                      f'hard={rep["hard_mismatch_pct"]:.3f}% fp={fp_clear} bp95={rep["boundary_offset_mm"]["p95"]:.2f}', flush=True)

    # Synthetic Single-Defect Suite
    print('\n=== 3. SYNTHETIC SINGLE-DEFECT STRESS CASES (17 cases, fixed + solved) ===', flush=True)
    defect_jobs = []
    for spec, leaky, meta in calibrated:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        vd = views[vname]
        md = models[vd['model']]
        lab_p = work / f'{cid}_leaky.npy'
        np.save(lab_p, leaky)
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
    defect_out = exec_jobs(defect_jobs, args.workers)
    for spec, _, meta in calibrated:
        cid, cat, vname, fs, ts, tgt_core, nb_s, box, do_solved = spec
        modes = ('fixed', 'solved') if do_solved else ('fixed',)
        for cam_mode in modes:
            for var in args.variants:
                rep = defect_out[(cid, cam_mode, var)]['report']
                ev = evaluate_single_defect(rep, meta, clean_reps.get((vname, cam_mode, var)))
                results['defects'][cid]['runs'][cam_mode][var] = ev
                print(f'  {cid:31s} {cam_mode:6s} {var:8s}: {ev["verdict"]:12s} '
                      f'obs={ev["matched_mm2"]:4.2f}(sum={ev["matched_sum_mm2"]:4.2f},n={ev["matched_fragments"]}) '
                      f'd={str(ev["dist_mm"]):>4s} fail={str(ev["defect_caused_fail"]):5s} fp={ev["extra_clear_fps"]}', flush=True)

    # Category 6: Bad-Anchor Clean-Model Controls
    print('\n=== 4. BAD-ANCHOR CLEAN-MODEL CONTROLS ===', flush=True)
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
    anc_out = exec_jobs(anc_jobs, args.workers)
    for key, (bad_slot, donor_slot, bad_pt) in anc_meta.items():
        for tag in ('good_anchors', 'bad_anchor'):
            for var in args.variants:
                rep = anc_out[(key, tag, var)]['report']
                flagged_bad = any(s['anchor'] == bad_pt and s['slot'] == bad_slot for s in rep['suspect_anchors'])
                results['bad_anchors'][key]['runs'][tag][var] = dict(
                    verdict=rep['verdict'], suspect_count=len(rep['suspect_anchors']),
                    flagged_bad_anchor=flagged_bad, amb_pct=rep['ambiguous_pct'],
                    hard_pct=rep['hard_mismatch_pct'], clear_fps=sum(not b['needs_review'] for b in rep['top_patches']),
                )
                print(f'  {key:16s} {tag:12s} {var:8s}: {rep["verdict"]:12s} suspects={len(rep["suspect_anchors"])} '
                      f'flagged_bad={flagged_bad} amb={rep["ambiguous_pct"]:.2f}%', flush=True)

    # Real-Photo Single-Defect Boundary Sensitivity Suite (7 cases on real wedding & MWD photos!)
    print('\n=== 5. REAL-PHOTO SINGLE-DEFECT BOUNDARY STRESS CASES (7 cases, fixed + solved) ===', flush=True)
    wed_img = ROOT / 'jobs/wedding-couple/judge/approved-front.png'
    wed_anc = ROOT / 'jobs/wedding-couple/judge/anchors.json'
    wed_cam = ROOT / 'neon works/experiment-01/baseline/wedding_reviewed/view1/camera.json'
    mwd_img = ROOT / 'jobs/man-with-drink/judge/approved-front.jpg'
    mwd_anc = ROOT / 'claude works/man-with-drink-r2/judge/anchors.json'
    mwd_cam = ROOT / 'neon works/experiment-01/baseline/mwd_r2/view1/camera.json'

    real_specs = [
        # Cat 1: Garment border (exact wedding red->ivory next to gold + red->gold + MWD collar)
        ('real_wed_red_ivory_near',   'wedding', wed_img, wed_anc, wed_cam, 2, 3, 1.35, 1, (-26, -4, 18, 60)),
        ('real_wed_red_gold_near',    'wedding', wed_img, wed_anc, wed_cam, 2, 1, 1.50, 1, (-26, -4, 18, 60)),
        # Cat 2: Eye white -> skin on real wedding photo
        ('real_wed_eye_near',         'wedding', wed_img, wed_anc, wed_cam, 3, 5, 1.35, None, (-28, 28, 88, 114)),
        # Cat 3: Beard -> skin on real wedding photo
        ('real_wed_beard_near',       'wedding', wed_img, wed_anc, wed_cam, 6, 5, 1.45, 5, (2, 36, 80, 106)),
        # Cat 4: Hand -> ivory dress on real wedding photo + Hand -> black jacket on real MWD photo
        ('real_wed_hand_ivory_near',  'wedding', wed_img, wed_anc, wed_cam, 5, 3, 1.50, 3, (-18, 12, 38, 70)),
        ('real_mwd_hand_black_near',  'mwd',     mwd_img, mwd_anc, mwd_cam, 1, 2, 2.20, 2, (-38, 38, 48, 108)),
        # Cat 5: Thin gold saree border -> red on real wedding photo
        ('real_wed_goldborder_near',  'wedding', wed_img, wed_anc, wed_cam, 1, 2, 1.60, 2, (-28, -4, 16, 62)),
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
                leaky, _, meta = find_single_defect(md['mesh'], md['lab'], ids_r, cam, fs, ts, tgt_core, nb_s, box)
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
    real_out = exec_jobs(real_jobs, args.workers)
    for rcid, meta in real_metas.items():
        for cam_mode in ('fixed', 'solved'):
            for var in args.variants:
                rep = real_out[(rcid, cam_mode, var)]['report']
                ev = evaluate_single_defect(rep, meta, None)
                results['real_photo_boundary'][rcid]['runs'][cam_mode][var] = ev
                print(f'  {rcid:26s} {cam_mode:6s} {var:8s}: {ev["verdict"]:12s} '
                      f'obs={ev["matched_mm2"]:4.2f}(sum={ev["matched_sum_mm2"]:4.2f},n={ev["matched_fragments"]}) '
                      f'd={str(ev["dist_mm"]):>4s} fail={str(ev["defect_caused_fail"]):5s}', flush=True)

    out_json = SDIR / 'stress_results_v4.json'
    out_json.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print('\nSaved', out_json)


if __name__ == '__main__':
    main()
