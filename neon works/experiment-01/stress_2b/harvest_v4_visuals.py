"""Build 3-way visual comparison sheets from V4 stress runs (Baseline vs C1+3 vs C1+2B+3)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SDIR = Path(__file__).resolve().parent
R4 = SDIR / 'runs_v4'


def crop_sbs(sbs_path, bbox_px, pad=34):
    im = Image.open(sbs_path).convert('RGB')
    W4, H = im.size
    W = W4 // 4
    x, y, w, h = bbox_px
    r = max(w, h) // 2 + pad
    cx, cy = x + w // 2, y + h // 2
    x0, y0, x1, y1 = max(0, cx - r), max(0, cy - r), min(W, cx + r), min(H, cy + r)
    # 0=approved, 1=model, 3=diff
    panels = [im.crop((p * W + x0, y0, p * W + x1, y1)) for p in (0, 1, 3)]
    out = Image.new('RGB', (sum(p.width for p in panels), panels[0].height), (255, 255, 255))
    ox = 0
    for p in panels:
        out.paste(p, (ox, 0))
        ox += p.width
    return out


def pick_matched_blob(rep, fs, ts, ref_centroid=None):
    cands = [b for b in rep['top_patches'] if b['approved_slot'] == fs and b['model_slot'] == ts and not b['needs_review'] and b['centroid_mm'] is not None]
    if not cands:
        return None
    if ref_centroid is not None:
        rc = np.array(ref_centroid)
        near = [b for b in cands if np.linalg.norm(np.array(b['centroid_mm']) - rc) < 5.0]
        if near:
            cands = near
    cands.sort(key=lambda b: -b['area_mm2'])
    return cands[0]


def make_sheet(specs, out_path):
    rows = []
    for title, base_dir, fs, ts, ref_c in specs:
        # Determine shared crop bbox from c1_3 (or baseline)
        shared_bbox = None
        for var in ('c1_3', 'baseline', 'c1_2b_3'):
            rep = json.loads((base_dir / var / 'view1' / 'report.json').read_text())
            mb = pick_matched_blob(rep, fs, ts, ref_c)
            if mb is not None:
                shared_bbox = mb['bbox_px']
                if ref_c is None:
                    ref_c = mb['centroid_mm']
                break
        tiles = []
        for var in ('baseline', 'c1_3', 'c1_2b_3'):
            vdir = base_dir / var / 'view1'
            rep = json.loads((vdir / 'report.json').read_text())
            mb = pick_matched_blob(rep, fs, ts, ref_c)
            area = mb['area_mm2'] if mb else 0.0
            caused_fail = bool(mb and area > 0.6)
            im = crop_sbs(vdir / 'side_by_side.png', shared_bbox) if shared_bbox else Image.open(vdir / 'side_by_side.png').convert('RGB')
            im.thumbnail((560, 195), Image.Resampling.NEAREST)
            box = Image.new('RGB', (570, 228), (255, 255, 255))
            box.paste(im, ((570 - im.width) // 2, 28))
            tag = 'FAIL* (>0.6)' if caused_fail else ('SUB-0.6 (<0.6!)' if mb else 'MISS')
            bg = (220, 248, 220) if caused_fail else ((255, 220, 200) if mb else (255, 200, 200))
            hdr = f'{var:8s} | {tag:15s} | blob={area:.2f} mm2 | gate={rep["verdict"]}'
            ImageDraw.Draw(box).rectangle([0, 0, 570, 24], fill=bg)
            ImageDraw.Draw(box).text((6, 5), hdr, fill=(10, 10, 10))
            tiles.append(box)
        row = Image.new('RGB', (570 * 3 + 20, 258), (235, 235, 235))
        ImageDraw.Draw(row).text((8, 6), title, fill=(0, 0, 0))
        for i, t in enumerate(tiles):
            row.paste(t, (5 + i * 575, 26))
        rows.append(row)
    W = rows[0].width
    H = sum(r.height for r in rows) + len(rows)
    sheet = Image.new('RGB', (W, H), (200, 200, 200))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 1
    sheet.save(out_path)
    print('Saved', out_path)


if __name__ == '__main__':
    specs = [
        ('REAL PHOTO — red->ivory leak next to gold border (fixed) — C1+2B+3 SHRINKS -61% (0.98->0.38 mm2, LOST FAIL!)',
         R4 / 'real_boundary' / 'real_wed_red_ivory_near' / 'fixed', 2, 3, [-11.5, -15.0, 42.5]),
        ('REAL PHOTO — red->gold garment border leak (fixed) — C1+2B+3 shrinks -12% (1.38->1.21 mm2)',
         R4 / 'real_boundary' / 'real_wed_red_gold_near' / 'fixed', 2, 1, [-11.5, -15.0, 42.5]),
        ('REAL PHOTO — bride hand->ivory dress leak (fixed) — C1+2B+3 shrinks -11% (5.39->4.80 mm2)',
         R4 / 'real_boundary' / 'real_wed_hand_ivory_near' / 'fixed', 5, 3, [-9.0, -14.0, 56.0]),
        ('REAL PHOTO — thin gold border->red leak (fixed) — razor-edge 0.68->0.66 mm2',
         R4 / 'real_boundary' / 'real_wed_goldborder_near' / 'fixed', 1, 2, None),
        ('SYNTHETIC (1.2mm drift, solved) — eye white->skin defect (1.13->1.13 mm2, preserved)',
         R4 / 'defects' / 'c2_wed_eye_near09_d12' / 'solved', 3, 5, None),
        ('SYNTHETIC (1.2mm drift, solved) — beard->skin defect (1.38->1.43 mm2, preserved)',
         R4 / 'defects' / 'c3_wed_beard_near10_d12' / 'solved', 6, 5, None),
        ('SYNTHETIC (1.2mm drift, fixed) — bride hand->ivory dress (0.68->0.68 mm2, FPs 3->0)',
         R4 / 'defects' / 'c4_wed_hand_near10_d12' / 'fixed', 5, 3, None),
        ('SYNTHETIC (1.2mm drift, 3/4 view, fixed) — red->gold border (0.66->0.66 mm2, preserved)',
         R4 / 'defects' / 'c7_wed_3q_border_near10_d12' / 'fixed', 2, 1, None),
    ]
    make_sheet(specs, SDIR / 'stress_visual_summary_v4.png')
