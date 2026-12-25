"""a4.py CARD.pdf [CARD.pdf ...] -o OUT.pdf : thank-you cards two to an A4 sheet, front page then back page, with cut marks, for any digital print shop.  Print: 300 gsm, both sides, "flip on the LONG edge", 100 % size.
With one card it is put on the sheet twice.  Backs are mirrored left-right by position (each card sits in the middle of the width, so front and back meet)."""
import argparse, sys; import pymupdf as F
a = argparse.ArgumentParser(description=__doc__); a.add_argument("cards", nargs="+"); a.add_argument("-o", required=True); a = a.parse_args(); mm = 72 / 25.4; W, H, w, h, b = 210, 297, 145, 113, 3
L = a.cards if len(a.cards) % 2 == 0 else a.cards + a.cards[-1:]; o = F.open(); x = (W - w) / 2; Y = [(H - 2 * h - 14) / 2, (H - 2 * h - 14) / 2 + h + 14]
for i in range(0, len(L), 2):
    for side in (0, 1):
        p = o.new_page(width=W * mm, height=H * mm)
        for c, y in zip(L[i:i + 2], Y):
            d = F.open(c); r = d[side].rect; assert abs(r.width / mm - w) < .4 and abs(r.height / mm - h) < .4, c; p.show_pdf_page(F.Rect(x * mm, y * mm, (x + w) * mm, (y + h) * mm), d, side)
            for cx in (x + b, x + w - b):
                for y0, y1 in ((y - 6, y - 1), (y + h + 1, y + h + 6)): p.draw_line((cx * mm, y0 * mm), (cx * mm, y1 * mm), width=.4)
            for cy in (y + b, y + h - b):
                for x0, x1 in ((x - 7, x - 1), (x + w + 1, x + w + 7)): p.draw_line((x0 * mm, cy * mm), (x1 * mm, cy * mm), width=.4)
        p.insert_text((12 * mm, 8 * mm), ("FRONT" if side == 0 else "BACK") + "   300 gsm, both sides, flip on long edge, print at 100 %, cut to 139 x 107 mm", fontsize=7)
o.save(a.o, garbage=3, deflate=True); print(a.o, len(o), "pages,", len(L), "cards")
