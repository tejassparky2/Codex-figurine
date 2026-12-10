"""Support extrusion length per 10 mm height band in a G-code (where do supports touch?).  usage: support_height.py plate_1.gcode"""
import re, sys
import numpy as np
z = 0.0; typ = ""; x = y = None; acc = {}
for ln in open(sys.argv[1], errors="ignore"):
    if ln.startswith(";TYPE:"):
        typ = ln[6:].strip(); continue
    if ln.startswith(";Z:"):
        z = float(ln[3:]); continue
    if ln.startswith("G1") or ln.startswith("G0"):
        mx = re.search(r"X([-\d.]+)", ln); my = re.search(r"Y([-\d.]+)", ln); me = re.search(r"E([-\d.]+)", ln)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and "upport" in typ and x is not None:
            b = int(z // 10) * 10; acc[b] = acc.get(b, 0) + float(np.hypot(nx - x, ny - y))
        x, y = nx, ny
for b in sorted(acc): print(f"  z {b:3d}-{b+10:3d} mm: support {acc[b]/1000:6.2f} m")
