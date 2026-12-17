"""Clay | paint pictures of every head and the whole body, to find uncoloured edges and leaks BEFORE a print file goes out
(owner 2026-12-17: "Please always check for uncolored edges and color leak before giving print file").

The same view is drawn twice: bare clay (left) and painted (right). A sculpted edge that shows on the clay but not in the
paint is an uncoloured edge; a colour that runs past it is a leak. The front alone hides the worst ones: hair undersides,
brow walls, skin on top of a hair tip, rims beside the nose. So every head gets front, +-35, +-60, from above (50) and below (-30).

leak_sheet.py MODEL.npz OUTDIR --palette '#E6BAA8,#303036,...' --head name=x,y,z,half [--head ...] [--body]
leak_sheet.py MODEL.npz OUT.jpg --palette ... --at x,y,z,half,yaw[,elev] [--at ...] [--grid]     one zoom per --at; --grid = 1 mm grid (x, z offsets)
LOOK AT every sheet; this tool draws, it does not judge. Numbers: scripts/qa/wrong_colour.py, scripts/clay_check.py."""
import argparse, os, sys
import numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [R + "/projects/saint_serpent_throne/color_v3/work/tools", R + "/projects/saint_serpent_throne/color_v3/work"]
VIEWS = ((0, 0), (-35, 0), (35, 0), (-60, 0), (60, 0), (0, 50), (-35, 40), (35, 40), (0, -30), (-35, -30), (35, -30), (180, 0))
BODY = ((0, 0), (40, 0), (-40, 0), (90, 0), (-90, 0), (140, 0), (-140, 0), (180, 0), (0, -45), (180, -45), (0, 45), (180, 45))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("model"); a.add_argument("out"); a.add_argument("--palette", required=True); a.add_argument("--head", action="append", default=[])
    a.add_argument("--at", action="append", default=[]); a.add_argument("--body", action="store_true"); a.add_argument("--grid", action="store_true"); a.add_argument("--px", type=int, default=760)
    a = a.parse_args()
    import cv2, rv
    z = np.load(a.model); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int); H = [h.strip() for h in a.palette.split(",")]
    if L.max() >= len(H): sys.exit(f"palette has {len(H)} colours, the model uses label {L.max()}")
    clay = rv.Look(V, F, np.zeros(len(F), int), ["#C8C8C8"]); paint = rv.Look(V, F, L, H)
    def pair(c, h, yaw, el, text, grid=False):
        o = []
        for k in (clay, paint):
            im = rv.label(k.shot(np.array(c, float), h, yaw, el, a.px, mode="lit")[0], text); im = np.asarray(im)[..., :3].copy()
            if grid:
                for t in np.arange(-np.floor(h), h):
                    p = int((t + h) / (2 * h) * a.px); cv2.line(im, (p, 0), (p, a.px), (0, 150, 0), 1); cv2.line(im, (0, a.px - p), (a.px, a.px - p), (0, 150, 0), 1)
            o.append(im)
        return np.hstack(o)
    def save(fn, rows, cols=2):
        rows += [np.full_like(rows[0], 255)] * (-len(rows) % cols); cv2.imwrite(fn, np.vstack([np.hstack(rows[i:i + cols]) for i in range(0, len(rows), cols)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print("wrote", fn)
    if a.at:
        q = [list(map(float, s.split(","))) for s in a.at]; save(a.out, [pair(s[:3], s[3], s[4], s[5] if len(s) > 5 else 0, ",".join(f"{t:g}" for t in s), a.grid) for s in q]); return
    os.makedirs(a.out, exist_ok=True)
    for h in a.head:
        n, s = h.split("="); s = list(map(float, s.split(",")))
        for i in range(0, 12, 6): save(f"{a.out}/{n}_{i//6}.jpg", [pair(s[:3], s[3], y, e, f"{n} yaw {y} elev {e}") for y, e in VIEWS[i:i + 6]])
    if a.body:
        lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; h = max(hi[0] - lo[0], hi[1] - lo[1]) / 2 + 2; n = max(1, int(np.ceil((hi[2] - lo[2]) / (1.7 * h))))
        for b in range(n):
            zc = lo[2] + (b + .5) * (hi[2] - lo[2]) / n
            for i in range(0, 12, 6): save(f"{a.out}/body{b}_{i//6}.jpg", [pair((c[0], c[1], zc), h, y, e, f"body z {zc:.0f} yaw {y} elev {e}") for y, e in BODY[i:i + 6]])


if __name__ == "__main__": main()
