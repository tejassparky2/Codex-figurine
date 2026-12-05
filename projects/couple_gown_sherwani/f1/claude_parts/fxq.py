"""quick fixture check of some fixture ids on in-memory part dicts (same verdicts as circles.py check)."""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import fixtures as FX, model as M
CIRC = H.parents[1] / "circles.json"; PAL = str(H.parents[1] / "color" / "palette.json")
_names = None

def check(parts, prefixes):
    """parts: {name: dict(v,f,l)}; prefixes: fixture id prefixes. -> list of (id, status, detail)"""
    d = FX.load(CIRC, M.read_names(None, PAL)); names = d["palette"]
    hexes = M.read_palette(PAL)
    out = []
    for fx in d["fixtures"]:
        if not any(fx["id"].startswith(p) for p in prefixes): continue
        if fx.get("part", "bride") not in parts: continue
        m = parts[fx.get("part", "bride")]
        mod = M.Model(np.asarray(m["v"], np.float32), np.asarray(m["f"], np.int32), np.asarray(m["l"]).astype(np.int16), hexes)
        r = FX.check_one(mod, fx, names)
        out.append((fx["id"], r["status"], r["detail"]))
    return out
