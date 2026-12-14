"""render accepted | current crops at the top qa_az spots (camera = the finding's best view).
usage: spots_cmp.py qa.json accepted.npz current.npz OUT.jpg [N] [first] [half]"""
import sys, json, math, subprocess
from pathlib import Path
d = json.load(open(sys.argv[1])); F = d["findings"]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 10; k0 = int(sys.argv[6]) if len(sys.argv) > 6 else 0
h = float(sys.argv[7]) if len(sys.argv) > 7 else 1.5
sp = []
for s in d["spots"][k0:k0 + N]:
    f = F[s["worst"]]; bv = (f.get("extra") or {}).get("best_view") or [0, 1, 0]
    yaw = math.degrees(math.atan2(bv[0], bv[1])); el = -math.degrees(math.asin(max(-1, min(1, bv[2]))))
    sp.append(f"{s['at'][0]:.2f},{s['at'][1]:.2f},{s['at'][2]:.2f},{h},{yaw:.0f},{el:.0f}")
H = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(H / "r_cmp.py"), sys.argv[2], sys.argv[3], sys.argv[4], ";".join(sp)], check=True)
