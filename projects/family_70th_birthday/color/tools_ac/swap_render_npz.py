"""Recolour a paint_color 3MF by its pause swaps so the preview shows what PRINTS (2026-12-06).

preview_sheets shows the loaded slot colours only; with pause swaps a slot prints another colour above the pause Z.
usage: swap_render_npz.py READY.3mf OUT.npz OUT_palette.json --swap SLOT:Z:HEX [--swap ...]
  SLOT 1-based head, Z = pause height on the plate (straight files: Z above the lowest vertex), HEX = colour above Z.
  Several swaps on one slot are applied in Z order. Face Z = centroid Z.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[4]), str(Path(__file__).resolve().parents[4] / "scripts")]
from pipeline import model as MD

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("pal")
ap.add_argument("--swap", action="append", default=[])
a = ap.parse_args()
m = MD.load(a.src)
V, F, L = m.V, m.F, m.L.astype(np.int16).copy()
z = V[F].mean(1)[:, 2] - V[:, 2].min()
print(f"height {V[:,2].max()-V[:,2].min():.2f} mm, slots {m.hexes}")
hexes = list(m.hexes)
sw = sorted((int(s.split(':')[0]) - 1, float(s.split(':')[1]), s.split(':')[2]) for s in a.swap)
sw.sort(key=lambda t: t[1])
orig = L.copy()
for slot, zz, hx in sw:
    if hx not in hexes:
        hexes.append(hx)
    sel = (orig == slot) & (z >= zz)
    L[sel] = hexes.index(hx)
    print(f"slot {slot+1} above {zz} -> {hx}: {int(sel.sum()):,} faces")
np.savez_compressed(a.out, v=V, f=F, l=L)
json.dump(hexes, open(a.pal, "w"))
