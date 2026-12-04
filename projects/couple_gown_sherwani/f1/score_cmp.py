"""F1: per-fixture comparison of arms against r5u (f1/score_<arm>.txt from circles.py check on the frozen
f1/circles_snapshot.json).  usage: score_cmp.py arm [arm ...]"""
import re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
def res(n):
    d = {}
    for l in open(H / f"score_{n}.txt", encoding="utf-8", errors="replace"):
        m = re.match(r"^(PASS|FAIL)\s+(r\d\.\S+.{0,40})", l)
        if m: d[m.group(2).strip()] = m.group(1) == "PASS"
    return d
R = {n: res(n) for n in ["r5u"] + sys.argv[1:]}
for n in R:
    lost = [k[:28] for k in R["r5u"] if R["r5u"][k] and not R[n].get(k)]
    won = [k[:5] for k in R["r5u"] if not R["r5u"][k] and R[n].get(k)]
    r5 = sum(v for k, v in R[n].items() if k.startswith("r5")); r6 = sum(v for k, v in R[n].items() if k.startswith("r6"))
    n5 = sum(1 for k in R[n] if k.startswith("r5")); n6 = sum(1 for k in R[n] if k.startswith("r6"))
    print(f"{n:8s} {sum(R[n].values())}/{len(R[n])}  r5 {r5}/{n5} r6 {r6}/{n6}  lost vs r5u: {lost}  won: {won}")
