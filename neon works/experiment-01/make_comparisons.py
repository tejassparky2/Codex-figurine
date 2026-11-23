"""Generate labeled before-and-after visual comparison panels from identical-camera runs."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw

EXP_DIR = Path(__file__).resolve().parent


def banner(width, text, bg=(245, 245, 245), fg=(15, 15, 15)):
    im = Image.new('RGB', (width, 32), bg)
    ImageDraw.Draw(im).text((10, 9), text, fill=fg)
    return im


def fmt_metrics(name, rep):
    if not rep:
        return f'{name}: (no report)'
    return (
        f'{name} | {rep["verdict"]} | IoU {rep["silhouette_iou"]:.4f} | '
        f'amb {rep["ambiguous_pct"]:.2f}% | hard {rep["hard_mismatch_pct"]:.3f}% | '
        f'close {rep.get("consistent_close_call_pct", 0):.2f}% | '
        f'suspects {len(rep["suspect_anchors"])} | '
        f'patches {rep["patches"]} (rev {rep["review_patches"]}, max {rep["largest_clear_error_mm2"]:.2f} mm2) | '
        f'drift p95 {rep["shape_drift_mm"]["p95"]} mm | b_p95 {rep["boundary_offset_mm"]["p95"]} mm'
    )


def compare_case(base_dir, new_dir, case, out_path, max_w=2200):
    b_img_p = base_dir / case / 'view1' / 'side_by_side.png'
    n_img_p = new_dir / case / 'view1' / 'side_by_side.png'
    b_rep_p = base_dir / case / 'view1' / 'report.json'
    n_rep_p = new_dir / case / 'view1' / 'report.json'
    if not (b_img_p.exists() and n_img_p.exists()):
        return False
    b_im = Image.open(b_img_p).convert('RGB')
    n_im = Image.open(n_img_p).convert('RGB')
    if b_im.width > max_w:
        h = int(b_im.height * max_w / b_im.width)
        b_im = b_im.resize((max_w, h), Image.Resampling.LANCZOS)
        n_im = n_im.resize((max_w, h), Image.Resampling.LANCZOS)
    b_rep = json.loads(b_rep_p.read_text()) if b_rep_p.exists() else None
    n_rep = json.loads(n_rep_p.read_text()) if n_rep_p.exists() else None
    W = max(b_im.width, n_im.width)
    b_bar = banner(W, f'BEFORE ({base_dir.name}) — ' + fmt_metrics(case, b_rep), bg=(255, 240, 240))
    n_bar = banner(W, f'AFTER  ({new_dir.name}) — ' + fmt_metrics(case, n_rep), bg=(235, 252, 240))
    cols = banner(W, 'Panels left to right:  [1] Approved image (aligned)   |   [2] Model finish labels   |   [3] Approved target labels (magenta=ambiguous)   |   [4] Diff (red=hard, yellow=edge, blue=silhouette)', bg=(235, 238, 245))
    H = cols.height + b_bar.height + b_im.height + n_bar.height + n_im.height + 6
    canvas = Image.new('RGB', (W, H), (220, 220, 220))
    y = 0
    for part in (cols, b_bar, b_im, n_bar, n_im):
        canvas.paste(part, (0, y))
        y += part.height + (2 if part in (b_im,) else 0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument('before_run')
    p.add_argument('after_run')
    p.add_argument('--out-dir', default='comparisons')
    p.add_argument('--cases', nargs='*', default=['wedding_reviewed', 'wedding_contours', 'mwd_r1', 'mwd_r2'])
    args = p.parse_args()
    bdir = EXP_DIR / args.before_run
    ndir = EXP_DIR / args.after_run
    odir = EXP_DIR / args.out_dir
    for c in args.cases:
        out = odir / f'{args.before_run}_vs_{args.after_run}_{c}.png'
        ok = compare_case(bdir, ndir, c, out)
        print(f'{c}: {"wrote " + str(out.name) if ok else "missing"}')


if __name__ == '__main__':
    main()
