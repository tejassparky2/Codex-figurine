"""eval_1215: one row per mesh from the gate jsons (face_gate, bump_gate, strand_gate, clay_check) + run_meas runtime/RAM.
usage: gate_table.py GATES_DIR name ...   -> markdown rows"""
import json, re, sys
from pathlib import Path

G = Path(sys.argv[1])


def meas(p):
    try:
        m = re.search(r"MEAS exit=(-?\d+) runtime_s=([\d.]+) peak_mb=(\d+)", p.read_text(errors="replace"))
        return f"{float(m.group(2)):.0f}s/{int(m.group(3)) / 1024:.1f}G" if m else "-"
    except OSError:
        return "-"


def load(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


print("| mesh | face_gate printable / all (wall mm2, brow tails R/L, corners) | bump_gate printable (rough skin|black, hairline, black|gold) | strand_gate runs | clay_check (uncol / spill / off-crease mm2, findings) |")
print("|---|---|---|---|---|")
for n in sys.argv[2:]:
    f = load(G / f"face_{n}.json"); b = load(G / f"bump_{n}.json"); s = load(G / f"strand_{n}.json")
    c = load(G / f"clay_{n}" / "clay_check.json")
    fs = "-"
    if f:
        fc = [x for x in f["faces"] if "iod_mm" in x]
        brows = [x for x in f["findings"] if x["type"] == "brow_tail"]
        w = fc[0].get("wall_mm2") if fc else None
        cr = fc[0].get("corner_R", {}) if fc else {}; cl = fc[0].get("corner_L", {}) if fc else {}
        fs = (f"{f['printable']} / {len(f['findings'])} (wall {w}, brow {sum(x.get('area_mm2', 0) for x in brows):.2f}, "
              f"corners R {cr.get('inner')}/{cr.get('outer')} L {cl.get('inner')}/{cl.get('outer')}) [{meas(G / f'face_{n}.log')}]")
    bs = "-"
    if b:
        e = b["edges"]
        g = lambda k: e.get(k, {}).get("rough_share", "-")
        bs = f"{b['printable']} ({g('skin|black')}, {g('hairline (skin|hair body)')}, {g('black|gold')}) [{meas(G / f'bump_{n}.log')}]"
    ss = "-"
    if s:
        ss = f"{sum(1 for x in s['findings'] if x.get('printable'))} [{meas(G / f'strand_{n}.log')}]"
    cs = "-"
    if c:
        t = c.get("totals", c.get("summary", {}))
        cs = json.dumps(t)[:160] + f" [{meas(G / f'clay_{n}.log')}]"
    print(f"| {n} | {fs} | {bs} | {ss} | {cs} |")
