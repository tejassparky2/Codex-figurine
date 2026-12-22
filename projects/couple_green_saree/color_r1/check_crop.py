"""Crop the autocheck sheet tiles around given leaks (leaks.json indices) of a leaks.py output dir, side by side.
usage: check_crop.py check_dir out.png idx [idx ...]"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw
d = Path(sys.argv[1]); out = sys.argv[2]; idx = [int(x) for x in sys.argv[3:]]
rows = json.load(open(d / "leaks.json"))
found = json.load(open(d / "autocheck.json"))["rounds"][0]
big = [f for f in found if f["kind"] in ("island", "strand", "contact") and f["area_mm2"] >= 0.5]
big_sorted = sorted(big, key=lambda f: 0)  # leaks.json is sorted by working z; match by kind/area/view
tiles = []
for i in idx:
    r = rows[i]
    f = next(f for f in big if f["view"] == r["view"] and abs(f["area_mm2"] - r["mm2"]) < 0.006 and f["kind"] == r["kind"])
    im = Image.open(d / "sheet" / (f["view"] + ".jpg")).convert("RGB"); x, y = f["px"]
    t = im.crop((x - 110, y - 110, x + 110, y + 110)).resize((330, 330))
    dr = ImageDraw.Draw(t); dr.rectangle((0, 0, 330, 14), fill=(255, 255, 255))
    dr.text((3, 2), f"{i} {r['kind']} {r['frm']}>{r['to']} {r['mm2']} {r['view']}", fill=(200, 0, 0))
    tiles.append(t)
W = Image.new("RGB", (330 * min(len(tiles), 5), 330 * ((len(tiles) + 4) // 5)), "white")
for k, t in enumerate(tiles):
    W.paste(t, ((k % 5) * 330, (k // 5) * 330))
W.save(out); print("wrote", out)
