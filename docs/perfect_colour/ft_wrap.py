"""bench wrapper: run scripts/face_trace.py on a coloured npz (l + frgb).  usage: ft_wrap.py IN.npz OUT.npz PALETTE STYLE [extra args]"""
import subprocess, sys, numpy as np
from pathlib import Path
inp, out, pal, style = sys.argv[1:5]
names = ",".join(x.split("=")[0] for x in pal.split(",")); hexes = ",".join(x.split("=")[1] for x in pal.split(","))
rgb = Path(out).with_suffix(".rgb.npy"); np.save(rgb, np.load(inp)["frgb"])
r = subprocess.run([sys.executable, "scripts/face_trace.py", inp, out, "--palette", hexes, "--names", names, "--style", style,
                    "--rgb", str(rgb), "--report", str(Path(out).with_suffix(".report.json"))] + sys.argv[5:])
rgb.unlink(missing_ok=True); sys.exit(r.returncode)
