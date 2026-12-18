"""Beach couple base + its plaque + reprints of the kurta boy plaque and the family-4 plaque (0.3 mm smaller) on ONE A1 plate (owner 2026-12-19: "Let's reprint
krutha boy base plaque it's mix red black white Let's print with next base together"). Slots: 1 black, 2 white, 3 red."""
import sys, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts")); import mesh3mf
b = mesh3mf.read_3mf(ROOT / "projects/beach_couple_wave/base/BeachCouple-base-flat-top-U1.3mf").meshes
k = mesh3mf.read_3mf(ROOT / "projects/kurta_boy_pixar/base_36/KurtaBoy-base-U1.3mf").meshes
# family of 4 plaque reprint (owner 2026-12-19 cut it while trying it on the wrong base), original size
fam = mesh3mf.read_3mf(ROOT / "projects/family_four_heart/base/Family4-base-U1.3mf").meshes[1]
SHRINK = 0.0   # owner: it fit fine, he had tried it on the family-of-3 base; reprint only because it was cut
objs, off = [], []
for m, (x, y) in ((b[0], (128, 166)), (b[1], (128, 106)), (k[1], (128, 82)), (fam, (128, 58))):
    v = np.asarray(m.vertices, float); f = np.asarray(m.triangles); pc = list(m.paint_codes) if m.paint_codes is not None and len(m.paint_codes) else [""] * len(f)
    v = v - [(v[:, 0].max() + v[:, 0].min()) / 2, (v[:, 1].max() + v[:, 1].min()) / 2, v[:, 2].min()]
    if m is fam and SHRINK:
        e = np.ptp(v, 0); v[:, 0] *= (e[0] - 2 * SHRINK) / e[0]; v[:, 1] *= (e[1] - 2 * SHRINK) / e[1]
    objs.append((v, f, pc)); off.append((x, y))
    print(m.name, len(f), np.ptp(v, 0).round(1), "at", (x, y))
mesh3mf.write_bambu_project(sys.argv[1], objs, ["#0E0E10", "#FFFFFF", "#BB1D11"], offsets=off, name="BeachBase-Plaques")
