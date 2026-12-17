"""Paint support BLOCKERS on every face inside the glasses zone (frames, lens openings, eyes behind them), 2026-12-06.

Why: grandma READY sliced in Snapmaker Orca with the owner's settings put 89 + 127 tree-support touches INSIDE the lens
openings (fragile_gate: trapped), even with the blockers on the frames and with 'on build plate only'. Supports that
stand inside a lens can only come out through the lens: they snap the rim. Blocking the whole zone stops them.
usage: block_lens_supports.py IN.3mf OUT.3mf --box X0 X1 Y0 Y1 Z0 Z1   (model mm, plate frame)
"""
import argparse, re, zipfile
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--box", type=float, nargs=6, required=True)
a = ap.parse_args()
x0, x1, y0, y1, z0, z1 = a.box
zi = zipfile.ZipFile(a.src)
name = [n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]
xml = zi.read(name)
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts")); import fast3mf, fastzip; fastzip.install()
V, F = fast3mf.parse_mesh(xml)[:2]
C = V[F].mean(1)
sel = (C[:, 0] >= x0) & (C[:, 0] <= x1) & (C[:, 1] >= y0) & (C[:, 1] <= y1) & (C[:, 2] >= z0) & (C[:, 2] <= z1)
print(f"{len(F):,} faces, {int(sel.sum()):,} in the box")
new = fast3mf.set_support_paint(xml, sel, "8")
zo = zipfile.ZipFile(a.dst, "w", zipfile.ZIP_DEFLATED, compresslevel=2)
for info in zi.infolist():
    zo.writestr(info, new if info.filename == name else zi.read(info.filename), compresslevel=2)
zo.close()
print("wrote", a.dst, "blockers now", new.count(b'paint_supports="8"'))
