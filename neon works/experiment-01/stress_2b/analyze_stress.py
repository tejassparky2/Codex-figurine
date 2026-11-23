"""Summarize stress_results_v2.json and build 3-way visual patch comparison sheets (Baseline vs C1+3 vs C1+2B+3)."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SDIR = Path(__file__).resolve().parent


def summarize(data):
    variants = ['baseline', 'c1_3', 'c1_2b_3']
    print('=== 1. CLEAN REFERENCE CONTROLS (False Positives & Registration) ===')
    for cam_mode in ('fixed', 'solved'):
        print(f'\n-- Camera mode: {cam_mode} --')
        for var in variants:
            rows = [v[cam_mode][var] for v in data['clean_controls'].values() if cam_mode in v]
            passes = sum(r['verdict'] == 'PASS' for r in rows)
            fps = sum(r['clear_fps'] for r in rows)
            mean_iou = float(np.mean([r['iou'] for r in rows]))
            mean_hard = float(np.mean([r['hard_pct'] for r in rows]))
            mean_bp95 = float(np.mean([r['b_p95'] for r in rows]))
            print(f'  {var:8s}: PASS={passes}/{len(rows)} total_clear_FPs={fps:2d} '
                  f'mean_iou={mean_iou:.4f} mean_hard={mean_hard:.4f}% mean_b_p95={mean_bp95:.3f}mm')

    print('\n=== 2. SINGLE-DEFECT DETECTION RECALL, AREA RECOVERY & FALSE POSITIVES ===')
    for cam_mode in ('fixed', 'solved'):
        print(f'\n-- Camera mode: {cam_mode} --')
        for var in variants:
            recs = []
            for cid, d in data['defects'].items():
                if cam_mode not in d['runs']:
                    continue
                ev = d['runs'][cam_mode][var]
                gt_det = d['meta'].get('gt_detectable_mm2', d['meta']['actual_proj_mm2'])
                recs.append((cid, d['category'], d['drift_mm'], gt_det, ev))
            if not recs:
                continue
            n = len(recs)
            det_clr = sum(r[4]['detected_clear'] for r in recs)
            ge06 = [r for r in recs if r[3] >= 0.6]
            near06 = [r for r in recs if 0.6 <= r[3] < 1.3]
            above13 = [r for r in recs if r[3] >= 1.3]
            sub06 = [r for r in recs if r[3] < 0.6]

            def stats_bin(sub):
                if not sub:
                    return '0/0'
                d_c = sum(r[4]['detected_clear'] for r in sub)
                f_c = sum(r[4]['defect_caused_fail'] for r in sub)
                return f'det={d_c:2d}/{len(sub):2d} FAIL*={f_c:2d}/{len(sub):2d}'

            ratios = [r[4]['area_ratio'] for r in recs if r[4]['detected_clear']]
            ratios_all = [r[4]['area_ratio'] for r in ge06]
            dists = [r[4]['dist_mm'] for r in recs if r[4]['detected_clear'] and r[4]['dist_mm'] is not None]
            fps = sum(r[4]['extra_clear_fps'] for r in recs)
            print(f'  {var:8s}: all={det_clr:2d}/{n:2d} ({100*det_clr/n:5.1f}%) | '
                  f'ge0.6[{stats_bin(ge06)}] | near(0.6-1.3)[{stats_bin(near06)}] | '
                  f'above1.3[{stats_bin(above13)}] | sub0.6[{stats_bin(sub06)}]')
            print(f'            area_ratio(det) med={np.median(ratios) if ratios else 0:.2f} '
                  f'area_ratio(all>=0.6) mean={np.mean(ratios_all) if ratios_all else 0:.2f} | '
                  f'dist med={np.median(dists) if dists else 0:.2f}mm max={max(dists) if dists else 0:.2f}mm | extra_FPs={fps}')

    print('\n=== 3. PER-CASE COMPARISON (fixed camera; flags shrinkage >30% or FAIL* loss in c1_2b_3!) ===')
    regressions = []
    for cid, d in data['defects'].items():
        gt_det = d['meta'].get('gt_detectable_mm2', d['meta']['actual_proj_mm2'])
        gt_raw = d['meta']['actual_proj_mm2']
        line = f'  {cid:30s} det={gt_det:4.2f}(raw={gt_raw:4.2f}) | '
        for var in variants:
            ev = d['runs']['fixed'][var]
            tag = 'FAIL*' if ev['defect_caused_fail'] else ('DET  ' if ev['detected_clear'] else 'MISS ')
            line += f'{var}:{tag}({ev["matched_mm2"]:4.2f},{ev["area_ratio"]:.2f}x,fp={ev["extra_clear_fps"]}) '
        e13 = d['runs']['fixed']['c1_3']
        e2b = d['runs']['fixed']['c1_2b_3']
        flags = []
        if e13['defect_caused_fail'] and not e2b['defect_caused_fail']:
            flags.append('LOST_FAIL!')
        elif e13['detected_clear'] and not e2b['detected_clear']:
            flags.append('HIDDEN!')
        if e13['matched_mm2'] > 0.1 and e2b['matched_mm2'] < 0.7 * e13['matched_mm2']:
            pct = 100.0 * (1.0 - e2b['matched_mm2'] / e13['matched_mm2'])
            flags.append(f'SHRUNK_-{pct:.0f}%')
        if not e13['defect_caused_fail'] and e2b['defect_caused_fail']:
            flags.append('GAINED_FAIL+')
        if flags:
            line += ' <-- ' + ','.join(flags)
            if any(f.startswith(('LOST', 'HIDDEN', 'SHRUNK')) for f in flags):
                regressions.append((cid, 'fixed', flags, e13['matched_mm2'], e2b['matched_mm2']))
        print(line)

    print('\n=== 4. PER-CASE COMPARISON (independently solved camera) ===')
    for cid, d in data['defects'].items():
        if 'solved' not in d['runs']:
            continue
        gt_det = d['meta'].get('gt_detectable_mm2', d['meta']['actual_proj_mm2'])
        gt_raw = d['meta']['actual_proj_mm2']
        line = f'  {cid:30s} det={gt_det:4.2f}(raw={gt_raw:4.2f}) | '
        for var in variants:
            ev = d['runs']['solved'][var]
            tag = 'FAIL*' if ev['defect_caused_fail'] else ('DET  ' if ev['detected_clear'] else 'MISS ')
            line += f'{var}:{tag}({ev["matched_mm2"]:4.2f},{ev["area_ratio"]:.2f}x,fp={ev["extra_clear_fps"]}) '
        e13 = d['runs']['solved']['c1_3']
        e2b = d['runs']['solved']['c1_2b_3']
        flags = []
        if e13['defect_caused_fail'] and not e2b['defect_caused_fail']:
            flags.append('LOST_FAIL!')
        elif e13['detected_clear'] and not e2b['detected_clear']:
            flags.append('HIDDEN!')
        if e13['matched_mm2'] > 0.1 and e2b['matched_mm2'] < 0.7 * e13['matched_mm2']:
            pct = 100.0 * (1.0 - e2b['matched_mm2'] / e13['matched_mm2'])
            flags.append(f'SHRUNK_-{pct:.0f}%')
        if not e13['defect_caused_fail'] and e2b['defect_caused_fail']:
            flags.append('GAINED_FAIL+')
        if flags:
            line += ' <-- ' + ','.join(flags)
            if any(f.startswith(('LOST', 'HIDDEN', 'SHRUNK')) for f in flags):
                regressions.append((cid, 'solved', flags, e13['matched_mm2'], e2b['matched_mm2']))
        print(line)

    print(f'\n=== 5. CHANGE 2B SHRINKAGE / MISS AUDIT ({len(regressions)} flagged instances) ===')
    for r in regressions:
        print(f'  {r[0]:30s} [{r[1]:6s}] {",".join(r[2]):24s} c1_3={r[3]:.2f}mm2 -> c1_2b_3={r[4]:.2f}mm2')

    print('\n=== 6. BAD-ANCHOR CONTROLS ===')
    for k, b in data['bad_anchors'].items():
        for tag in ('good_anchors', 'bad_anchor'):
            line = f'  {k:15s} {tag:12s} | '
            for var in variants:
                r = b['runs'][tag][var]
                line += f'{var}:{r["verdict"]}(susp={r["suspect_count"]},flag={r["flagged_bad_anchor"]},amb={r["amb_pct"]:.1f}%,fp={r["clear_fps"]})  '
            print(line)

    if data.get('real_photo_boundary'):
        print('\n=== 7. REAL-PHOTO SINGLE-DEFECT BOUNDARY STRESS CASES ===')
        for rcid, rd in data['real_photo_boundary'].items():
            gt_det = rd['meta'].get('gt_detectable_mm2', 0)
            for cm in ('fixed', 'solved'):
                if cm not in rd['runs']:
                    continue
                line = f'  {rcid:24s} [{cm:6s}] core={gt_det:4.2f} | '
                for var in variants:
                    ev = rd['runs'][cm][var]
                    tag = 'FAIL*' if ev['defect_caused_fail'] else ('DET  ' if ev['detected_clear'] else 'MISS ')
                    line += f'{var}:{tag}({ev["matched_mm2"]:4.2f},sum={ev.get("matched_sum_mm2",0):4.2f},d={ev["dist_mm"]}) '
                e13 = rd['runs'][cm]['c1_3']
                e2b = rd['runs'][cm]['c1_2b_3']
                flags = []
                if e13['defect_caused_fail'] and not e2b['defect_caused_fail']:
                    flags.append('LOST_FAIL!')
                if e13['matched_mm2'] > 0.1 and e2b['matched_mm2'] < 0.7 * e13['matched_mm2']:
                    pct = 100.0 * (1.0 - e2b['matched_mm2'] / e13['matched_mm2'])
                    flags.append(f'SHRUNK_-{pct:.0f}%')
                if flags:
                    line += ' <-- ' + ','.join(flags)
                print(line)


def find_matched_patch_crop(run_view_dir, gt_centroid, fs, ts):
    """Find the zoomed patch PNG corresponding to the planted defect, if present."""
    rep_p = run_view_dir / 'report.json'
    if not rep_p.exists():
        return None
    rep = json.loads(rep_p.read_text())
    gt_c = np.array(gt_centroid)
    best = None
    best_d = 1e9
    for b in rep['top_patches']:
        if b['centroid_mm'] is None:
            continue
        d = float(np.linalg.norm(np.array(b['centroid_mm']) - gt_c))
        if b['approved_slot'] == fs and b['model_slot'] == ts and d < 4.5 and d < best_d:
            best_d = d
            best = b
    if best is not None:
        cp = run_view_dir / 'patches' / f"patch-{best['id']:03d}.png"
        if cp.exists():
            return cp, best['bbox_px']
    return None


def crop_side_by_side_at_bbox(sbs_path, bbox_px, pad=36):
    """Crop the exact (approved | model | diff) panels at the reference bbox from side_by_side.png."""
    im = Image.open(sbs_path).convert('RGB')
    W4, H = im.size
    W = W4 // 4
    x, y, w, h = bbox_px
    r = max(w, h) // 2 + pad
    cx, cy = x + w // 2, y + h // 2
    x0, y0, x1, y1 = max(0, cx - r), max(0, cy - r), min(W, cx + r), min(H, cy + r)
    # Panels in side_by_side: 0=approved, 1=model, 2=target, 3=diff
    panels = [im.crop((p * W + x0, y0, p * W + x1, y1)) for p in (0, 1, 3)]
    out = Image.new('RGB', (sum(p.width for p in panels), panels[0].height), (255, 255, 255))
    ox = 0
    for p in panels:
        out.paste(p, (ox, 0))
        ox += p.width
    return out


def build_visual_sheet(data, runs_subdir='runs_v2', out_name='stress_visual_summary_v2.png'):
    """Build a crisp 3-variant diff sheet centered on each planted defect (Baseline vs C1+3 vs C1+2B+3)."""
    # Prioritize any cases where c1_2b_3 shrank/missed, plus 1 representative from each category!
    priority = []
    for cid, d in data['defects'].items():
        e13 = d['runs']['fixed']['c1_3']
        e2b = d['runs']['fixed']['c1_2b_3']
        if (e13['defect_caused_fail'] and not e2b['defect_caused_fail']) or (e13['matched_mm2'] > 0.1 and e2b['matched_mm2'] < 0.7 * e13['matched_mm2']):
            priority.append(cid)
    defaults = [
        'c1_wed_border_near09_d12',
        'c1_wed_red_ivory_near10_d12',
        'c2_wed_eye_near09_d12',
        'c3_wed_beard_near10_d12',
        'c4_wed_hand_near10_d12',
        'c5_wed_goldborder_near10_d12',
        'c1_mwd_collar_near10_d12',
        'c7_wed_3q_border_near11_d12',
    ]
    key_cases = []
    for cid in priority + defaults:
        if cid in data['defects'] and cid not in key_cases:
            key_cases.append(cid)
        if len(key_cases) >= 8:
            break

    rows = []
    for cid in key_cases:
        d = data['defects'][cid]
        gt_det = d['meta'].get('gt_detectable_mm2', d['meta']['actual_proj_mm2'])
        fs, ts = d['meta']['from_slot'], d['meta']['to_slot']
        gt_c = d['meta']['centroid_mm']
        # Find a shared bbox from whichever variant detected the planted defect
        shared_bbox = None
        for var in ('c1_3', 'baseline', 'c1_2b_3'):
            pdir = SDIR / runs_subdir / 'defects' / cid / 'fixed' / var / 'view1'
            res = find_matched_patch_crop(pdir, gt_c, fs, ts)
            if res is not None:
                shared_bbox = res[1]
                break
        tiles = []
        for var in ('baseline', 'c1_3', 'c1_2b_3'):
            ev = d['runs']['fixed'][var]
            pdir = SDIR / runs_subdir / 'defects' / cid / 'fixed' / var / 'view1'
            if shared_bbox is not None:
                im = crop_side_by_side_at_bbox(pdir / 'side_by_side.png', shared_bbox)
            else:
                im = Image.open(pdir / 'side_by_side.png').convert('RGB')
            im.thumbnail((560, 200), Image.Resampling.NEAREST)
            box = Image.new('RGB', (570, 232), (255, 255, 255))
            box.paste(im, ((570 - im.width) // 2, 28))
            tag = 'FAIL*' if ev['defect_caused_fail'] else ('DET' if ev['detected_clear'] else 'MISS')
            hdr = f'{var} | {tag} | obs={ev["matched_mm2"]:.2f}/{gt_det:.2f}mm2 ({ev["area_ratio"]:.2f}x) d={ev["dist_mm"]}mm fp={ev["extra_clear_fps"]}'
            bg_c = (220, 248, 220) if ev['defect_caused_fail'] else ((255, 242, 204) if ev['detected_clear'] else (255, 215, 215))
            ImageDraw.Draw(box).rectangle([0, 0, 570, 24], fill=bg_c)
            ImageDraw.Draw(box).text((6, 5), hdr, fill=(10, 10, 10))
            tiles.append(box)
        row_im = Image.new('RGB', (570 * 3 + 20, 262), (235, 235, 235))
        ImageDraw.Draw(row_im).text(
            (8, 6),
            f'{cid} ({d["category"]}, drift={d["drift_mm"]}mm, gt_det={gt_det:.2f}mm2 / raw={d["meta"]["actual_proj_mm2"]:.2f}mm2, slot {fs}->{ts}, {d["meta"].get("grow_mode","")})',
            fill=(0, 0, 0),
        )
        for i, t in enumerate(tiles):
            row_im.paste(t, (5 + i * 575, 26))
        rows.append(row_im)
    if rows:
        W = rows[0].width
        H = sum(r.height for r in rows) + 8
        sheet = Image.new('RGB', (W, H), (210, 210, 210))
        y = 0
        for r in rows:
            sheet.paste(r, (0, y))
            y += r.height + 1
        out_p = SDIR / out_name
        sheet.save(out_p)
        print('Saved visual summary:', out_p)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default='stress_results_v3.json')
    ap.add_argument('--runs-dir', default='runs_v3')
    ap.add_argument('--out-img', default='stress_visual_summary_v3.png')
    a = ap.parse_args()
    data = json.loads((SDIR / a.results).read_text())
    summarize(data)
    build_visual_sheet(data, runs_subdir=a.runs_dir, out_name=a.out_img)
