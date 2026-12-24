"""face_pages.py : look at ALL tiles of a face_lines.py sheet, and only at the changed ones after a repair (2026-12-24).
  pages   SHEET.jpg COUNT OUT_PREFIX                 the sheet (make it with --top 200) as pages of 54 tiles
  changed OLD.json NEW.json SHEET.jpg OUT.jpg         rows of the new report that are NOT the same place, kind and size as in the old one, as one picture
A row that is the same place keeps the answer you wrote after looking; a changed or repaired one is looked at again."""
import json, sys, numpy as np; from PIL import Image
Image.MAX_IMAGE_PIXELS = None; T = 400
def tile(im, n, s): i = n - 1; return im.crop((i % 6 * T, i // 6 * T, i % 6 * T + T, i // 6 * T + T)).resize((s, s))
def sheet(im, ns, c, s, out): W = Image.new("RGB", (c * s, s * ((len(ns) + c - 1) // c)), "white"); [W.paste(tile(im, n, s), (k % c * s, k // c * s)) for k, n in enumerate(ns)]; W.save(out, quality=90); print(out, len(ns), "tiles")
def main(a):
    if a[:1] == ["pages"]: im = Image.open(a[1]).convert("RGB"); n = int(a[2]); [sheet(im, list(range(p + 1, min(n, p + 54) + 1)), 9, 270, f"{a[3]}{p // 54}.jpg") for p in range(0, n, 54)]; return
    if a[:1] != ["changed"]: return print(__doc__)
    O, N = [json.loads(open(f, encoding="utf-8").read())["rows"] for f in a[1:3]]
    same = lambda r: any(q["kind"] == r["kind"] and np.linalg.norm(np.subtract(q["at"], r["at"])) < .12 and abs(q["size"] - r["size"]) <= max(.01, .12 * q["size"]) for q in O)
    ch = [r["no"] for r in N if not same(r)]; print("same place:", len(N) - len(ch), " changed or new:", ch); ch and sheet(Image.open(a[3]).convert("RGB"), ch, 6, 390, a[4])
if __name__ == "__main__": main(sys.argv[1:])
