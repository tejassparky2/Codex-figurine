"""r8: owner circles (phone screenshots of the r7 face close-ups) -> hero_front px -> 3D (turned one-piece frame) ->
parts frame (rotate -20 deg about Z).  The close-ups were crops of renders/one_piece_r7/hero_front.png:
  groom  hero x 830..1310, y 20..560, x2   bride  hero x 470..880, y 160..700, x2
The screenshot shows the close-up scaled to the phone width (rows found from the image itself).
Hero = IN.world_view(az 0) of the exported one-piece model; the same view of color_r7/whole_inplace/couple_turn20_joined.npz
(the file that was exported) is rendered here and checked against hero_front.png (mask IoU) before any point is used.
usage: map_r8.py   (run from color_r8/work) -> circles_r8_map.json + overlay jpgs"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from pipeline import intake as IN

J = ROOT / "projects/couple_gown_sherwani"
SHOTS = {"groom": (J / "circles_r8/owner_groom_face.jpg", (830, 20), (960, 1080)),
         "bride": (J / "circles_r8/owner_bride_face_v2.jpg", (470, 160), (820, 1080))}
TURN = np.radians(20.0)


def to_parts(p):
    c, s = np.cos(-TURN), np.sin(-TURN)
    x, y, z = p
    return [round(c * x - s * y, 3), round(s * x + c * y, 3), round(z, 3)]


def main():
    z = np.load(J / "color_r7/whole_inplace/couple_turn20_joined.npz")
    V = z["v"].astype(np.float32); F = z["f"].astype(np.int64)
    o = IN.Ortho(V, F, np.zeros((len(V), 3), np.uint8))
    lo, hi = V.min(0).astype(float), V.max(0).astype(float)
    ppm = float(np.clip(1600.0 / (hi[2] - lo[2]), 4.0, 20.0))
    m, fr = IN.world_view(o, lo, hi, 0, ppm, ("clay", "height"))
    ids, H = m["ids"], m["height"]
    hero = cv2.imread(str(J / "renders/one_piece_r7/hero_front.png"))
    print("render", ids.shape, "hero", hero.shape[:2], "ppm", round(ppm, 4))
    mk = ids >= 0; mh = hero.min(2) < 250
    iou = (mk & mh).sum() / max((mk | mh).sum(), 1)
    print("mask IoU render vs hero_front:", round(float(iou), 4))
    assert iou > 0.98, "hero frame mismatch"
    out = {"ppm": ppm, "iou": float(iou), "circles": []}
    for who, (shot, (hx0, hy0), (zw, zh)) in SHOTS.items():
        im = cv2.imread(str(shot)); g = im.mean(2)
        rows = np.flatnonzero((g > 40).mean(1) > 0.3); y0, y1 = rows.min(), rows.max() + 1
        sc = (y1 - y0) / zh
        b, gg, r = [im[..., i].astype(int) for i in range(3)]
        red = (r > 150) & (gg < 90) & (b < 90)
        n, lab, st, cen = cv2.connectedComponentsWithStats(red.astype(np.uint8), 8)
        comps = [i for i in range(1, n) if st[i, 4] > 150]
        comps.sort(key=lambda i: (cen[i][1] // 150, cen[i][0]))
        ov = hero.copy()
        for k, i in enumerate(comps):
            stroke = ndi.binary_dilation(lab == i, iterations=6)
            fill = ndi.binary_fill_holes(stroke)
            inner = fill & ~ndi.binary_dilation(lab == i, iterations=2) if (fill & ~stroke).sum() > 200 else fill
            ys, xs = np.nonzero(inner)
            zx = xs / sc; zy = (ys - y0) / sc                         # zoom px
            hx = hx0 + (zx + 0.5) / 2 - 0.5; hy = hy0 + (zy + 0.5) / 2 - 0.5
            hxi = np.clip(np.round(hx).astype(int), 0, ids.shape[1] - 1); hyi = np.clip(np.round(hy).astype(int), 0, ids.shape[0] - 1)
            okp = ids[hyi, hxi] >= 0
            pts = IN.px_to_world(hxi[okp], hyi[okp], H[hyi[okp], hxi[okp]], fr, ppm)
            cx, cy = float(hx.mean()), float(hy.mean())
            cxi, cyi = int(round(cx)), int(round(cy))
            if ids[cyi, cxi] >= 0:
                c3 = IN.px_to_world([cxi], [cyi], [H[cyi, cxi]], fr, ppm)[0]
            else:
                c3 = np.median(pts, 0)
            rad = float(np.sqrt(((hx - cx) ** 2 + (hy - cy) ** 2).max()) / ppm)
            hull = cv2.convexHull(np.stack([hxi, hyi], 1).astype(np.int32))
            cv2.polylines(ov, [hull], True, (0, 0, 255), 1)
            cv2.putText(ov, f"{who[0]}{k}", (int(cx) - 8, int(cy) - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
            rec = dict(who=who, k=k, shot_px=[round(float(cen[i][0]), 1), round(float(cen[i][1]), 1)],
                       hero_px=[round(cx, 1), round(cy, 1)], hero_box=[int(hxi.min()), int(hyi.min()), int(hxi.max()), int(hyi.max())],
                       turned=np.round(c3, 3).tolist(), parts=to_parts(c3), radius_mm=round(rad, 2),
                       parts_cloud=[to_parts(p) for p in pts[:: max(1, len(pts) // 60)]])
            out["circles"].append(rec)
            print(who, k, "hero", rec["hero_px"], "box", rec["hero_box"], "parts", rec["parts"], "r", rec["radius_mm"])
        cv2.imwrite(f"hero_circles_{who}.jpg", ov[max(0, hy0 - 10): hy0 + zh // 2 + 60, max(0, hx0 - 10): hx0 + zw // 2 + 10])
    json.dump(out, open("circles_r8_map.json", "w"), indent=1)


if __name__ == "__main__":
    main()
