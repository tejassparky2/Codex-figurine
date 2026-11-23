"""Real-photo defect-sensitivity stress test for Experiment #1.

Plants genuine visible color leaks on REAL approved-photo jobs (wedding-couple and man-with-drink-r2)
using the exact solved baseline camera, and verifies that the gate detects every planted leak at its
true 3D centroid without optical flow hiding or shrinking the defect.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
GATE = ROOT / 'wedding-u1-skill' / 'coloring' / 'approved_match.py'
sys.path.insert(0, str(ROOT / 'wedding-u1-skill' / 'coloring'))
from approved_match import Raster, load_model  # noqa: E402


def plant_leak(model_path, cam_path, img_path, protos_path, from_slot, to_slot, n_faces, out_dir, extra_args, seed_filter=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    v, f, labels, palette = load_model(model_path)
    cam = json.loads(Path(cam_path).read_text())
    from PIL import Image
    W, H = Image.open(img_path).size
    raster = Raster(v, f)
    ids = raster.ids(cam, (W, H))
    visible = np.unique(ids[ids >= 0])
    # Pick a deterministic interior visible seed of from_slot (1-based)
    cand = visible[labels[visible] == from_slot - 1]
    centers = v[f].mean(1)
    pool = cand[seed_filter(centers[cand])] if seed_filter is not None else cand
    if not len(pool):
        pool = cand
    med = np.median(centers[pool], axis=0)
    seed = pool[np.argmin(np.linalg.norm(centers[pool] - med, axis=1))]
    order = np.argsort(np.linalg.norm(centers[cand] - centers[seed], axis=1))
    patch = cand[order[:n_faces]]
    leaky = labels.copy()
    leaky[patch] = to_slot - 1
    mesh_p = out_dir / 'mesh.npz'
    lab_p = out_dir / 'leaky.npy'
    np.savez(mesh_p, v=v, f=f)
    np.save(lab_p, leaky)
    gt_centroid = centers[patch].mean(0)
    gt_area = float(trimesh.Trimesh(v, f, process=False).area_faces[patch].sum())

    cmd = [
        sys.executable, '-I', str(GATE), str(mesh_p), str(out_dir / 'gate'),
        '--approved', str(img_path), '--prototypes', str(protos_path),
        '--camera', str(cam_path), '--labels', str(lab_p), '--palette', ','.join(palette),
    ] + extra_args
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True)
    rep = json.loads((out_dir / 'gate' / 'view1' / 'report.json').read_text())
    # Find closest reported clear (non-review) patch matching (from_slot, to_slot)
    hits = [
        (float(np.linalg.norm(np.array(b['centroid_mm']) - gt_centroid)), b)
        for b in rep['top_patches']
        if b['centroid_mm'] is not None and b['approved_slot'] == from_slot and b['model_slot'] == to_slot
    ]
    hits.sort(key=lambda x: x[0])
    best = hits[0] if hits else None
    return dict(
        verdict=rep['verdict'],
        exit_code=res.returncode,
        planted_faces=int(len(patch)),
        planted_mm2=round(gt_area, 2),
        planted_centroid_mm=[round(float(x), 2) for x in gt_centroid],
        detected=bool(best and best[0] < 4.0 and not best[1]['needs_review']),
        detected_as_review=bool(best and best[0] < 4.0 and best[1]['needs_review']),
        nearest_dist_mm=round(best[0], 2) if best else None,
        detected_patch_mm2=best[1]['area_mm2'] if best else None,
        drift_mm=rep['shape_drift_mm'],
        hard_mismatch_pct=rep['hard_mismatch_pct'],
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('--camera-from', default='baseline')
    p.add_argument('--extra-args', nargs='*', default=[])
    args = p.parse_args()
    out_root = EXP_DIR / args.name / 'leak_stress'
    cam_root = EXP_DIR / args.camera_from
    results = {}
    # 1. Wedding-couple real art: maroon (4) -> gold (1), 250 faces
    results['wedding_maroon_to_gold_250'] = plant_leak(
        ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf',
        cam_root / 'wedding_reviewed' / 'view1' / 'camera.json',
        ROOT / 'jobs/wedding-couple/judge/approved-front.png',
        ROOT / 'jobs/wedding-couple/judge/anchors.json',
        4, 1, 250, out_root / 'wedding_maroon_to_gold_250', args.extra_args,
    )
    # 2. Wedding-couple real art: small 80-face red (2) -> ivory (3)
    results['wedding_red_to_ivory_80'] = plant_leak(
        ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf',
        cam_root / 'wedding_reviewed' / 'view1' / 'camera.json',
        ROOT / 'jobs/wedding-couple/judge/approved-front.png',
        ROOT / 'jobs/wedding-couple/judge/anchors.json',
        2, 3, 80, out_root / 'wedding_red_to_ivory_80', args.extra_args,
    )
    # 3. Man-with-drink-r2 real photo: black shirt (2) -> skin (1), 200 faces
    results['mwd_r2_black_to_skin_200'] = plant_leak(
        ROOT / 'claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf',
        cam_root / 'mwd_r2' / 'view1' / 'camera.json',
        ROOT / 'claude works/man-with-drink-r2/reference/photo-front.jpg',
        ROOT / 'claude works/man-with-drink-r2/judge/anchors.json',
        2, 1, 200, out_root / 'mwd_r2_black_to_skin_200', args.extra_args,
    )
    # 4. Man-with-drink-r2 real photo: skin forehead (1) -> black (2), 160 faces
    results['mwd_r2_skin_to_black_160'] = plant_leak(
        ROOT / 'claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf',
        cam_root / 'mwd_r2' / 'view1' / 'camera.json',
        ROOT / 'claude works/man-with-drink-r2/reference/photo-front.jpg',
        ROOT / 'claude works/man-with-drink-r2/judge/anchors.json',
        1, 2, 160, out_root / 'mwd_r2_skin_to_black_160', args.extra_args,
        seed_filter=lambda c: (c[:, 2] > 182) & (c[:, 2] < 194) & (np.abs(c[:, 0]) < 12),
    )
    (out_root / 'leak_stress_summary.json').write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    for k, v in results.items():
        print(f'[{k:28s}] verdict={v["verdict"]:12s} detected={v["detected"]} (rev={v["detected_as_review"]}) '
              f'planted={v["planted_mm2"]}mm2 -> det={v["detected_patch_mm2"]}mm2 dist={v["nearest_dist_mm"]}mm drift_p95={v["drift_mm"]["p95"]}')


if __name__ == '__main__':
    main()
