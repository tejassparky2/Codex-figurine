#!/usr/bin/env python3
"""Stage 2 -- build the client review PDF.

    python3 scripts/make_review_pdf.py projects/$NAME/nobg projects/$NAME/renders_fixed \\
        -o projects/$NAME/review.pdf \\
        --source-dir projects/$NAME/input \\
        --title "Pixar-Style Figurine Render - Review"

Before/after layout.  `_vN` variants are detected automatically and presented
as Option 1, Option 2, ...  Original photos go on the title page.

Build it from renders_fixed, NOT renders.  Written with Pillow; no PDF library
is involved.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from _common import IMAGE_EXTS, ensure_dir

DPI = 150
PAGE = (int(11.69 * DPI), int(8.27 * DPI))   # A4 landscape -- square renders
MARGIN = int(0.55 * DPI)                     # side by side need the width
INK = (26, 26, 26)
MUTED = (110, 110, 110)
RULE = (214, 214, 214)

_V = re.compile(r"^(?P<stem>.+?)_v(?P<n>\d+)$")

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]
BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def _font(size: int, bold: bool = False):
    for p in (BOLD_CANDIDATES if bold else FONT_CANDIDATES):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:  # noqa: BLE001
                continue
    try:
        import matplotlib
        p = Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"
        if p.exists():
            return ImageFont.truetype(str(p), size)
    except Exception:  # noqa: BLE001
        pass
    return ImageFont.load_default()


def _page() -> Image.Image:
    return Image.new("RGB", PAGE, (255, 255, 255))


def _fit(img: Image.Image, box: tuple[int, int]) -> Image.Image:
    im = img.copy()
    im.thumbnail(box, Image.LANCZOS)
    return im


def _paste_centered(page, img, cx, cy):
    page.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def _group(directory: Path):
    """{stem: [(variant_no, path), ...]} sorted by variant."""
    out = defaultdict(list)
    for f in sorted(directory.iterdir()):
        if not f.is_file() or f.suffix.lower() not in IMAGE_EXTS:
            continue
        m = _V.match(f.stem)
        if m:
            out[m.group("stem")].append((int(m.group("n")), f))
        else:
            out[f.stem].append((1, f))
    for k in out:
        out[k].sort()
    return dict(out)


def title_page(title: str, sources: list[Path], subtitle: str = "") -> Image.Image:
    page = _page()
    d = ImageDraw.Draw(page)
    f_title = _font(46, bold=True)
    f_sub = _font(22)
    f_cap = _font(18)

    y = MARGIN + 40
    d.text((MARGIN, y), title, font=f_title, fill=INK)
    y += 70
    if subtitle:
        d.text((MARGIN, y), subtitle, font=f_sub, fill=MUTED)
        y += 44
    d.line([(MARGIN, y), (PAGE[0] - MARGIN, y)], fill=RULE, width=2)
    y += 40

    if sources:
        d.text((MARGIN, y), "Source photographs", font=f_sub, fill=MUTED)
        y += 40
        cols = min(3, len(sources))
        cell_w = (PAGE[0] - 2 * MARGIN - (cols - 1) * 30) // cols
        cell_h = min(cell_w, (PAGE[1] - y - MARGIN - 60) // max(1, (len(sources) + cols - 1) // cols))
        for i, p in enumerate(sources):
            try:
                im = _fit(Image.open(p).convert("RGB"), (cell_w, cell_h))
            except Exception:  # noqa: BLE001
                continue
            r, c = divmod(i, cols)
            cx = MARGIN + c * (cell_w + 30) + cell_w // 2
            cy = y + r * (cell_h + 48) + cell_h // 2
            if cy + cell_h // 2 > PAGE[1] - MARGIN:
                break
            _paste_centered(page, im, cx, cy)
            d.text((cx, cy + cell_h // 2 + 10), p.name, font=f_cap, fill=MUTED,
                   anchor="ma")
    return page


def person_page(stem: str, before: Path | None, options: list[tuple[int, Path]],
                title: str) -> Image.Image:
    page = _page()
    d = ImageDraw.Draw(page)
    f_h = _font(34, bold=True)
    f_lbl = _font(22, bold=True)
    f_cap = _font(18)

    y = MARGIN
    d.text((MARGIN, y), stem, font=f_h, fill=INK)
    y += 50
    d.line([(MARGIN, y), (PAGE[0] - MARGIN, y)], fill=RULE, width=2)
    y += 34

    cells: list[tuple[str, Path | None]] = [("Before", before)]
    for n, p in options:
        cells.append((f"Option {n}" if len(options) > 1 else "Figurine render", p))

    avail_w = PAGE[0] - 2 * MARGIN
    n_cols = len(cells)
    gap = 30
    cell_w = (avail_w - (n_cols - 1) * gap) // n_cols
    cell_h = min(cell_w, PAGE[1] - y - MARGIN - 74)
    row_w = n_cols * cell_w + (n_cols - 1) * gap
    x0 = (PAGE[0] - row_w) // 2

    for i, (label, path) in enumerate(cells):
        cx = x0 + i * (cell_w + gap) + cell_w // 2
        d.text((cx, y), label, font=f_lbl,
               fill=INK if i else MUTED, anchor="ma")
        if path is None:
            continue
        try:
            im = _fit(Image.open(path).convert("RGB"), (cell_w, cell_h))
        except Exception:  # noqa: BLE001
            continue
        _paste_centered(page, im, cx, y + 36 + cell_h // 2)
        d.text((cx, y + 36 + cell_h // 2 + im.height // 2 + 12), path.name,
               font=f_cap, fill=MUTED, anchor="ma")

    foot = _font(16)
    d.text((MARGIN, PAGE[1] - MARGIN + 10), title, font=foot, fill=MUTED)
    return page


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before_dir", help="the nobg/ directory")
    ap.add_argument("after_dir", help="the renders_fixed/ directory")
    ap.add_argument("-o", "--output", required=True, help="output PDF path")
    ap.add_argument("--source-dir", default=None,
                    help="original photos for the title page")
    ap.add_argument("--title", default="Figurine Render - Review")
    ap.add_argument("--subtitle", default="")
    a = ap.parse_args(argv)

    before_dir = Path(a.before_dir)
    after_dir = Path(a.after_dir)
    for p in (before_dir, after_dir):
        if not p.is_dir():
            sys.exit(f"not a directory: {p}")
    if after_dir.name == "renders":
        print("  !! building from renders/ -- did you mean renders_fixed/ ?")

    before = _group(before_dir)
    after = _group(after_dir)
    if not after:
        sys.exit(f"no images in {after_dir}")

    sources = []
    if a.source_dir and Path(a.source_dir).is_dir():
        sources = [f for f in sorted(Path(a.source_dir).iterdir())
                   if f.is_file() and f.suffix.lower() in IMAGE_EXTS]

    pages = [title_page(a.title, sources, a.subtitle)]
    for stem in sorted(after):
        b = None
        for cand in (stem, stem.split("_v")[0]):
            if cand in before:
                b = before[cand][0][1]
                break
        pages.append(person_page(stem, b, after[stem], a.title))

    out = Path(a.output)
    ensure_dir(out.parent)
    pages[0].save(out, "PDF", resolution=DPI, save_all=True,
                  append_images=pages[1:])
    print(f"review_pdf -> {out}  ({len(pages)} pages, {len(after)} subject(s))")
    print("\n  STOP. Send the PDF. Wait for approval before any Tripo command.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
