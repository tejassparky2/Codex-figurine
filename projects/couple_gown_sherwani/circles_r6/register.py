"""Owner screenshot of renders/r5u/hero_front.png -> hero pixels -> 3MF/part frame (x, z) and whole 150 mm frame.
usage: register.py  (writes circles_r6/circles_mapped.json + circles_r6/overlay.jpg)"""
import json, sys
from pathlib import Path
import cv2, numpy as np
J = Path(__file__).resolve().parents[1]; ROOT = J.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); from pipeline import model as MD
shot = cv2.imread(str(J / "circles_r6/owner_r5u_circles.jpg")); hero = cv2.imread(str(J / "renders/r5u/hero_front.png"))
y0, y1 = 205, 1795                                   # phone black bars cut off
S = shot[y0:y1]; gs = cv2.cvtColor(S, cv2.COLOR_BGR2GRAY); gh = cv2.cvtColor(hero, cv2.COLOR_BGR2GRAY)
red = (S[..., 2] > 150) & (S[..., 1] < 90) & (S[..., 0] < 90)
gs = gs.copy(); gs[cv2.dilate(red.astype(np.uint8), np.ones((7, 7))) > 0] = 255
best = None
for s in np.arange(0.80, 1.30, 0.01):                 # shot px * s = hero px
    t = cv2.resize(gs, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if t.shape[0] > gh.shape[0] or t.shape[1] > gh.shape[1]:
        th = min(t.shape[0], gh.shape[0]) - 2; tw = min(t.shape[1], gh.shape[1]) - 2
        t = t[:th, :tw]
    r = cv2.matchTemplate(gh, t, cv2.TM_CCOEFF_NORMED); _, mv, _, ml = cv2.minMaxLoc(r)
    if best is None or mv > best[0]: best = (mv, s, ml)
mv, s, (ox, oy) = best; print(f"match {mv:.3f} scale {s:.3f} offset {ox},{oy}")
# hero frame (preview_sheets: world_view az 0 over both parts)
Vs = [np.asarray(MD.load(str(p), None).V, float) for p in sorted((J / "models/parts_r5u").glob("*-U1.3mf"))]
V = np.concatenate(Vs); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2
hu = float(np.linalg.norm((hi - lo)[:2])) / 2 * 1.02; hv = float(hi[2] - lo[2]) / 2 * 1.02
ppm = float(np.clip(1600.0 / (hi[2] - lo[2]), 4.0, 20.0)); print("ppm", ppm, "hero size expect", 2 * hu * ppm, 2 * hv * ppm)
def to_world(px, py):          # screenshot px -> part frame x, z
    hx, hy = px * s + ox, (py - y0) * s + oy
    return c[0] + (hx + 0.5) / ppm - hu, c[2] + hv - (hy + 0.5) / ppm, hx, hy
SC = 130 / 150; DZ = -0.8667
# owner circles (screenshot px centre, radius px), read off the image
CIRC = [
 ("B1 bride R temple/cheek hair edge", "bride", 180, 632, 48),
 ("B2 bride forehead hairline L", "bride", 330, 578, 45),
 ("B3 bride forehead hairline R / parting", "bride", 470, 575, 50),
 ("B4 bride L cheek / hair edge", "bride", 482, 672, 42),
 ("B5 necklace left", "bride", 232, 850, 48),
 ("B6 necklace right / strap", "bride", 345, 862, 58),
 ("G1 groom R side of face by the ear", "groom", 566, 572, 48),
 ("G2 groom L temple hairline", "groom", 845, 455, 45),
 ("G3 groom L cheek beard edge by the ear", "groom", 855, 600, 58),
 ("G4 groom collar under the beard (his L)", "groom", 832, 742, 50),
 ("G5 clasped hands / groom R fingers", "groom", 600, 1005, 45),
 ("G6 jacket below the hands, by the buttons", "groom", 680, 1068, 62),
 ("G7 watch and L hand", "groom", 845, 1185, 68),
 ("G8 gown hem by the groom's shoe", "groom", 665, 1690, 45),
]
out = []; ov = hero.copy()
for cid, part, px, py, r in CIRC:
    x, z, hx, hy = to_world(px, py)
    out.append({"id": cid, "part": part, "x": round(float(x), 3), "z": round(float(z), 3), "r_mm": round(float(r * s / ppm), 2),
                "whole_x": round(float(x / SC), 2), "whole_z": round(float((z - DZ) / SC), 2), "hero_px": [round(hx), round(hy)]})
    cv2.circle(ov, (int(hx), int(hy)), int(r * s), (0, 0, 255), 2); cv2.putText(ov, cid.split()[0], (int(hx) + 5, int(hy)), 0, 0.6, (0, 0, 200), 2)
(J / "circles_r6/circles_mapped.json").write_text(json.dumps({"scale": s, "offset": [ox, oy], "match": mv, "ppm": ppm, "circles": out}, indent=1))
cv2.imwrite(str(J / "circles_r6/overlay.jpg"), ov, [cv2.IMWRITE_JPEG_QUALITY, 85])
for o in out: print(o)
