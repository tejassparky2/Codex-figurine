"""One row of the v7 candidate table: slice a plate with slice7.sh (+ extra --set), then judge the REAL G-code with
gcode_overhang.py, gcode_columns.py and touchmap7.py, and read Bambu's warning.  Writes <out_dir>/row.json.
usage: python trial7.py <plate.3mf> <out_dir> [--ref-vox vox4] [-- extra slice7.sh arguments]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
a = sys.argv
extra = a[a.index("--") + 1:] if "--" in a else []
plate, out = Path(a[1]), Path(a[2])
ref = a[a.index("--ref-vox") + 1] if "--ref-vox" in a else None
out.mkdir(parents=True, exist_ok=True)
py = sys.executable
BASH = r"C:\Program Files\Git\bin\bash.exe"
r = subprocess.run([BASH, str(H / "slice7.sh").replace("\\", "/"), str(plate).replace("\\", "/"), str(out).replace("\\", "/")] + extra,
                   capture_output=True, text=True)
(out / "slice.log").write_text(r.stdout + r.stderr, encoding="utf-8")
row = {"plate": plate.name, "extra": extra}
g = out / "plate_1.gcode"
if not g.is_file():
    row["error"] = "slice failed"
    json.dump(row, open(out / "row.json", "w"), indent=1)
    print(json.dumps(row))
    sys.exit(1)
res = json.load(open(out / "result.json"))
p = res["sliced_plates"][0]
row["warning"] = p.get("warning_message", "")
row["minutes"] = round(p["main_predication"] / 60)
row["grams"] = round(p["filaments"][0]["total_used_g"], 1)
head = open(g, encoding="utf-8", errors="replace").read(200000)
m = re.search(r"; max_z_height: ([\d.]+)", head)
row["height_mm"] = float(m.group(1)) if m else None
o = subprocess.run([py, str(H / "gcode_overhang.py"), str(g), "--json", str(out / "overhang.json"), "--png", str(out / "overhang.png")],
                   capture_output=True, text=True)
(out / "overhang.txt").write_text(o.stdout + o.stderr, encoding="utf-8")
oj = json.load(open(out / "overhang.json"))
row["overhang"] = "PASS" if o.returncode == 0 else f"FAIL {len(oj['fails'])}"
row["overhang_kinds"] = {}
for f in oj["fails"]:
    row["overhang_kinds"][f["kind"]] = row["overhang_kinds"].get(f["kind"], 0) + 1
row["overhang_sum_mm2"] = round(sum(c["area_mm2"] for c in oj["chains"] if c["kind"] != "bridge"), 1)
row["worst_layer_mm"] = max([c["max_reach_mm"] for c in oj["chains"] if c["kind"] != "bridge"], default=0)
c = subprocess.run([py, str(H / "gcode_columns.py"), str(g)], capture_output=True, text=True)
(out / "columns.txt").write_text(c.stdout + c.stderr, encoding="utf-8")
m = re.search(r"thin columns .*: (\d+)", c.stdout)
row["thin_columns"] = int(m.group(1)) if m else None
cmd = [py, str(H / "touchmap7.py"), str(plate), str(out), "--json", str(out / "touch.json"), "--png", str(out / "touch.jpg")]
if ref:
    cmd += ["--ref-vox", ref]
t = subprocess.run(cmd, capture_output=True, text=True)
(out / "touch.txt").write_text(t.stdout + t.stderr, encoding="utf-8")
if (out / "touch.json").is_file():
    tj = json.load(open(out / "touch.json"))
    row["touch"] = tj["verdict"]
    for k in ("touch_mm2", "hidden_mm2", "edge_mm2", "visible_mm2", "arm_outside_mm2", "lens_wall_mm2", "trapped_support_mm"):
        row[k] = round(sum(pp.get(k, 0) for pp in tj["pairs"].values()), 2)
    ws = [pp["worst_touch"] for pp in tj["pairs"].values() if "worst_touch" in pp]
    if ws:
        row["section_min_at_touch_mm2"] = min(pp["section_at_touch_mm2"]["min"] for pp in tj["pairs"].values() if "worst_touch" in pp)
        row["worst_break_N"] = min(w["break_N"] for w in ws)
    row["deepest_in_ring_mm"] = max(pp.get("deepest_in_ring_mm", 0) for pp in tj["pairs"].values())
else:
    row["touch"] = "error: " + t.stderr[-300:]
json.dump(row, open(out / "row.json", "w"), indent=1)
print(json.dumps(row))
