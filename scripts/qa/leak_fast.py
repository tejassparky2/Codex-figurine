"""leak_fast.py : the leak sheet (clay | paint, every head from all sides, above and below, and the body) drawn with quick_render's no-shadow mode: ~0.1 s a picture instead of ~2 s.
leak_fast.py MODEL.npz OUT_PREFIX --pal "#hex,..." [--gold 6] [--head name=x,y,z,half[,yaw0]] [--at name=x,y,z,half,yaw,elev ...] [--body] [--px 800]
yaw0 = where the face looks (0 = front).  LOOK AT every sheet; it draws, it does not judge."""
import argparse, sys, numpy as np; from pathlib import Path; from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import quick_render as Q
HV = [(0, 0), (-35, 0), (35, 0), (-65, 0), (65, 0), (-95, 0), (95, 0), (0, 50), (-40, 40), (40, 40), (0, -35), (-40, -30), (40, -30), (140, 10), (180, 0), (-140, 10)]
BV = [(0, 0), (45, 0), (90, 0), (135, 0), (180, 0), (-135, 0), (-90, 0), (-45, 0), (0, -45), (90, -45), (180, -45), (-90, -45), (0, 50), (90, 50), (180, 50), (-90, 50)]
def main():
    a = argparse.ArgumentParser(); a.add_argument("model"); a.add_argument("out"); a.add_argument("--pal", required=True); a.add_argument("--gold", type=int, default=-1); a.add_argument("--head", action="append", default=[]); a.add_argument("--at", action="append", default=[]); a.add_argument("--body", action="store_true"); a.add_argument("--px", type=int, default=800); a = a.parse_args()
    P = a.pal.split(","); V, F, L = Q.load([a.model]); S = [Q.Studio(V, F, L, ["#C9C9C6"] * len(P), -1), Q.Studio(V, F, L, P, a.gold)]; lo, hi = V.min(0), V.max(0)
    def pair(c, h, yaw, el, t, mg=-.25):
        b = [c[0] - h, c[0] + h, c[1] - h, c[1] + h, c[2] - h, c[2] + h]; o = Image.new("RGB", (2 * a.px, a.px)); [o.paste(s.shot(yaw, b, a.px, a.px, margin=mg, elev=el, fast=True), (i * a.px, 0)) for i, s in enumerate(S)]; ImageDraw.Draw(o).text((6, 6), t, fill=(200, 0, 0)); return o
    def sheet(fn, r, cols=2):
        o = Image.new("RGB", (cols * 2 * a.px, -(-len(r) // cols) * a.px), "white"); [o.paste(m, (i % cols * 2 * a.px, i // cols * a.px)) for i, m in enumerate(r)]; o.save(fn, quality=90); print(fn)
    for s in a.head:
        n, q = s.split("="); q = list(map(float, q.split(","))); y0 = q[4] if len(q) > 4 else 0
        r = [pair(q[:3], q[3], y0 + y, e, f"{n} yaw {y0 + y:g} elev {e}") for y, e in HV]; [sheet(f"{a.out}_{n}_{k // 8 + 1}.jpg", r[k:k + 8]) for k in (0, 8)]
    if a.body: c = (lo + hi) / 2; h = (hi - lo).max() / 2 * 1.02; r = [pair(c, h, y, e, f"yaw {y} elev {e}", -.1) for y, e in BV]; [sheet(f"{a.out}_body_{k // 8 + 1}.jpg", r[k:k + 8]) for k in (0, 8)]
    if a.at: sheet(a.out + "_at.jpg", [pair(q[:3], q[3], q[4], q[5] if len(q) > 5 else 0, n) for n, q in ((s.split("=")[0], list(map(float, s.split("=")[1].split(",")))) for s in a.at)])
if __name__ == "__main__": main()
