"""lash width (front view, perpendicular to the lid) for several outputs.  usage: lashw.py NAME:path_with_WHO ..."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
out = {}
for spec in sys.argv[1:]:
    nm, p = spec.split(":", 1)
    for who in ("groom", "bride"):
        f = C.X / p.replace("WHO", who)
        if not f.exists():
            continue
        r = C.lash_width2(C.load(f), who)
        out[f"{nm}_{who}"] = r
        print(nm, who, {k: (None if v is None else {kk: v[kk] for kk in ("min", "p05", "median", "p95", "max", "std_over_mean", "gap_mm", "worst_gap_run_mm")}) for k, v in r.items()})
old = json.load(open(C.X / "scores/lash_width2.json")) if (C.X / "scores/lash_width2.json").exists() else {}
old.update(out); json.dump(old, open(C.X / "scores/lash_width2.json", "w"), indent=1)
