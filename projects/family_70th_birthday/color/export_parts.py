"""Family 70th: one U1 paint_color 3MF per person part, printed STRAIGHT (owner 2026-12-01), from parts/<name>.npz
(build_parts.py run on the finished model whole/final_cut.npz, so the parts carry exactly the rendered colours).
Per part: 4-head plan upright (pause_plan.assign_heads_min_pauses: fewest pauses) -> --to-slot / --swap -> scripts/export_paint.py,
then scripts/print_gate.py --base --tilt-x 0 and pause notes (scripts/pause_plan.py).
usage: python export_parts.py [name ...]      out: ../models/parts/Family70-<Name>-U1.3mf (+ .plan.json, .gate.json)
TILT=-15 python export_parts.py grandma -> plan at that tilt (pause_plan convention, negative = face up), file
Family70-<Name>-U1-tilt15.3mf (owner 2026-12-03 tilts every part face up so supports miss the face)
"""
import json
import subprocess
import sys
from pathlib import Path

import os

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import pause_plan as pp  # noqa: E402

NAMES = ["skin", "black", "white", "lightblue", "silver", "brown", "red", "gold", "tan", "pink"]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3B2216", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
SPOOL = ["Apricot Skin", "Black", "Pure White", "Light blue", "Simply Silver", "Dark chocolate brown", "Red",
         "Yellow/gold", "Tan", "Pink"]
PY = sys.executable
OUT = H.parent / "models" / "parts"
OUT.mkdir(parents=True, exist_ok=True)
TILT = float(os.environ.get("TILT", "0"))
SUF = os.environ.get("SUF") or (f"-tilt{abs(TILT):g}" if TILT else "")   # SUF=-strong: a candidate beside the sent file
names = sys.argv[1:] or ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
for nm in names:
    z = np.load(H / "parts" / f"{nm}.npz")
    V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int)
    Vt = pp.tilt(V, TILT)
    r, lo, hi = pp.slot_ranges(Vt, F, L + 1)
    slots, present = pp.band_counts(lo, hi, L + 1, 0.2, 0.3, float(Vt[:, 2].max()))
    if present.sum(1).max() > 4:
        j = int(present.sum(1).argmax())
        print(f"{nm}: NO 4-HEAD PLAN at tilt {TILT:g}: " + ", ".join(NAMES[slots[i] - 1] for i in np.flatnonzero(present[j])))
        continue
    plan = pp.assign_heads_min_pauses(r, 4, 0.3, 1.0)   # fewest pauses (2026-12-03: grandma upright 5 -> 3)
    to_slot = [0] * len(NAMES); swaps, cur = [], {}
    for s_lo, h, k in sorted((s_lo, h, k) for h, segs in enumerate(plan) for (s_lo, s_hi, k) in segs):
        if k - 1 not in cur:
            cur[k - 1] = h; to_slot[k - 1] = h
        elif cur[k - 1] != h:
            swaps.append(f"{k - 1}:{h}@{s_lo - 0.3:.2f}"); cur[k - 1] = h
    pauses = []
    for h, segs in enumerate(plan):
        for (l1, h1, k1), (l2, h2, k2) in zip(segs[:-1], segs[1:]):
            if k1 != k2:
                pauses.append({"head": f"T{h}", "from": SPOOL[k1 - 1], "to": SPOOL[k2 - 1],
                               "pause_between_mm": [round(h1 + 0.3, 2), round(l2 - 0.3, 2)],
                               "pause_at_mm": round((h1 + l2) / 2, 2)})
    pal = [HEX[segs[0][2] - 1] for segs in plan]
    nice = nm.capitalize()
    three = OUT / f"Family70-{nice}-U1{SUF}.3mf"
    info = {"part": nm, "print": f"tilted {TILT:g} deg about X (face up)" if TILT else "upright (straight), owner 2026-12-01", "tilt_x": TILT,
            "size_mm": [round(float(x), 2) for x in np.ptp(V, 0)],
            "heads": [{"tool": f"T{h}", "spools": [SPOOL[k - 1] for _, _, k in segs]} for h, segs in enumerate(plan)],
            "pauses": pauses, "to_slot": to_slot, "swaps": swaps,
            "glue_faces": int(np.asarray(z["cap"]).sum())}
    (OUT / f"Family70-{nice}-U1{SUF}.plan.json").write_text(json.dumps(info, indent=1))
    cmd = [PY, str(ROOT / "scripts" / "export_paint.py"), str(H / "parts" / f"{nm}.npz"), str(three), "--palette",
           ",".join(pal), "--to-slot", ",".join(map(str, to_slot)), "--tilt-x", str(TILT), "--name", f"Family70-{nice}", "--no-gate"]
    for s in swaps:
        cmd += ["--swap", s]
    r_ = subprocess.run(cmd, capture_output=True, text=True)
    print(r_.stdout.strip().splitlines()[-1] if r_.stdout.strip() else r_.stderr[-400:])
    print(f"{nm}: {len(pauses)} pause(s); heads " + " | ".join(f"T{h} " + ">".join(NAMES[k - 1] for _, _, k in segs)
                                                         for h, segs in enumerate(plan)), flush=True)
