"""r1c: hair_edge_score on a part whose head the auto-finder misses (groom r1c from m2 on: "0/0 head(s) flagged" =
a silent OK).  The head frame is detected on a REFERENCE file with the same geometry (color_r1/fixed/groom.npz, where
detection works) and reused for the target (hair_edge_score's own ref_heads path).  Same zones, thresholds, report.
usage: c12_hair.py target.npz reference.npz report.json [sheet_dir]"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT))
import hair_edge_score as H
import speed

tgt, ref, rep = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sheet = Path(sys.argv[4]) if len(sys.argv) > 4 else None
job = ROOT / "projects/couple_green_saree/JOB.yaml"
z = np.load(ref)
V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
cen, _, _ = speed.face_geometry(V, F)
heads, _ = H._auto_find_heads(V, F, L, 0, 1, 2, style="semi_real", cen_all=cen)
if not heads:
    raise SystemExit("reference head not found either")
print("reference heads:", {k: np.round(v["origin"], 2).tolist() for k, v in heads.items()})
orig = H._auto_find_heads
H._auto_find_heads = lambda *a, **k: orig(*a, **dict(k, ref_heads=heads))
argv = [str(tgt), "--job", str(job), "--report", str(rep)] + (["--sheet", str(sheet)] if sheet else ["--no-render"])
raise SystemExit(H.main(argv))
