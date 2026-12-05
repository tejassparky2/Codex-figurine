"""Faces along the boundary a clean_boundary fixture judges (both sides of every a|b edge in the judged patch).
fxfaces(d, fixture_id_prefix) -> (faces, protected flags of the two sides)"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline import boundary as B
from pipeline import fixtures as FX
NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}


def fxfaces(d, prefix, circles=None):
    circ = json.load(open(circles or Path(__file__).resolve().parents[1] / "circles.json"))
    fx = [f for f in circ["fixtures"] if f["id"].startswith(prefix)][0]
    class M: pass
    m = M(); m.V, m.F, m.L = d["v"].astype(np.float64), d["f"].astype(np.int64), d["l"].astype(np.int64)
    ids = FX._judged(m, fx); topo = B.Topo(m.V, m.F, ids)
    a, b = [NAMES[c] for c in fx["expect"]["colours"]]
    eid = B.pair_edges(topo, m.L[ids], a, b)
    ga, gb = ids[topo.fa[eid]], ids[topo.fb[eid]]
    return ga, gb, fx
