"""Controlled benchmark runner for Experiment #1 (approved_match.py ablations).

Runs the full mandatory validation suite on identical inputs and cameras (optional --camera-dir),
recording every verdict, metric, runtime, suspect anchor, and output artifact.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / 'wedding-u1-skill' / 'coloring' / 'approved_match.py'
SELFTEST = ROOT / 'wedding-u1-skill' / 'coloring' / 'approved_match_selftest.py'
EXP_DIR = Path(__file__).resolve().parent
FIX = EXP_DIR / 'fixtures'


def run_cmd(cmd, cwd=ROOT):
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=cwd, capture_output=True)
    dt = round(time.perf_counter() - t0, 2)
    def dec(b):
        for enc in ('utf-8', 'cp1252'):
            try:
                return b.decode(enc)
            except UnicodeDecodeError:
                pass
        return b.decode('utf-8', errors='replace')
    return res.returncode, dec(res.stdout), dec(res.stderr), dt


def extract_report(rep_path):
    if not rep_path.exists():
        return None
    r = json.loads(rep_path.read_text())
    return dict(
        verdict=r['verdict'],
        reasons=r.get('reasons', []),
        silhouette_iou=r['silhouette_iou'],
        shape_drift_mm=r['shape_drift_mm'],
        ambiguous_pct=r['ambiguous_pct'],
        hard_mismatch_pct=r['hard_mismatch_pct'],
        consistent_close_call_pct=r.get('consistent_close_call_pct'),
        edge_band_mismatch_pct=r['edge_band_mismatch_pct'],
        boundary_offset_mm=r['boundary_offset_mm'],
        suspect_anchors=r['suspect_anchors'],
        suspect_anchor_count=len(r['suspect_anchors']),
        patches=r['patches'],
        review_patches=r['review_patches'],
        largest_patch_mm2=r['largest_patch_mm2'],
        largest_clear_error_mm2=r['largest_clear_error_mm2'],
        per_slot=r['per_slot'],
        ambiguous_summary=r.get('ambiguous_summary'),
        tiles=r.get('tiles'),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument('name', help='Run folder name inside neon works/experiment-01/ (e.g. baseline, stepA_anchors)')
    p.add_argument('--extra-args', nargs='*', default=[], help='Extra CLI args passed to approved_match.py')
    p.add_argument('--camera-from', help='Optional prior run name whose solved camera.json files are reused for identical-camera comparison')
    p.add_argument('--skip-selftest', action='store_true')
    args = p.parse_args()

    out_root = EXP_DIR / args.name
    out_root.mkdir(parents=True, exist_ok=True)
    cam_root = (EXP_DIR / args.camera_from) if args.camera_from else None
    py = sys.executable

    summary = dict(run=args.name, extra_args=args.extra_args, camera_from=args.camera_from, cases={})

    # 1. Self-tests (clean + 1500-face leak + 30-face leak)
    if not args.skip_selftest:
        for faces in (1500, 30):
            key = f'selftest_{faces}'
            wdir = out_root / key
            # NOTE: approved_match_selftest.py invokes approved_match.py directly with default args
            cmd = [py, '-I', str(SELFTEST), str(ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf'), str(wdir), '--patch-faces', str(faces)]
            code, out, err, dt = run_cmd(cmd)
            (wdir / 'selftest.log').write_text(out + '\n' + err, encoding='utf-8')
            clean_rep = extract_report(wdir / 'clean' / 'view1' / 'report.json')
            leaky_rep = extract_report(wdir / 'leaky' / 'view1' / 'report.json')
            summary['cases'][key] = dict(
                exit_code=code, runtime_s=dt, stdout=out.strip().splitlines(),
                clean=clean_rep, leaky=leaky_rep,
            )
            print(f'[{key}] exit={code} ({dt}s) clean={clean_rep and clean_rep["verdict"]} leaky={leaky_rep and leaky_rep["verdict"]}', flush=True)

    # 2. Real model & bad-anchor cases
    cases = [
        ('wedding_reviewed',
         ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf',
         ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json'),
        ('wedding_leak',
         ROOT / 'Wedding-leak-candidate-guide.3mf',
         ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json'),
        ('wedding_contours',
         ROOT / 'codex works/Wedding-contours-guide.3mf',
         ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         ROOT / 'jobs/wedding-couple/judge/anchors.json'),
        ('bad_anchor_wedding',
         ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf',
         ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         FIX / 'anchors_bad_wedding.json'),
        ('bad_anchor_wedding_fresh',
         ROOT / 'Wedding-150mm-reviewed-paint-guide.3mf',
         ROOT / 'jobs/wedding-couple/judge/approved-front.png',
         FIX / 'anchors_bad_wedding_fresh.json'),
        ('mwd_r1',
         ROOT / 'claude works/man-with-drink/out/Man-with-drink-220mm-finish-guide.3mf',
         ROOT / 'jobs/man-with-drink/judge/approved-front.jpg',
         ROOT / 'jobs/man-with-drink/judge/anchors.json'),
        ('mwd_r2',
         ROOT / 'claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf',
         ROOT / 'claude works/man-with-drink-r2/reference/photo-front.jpg',
         ROOT / 'claude works/man-with-drink-r2/judge/anchors.json'),
        ('bad_anchor_mwd',
         ROOT / 'claude works/man-with-drink/out/Man-with-drink-220mm-finish-guide.3mf',
         ROOT / 'jobs/man-with-drink/judge/approved-front.jpg',
         FIX / 'anchors_bad_mwd.json'),
        ('bad_anchor_mwd_fresh',
         ROOT / 'claude works/man-with-drink/out/Man-with-drink-220mm-finish-guide.3mf',
         ROOT / 'jobs/man-with-drink/judge/approved-front.jpg',
         FIX / 'anchors_bad_mwd_fresh.json'),
    ]

    for key, model, img, protos in cases:
        odir = out_root / key
        cmd = [py, '-I', str(GATE), str(model), str(odir), '--approved', str(img), '--prototypes', str(protos)]
        if cam_root is not None:
            # Reuse camera from matching case (or wedding_reviewed for bad_anchor_wedding, mwd_r1 for bad_anchor_mwd)
            cam_case = {
                'bad_anchor_wedding': 'wedding_reviewed',
                'bad_anchor_wedding_fresh': 'wedding_reviewed',
                'bad_anchor_mwd': 'mwd_r1',
                'bad_anchor_mwd_fresh': 'mwd_r1',
            }.get(key, key)
            cam_file = cam_root / cam_case / 'view1' / 'camera.json'
            if cam_file.exists():
                cmd += ['--camera', str(cam_file)]
        cmd += args.extra_args
        code, out, err, dt = run_cmd(cmd)
        rep = extract_report(odir / 'view1' / 'report.json')
        summary['cases'][key] = dict(
            exit_code=code, runtime_s=dt, command=cmd, report=rep,
            stderr=err.strip() if err.strip() else None,
        )
        if rep:
            print(f'[{key:20s}] {rep["verdict"]:12s} iou={rep["silhouette_iou"]:.4f} '
                  f'amb={rep["ambiguous_pct"]:5.2f}% hard={rep["hard_mismatch_pct"]:6.3f}% '
                  f'suspects={rep["suspect_anchor_count"]} patches={rep["patches"]}(rev={rep["review_patches"]}) '
                  f'max_clear={rep["largest_clear_error_mm2"]:6.2f} drift_p95={rep["shape_drift_mm"]["p95"]} '
                  f'b_p95={rep["boundary_offset_mm"]["p95"]} ({dt}s)', flush=True)
        else:
            print(f'[{key:20s}] ERROR exit={code} ({dt}s): {err[:200]}', flush=True)

    (out_root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print('Saved', out_root / 'summary.json')


if __name__ == '__main__':
    main()
