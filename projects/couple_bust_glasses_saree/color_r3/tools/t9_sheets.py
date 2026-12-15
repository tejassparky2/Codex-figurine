"""r3 review sheets, both parts placed together (bride brush_gold shown gold), lit filament colours.
  faces  : per person (own part only) yaw face+0, -35, +35, -60, +60       -> OUT/r3_faces.jpg
  fixes  : each row = r2 | r3 at the fixed spot (2 yaws)                    -> OUT/r3_fixes.jpg
  glasses: groom glasses front, 3/4 both sides, from above and below        -> OUT/r3_glasses.jpg
usage: t9_sheets.py R2_GROOM R2_BRIDE R3_GROOM R3_BRIDE OUTDIR [faces,fixes,glasses]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv

PEOPLE = [("groom", (-16.3, -10.5, 98.0), 7.5, 13.2), ("bride", (10.8, -16.4, 89.0), 6.5, 72.2)]
FIXES = [("his nose / left lens", (-17.5, -10, 97.5), 5, (13.6, 40)),
         ("his eyes", (-16.3, -10.5, 100.0), 6, (13.2, -20)),
         ("her eyes", (10.8, -16.4, 90.6), 4.5, (72.2, 40)),
         ("her front sleeve end", (6.0, -36.0, 52.0), 7, (0, 30)),
         ("saree folds by her palm", (0.5, -6.5, 41), 8, (45, 90)),
         ("saree border on her chest", (17.2, -14.7, 58), 4, (90, 45)),
         ("bangle stack", (-8, -18, 26), 12, (0, -30)),
         ("jhumka stud", (31.4, -22.6, 79), 4, (40, 75)),
         ("his hair / hairline", (-16.3, -8, 106), 9, (13.2, 60)),
         ("glue seam front", (2, -30, 40), 14, (0, 20))]


def load_pair(g, b):
    if b is None:      # one part alone (a turned face is not hidden by the other person)
        z = np.load(g); l_ = z["l"].copy()
        if "brush_gold" in z.files:
            l_[z["brush_gold"].astype(bool)] = 6
        return rv.Look(z["v"].astype(np.float32), z["f"].astype(np.int64), l_)
    zg, zb = np.load(g), np.load(b)
    lb = zb["l"].copy()
    if "brush_gold" in zb.files:
        lb[zb["brush_gold"].astype(bool)] = 6
    V = np.concatenate([zg["v"], zb["v"]]).astype(np.float32)
    F = np.concatenate([zg["f"], zb["f"] + len(zg["v"])]).astype(np.int64)
    return rv.Look(V, F, np.concatenate([zg["l"], lb]))


def main():
    r2g, r2b, r3g, r3b, out = sys.argv[1:6]
    what = sys.argv[6].split(",") if len(sys.argv) > 6 else ["faces", "fixes", "glasses"]
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    k3 = load_pair(r3g, r3b)
    if "faces" in what:
        tiles = []
        for (name, c, h, y0), part in zip(PEOPLE, (r3g, r3b)):
            kp = load_pair(part, None)
            for dy in (0, -35, 35, -60, 60):
                im, _ = kp.shot(np.array(c), h, y0 + dy, 0, 700, mode="lit")
                tiles.append(rv.label(im.convert("RGB"), f"r3 {name} yaw {dy:+d}"))
        rv.grid(tiles, 5).save(o / "r3_faces.jpg", quality=90)
    if "glasses" in what:
        tiles = []
        for y, el in ((13.2, 0), (-25, 0), (55, 0), (13.2, 35), (13.2, -30), (90, 0)):
            im, _ = k3.shot(np.array((-16.3, -12.0, 100.0)), 10, y, el, 700, mode="lit")
            tiles.append(rv.label(im.convert("RGB"), f"r3 glasses yaw {y:g} el {el:g}"))
        rv.grid(tiles, 3).save(o / "r3_glasses.jpg", quality=90)
    if "fixes" in what:
        k2 = load_pair(r2g, r2b); tiles = []
        for name, c, h, ys in FIXES:
            for y in ys:
                for tag, k in (("r2", k2), ("r3", k3)):
                    im, _ = k.shot(np.array(c), h, y, 0, 480, mode="lit")
                    tiles.append(rv.label(im.convert("RGB"), f"{tag} {name} yaw {y:g}"))
        rv.grid(tiles, 4).save(o / "r3_fixes.jpg", quality=88)
    print("wrote", o)


main()
