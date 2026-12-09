"""r1i: scripts/view_sawtooth.py (B4) on each brow of the final npz (part frame), views round the face direction:
yaw0 + 0, +-30, +-60 and 35 above / below.  --fix: groom only, view_sawtooth --fix per brow window (labels only; flagged faces take the smoothed colour; all
       groom flags sat on the brow band ends, none on frame / eyes: check/saw_classified_i5.json) -> work/groom_i6.npz,
       then the check again on it (tag i6).
usage: i6_sawtooth.py [--fix | --tag TAG]  -> check/saw_<who>_<side>.json/.png, check/saw.json"""
import json, math, subprocess, sys
import numpy as np
import r1i_lib as RL
from r1i_lib import hc
from h_common import r1d
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
seed = json.load(open(RL.WORK / "seed.json"))
FIX = "--fix" in sys.argv
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "i5"
res = {}
for who in (("groom",) if FIX or TAG != "i5" else ("groom", "bride")):
    src = RL.WORK / f"{who}_{TAG}.npz"
    if FIX:
        import shutil
        shutil.copy(src, RL.WORK / f"{who}_i6.npz"); src = RL.WORK / f"{who}_i6.npz"
    o, eu, ev, en, _ = hc.frame(who)
    enp = r1d.to_part(en[None], who)[0] - r1d.to_part(np.zeros((1, 3)), who)[0]
    y0 = math.degrees(math.atan2(-enp[0], -enp[1]))
    views = ";".join(f"{y0 + dy:.1f},{e}" for dy, e in ((0, 0), (30, 0), (-30, 0), (60, 0), (-60, 0), (0, 35), (0, -35)))
    for side in ("R", "L"):
        at = r1d.to_part(np.array(seed[f"{who}_targets"][side])[None], who)[0]
        out = RL.I / "check" / (f"saw_{who}_{side}" + ("_fix" if FIX else "" if TAG == "i5" else f"_{TAG}"))
        cmd = [PY, str(RL.I.parents[2] / "scripts/view_sawtooth.py"), str(src), f"--at={at[0]:.3f},{at[1]:.3f},{at[2]:.3f}",
               "--half=4.0", f"--views={views}", f"--json={out}.json", f"--marks={out}.png", f"--name={who}_{side}"] + ([f"--fix={src}"] if FIX else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        res[f"{who}_{side}"] = dict(exit=r.returncode, tail=r.stdout.strip().splitlines()[-3:] if r.stdout else r.stderr[-500:])
        print(who, side, r.returncode, res[f"{who}_{side}"]["tail"], flush=True)
json.dump(res, open(RL.I / "check" / ("saw_fix.json" if FIX else "saw.json" if TAG == "i5" else f"saw_{TAG}.json"), "w"), indent=1)
