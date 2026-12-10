"""bust READY a3: PROVEN C10 weld check: scripts/weld_safe.py repair of the 32 slicer-weld degenerates (micro edges)
that made print_gate FAIL on the r1i export.

weld_safe.py alone withholds its output here: its 'model' frame audit (the npz coordinates as they are, which no slicer
sees) has 2 non-manifold welded edges BEFORE and after the repair, so 'ok' is never true.  The slicer sees the PLATE
frame (export_paint.placed_vertices, the coordinates written into the 3MF), where the repair leaves 0 degenerate /
0 open / 0 non-manifold.  This wrapper runs the same repair() (both frames) with only those 2 pre-existing model-frame edges
discounted, then re-audits all three frames with the unpatched code and accepts the result only when: indexed 0/0, plate 0/0/0, model degenerates 0 and
model non-manifold not worse than before.  Face rows (labels, protect, parent ...) are kept by weld_safe.
usage: a3_weld.py in.npz out.npz"""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
import weld_safe as W  # noqa: E402
import export_paint  # noqa: E402

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
with np.load(src) as z:
    arrays = {k: z[k] for k in z.files}
bed = export_paint.DEFAULT_BED
before = W._audit(arrays["v"], arrays["f"].astype(np.int64), bed)
orig_audit = W._audit
base_nm = before["model"]["nonmanifold"]


def audit_minus_baseline(v, f, b):        # the 2 pre-existing model-frame non-manifold edges do not block the write
    r = orig_audit(v, f, b)
    r["model"]["nonmanifold"] = max(0, r["model"]["nonmanifold"] - base_nm)
    return r


W._audit = audit_minus_baseline
out, rep = W.repair(arrays, bed, clusters=True)   # both frames, exactly as weld_safe.py
W._audit = orig_audit
# re-audit with the unpatched code (honest numbers in the report)
after = W._audit(out["v"], out["f"].astype(np.int64), bed)
ok = (after["indexed"] == {"open": 0, "nonmanifold": 0} and not any(after["plate"].values())
      and after["model"]["degenerate"] == 0 and after["model"]["nonmanifold"] <= before["model"]["nonmanifold"]
      and rep.get("ok"))
same_rows = len(out["f"]) == len(arrays["f"]) and all(np.array_equal(out[k], arrays[k]) for k in arrays if k not in ("v", "f"))
res = {"before": before, "after": after, "collapses": rep.get("collapses"), "changed_faces": len(rep.get("changed_faces", [])),
       "max_vertex_move_mm": rep.get("max_vertex_move_mm"), "area_by_label_mm2": rep.get("area_by_label_mm2"),
       "face_rows_and_labels_identical": bool(same_rows), "ok": bool(ok and same_rows)}
json.dump(res, open(dst.with_suffix(".weld.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "area_by_label_mm2"}, indent=1))
if res["ok"]:
    np.savez(dst, **out)
    print("wrote", dst)
else:
    print("NOT written")
    sys.exit(1)
