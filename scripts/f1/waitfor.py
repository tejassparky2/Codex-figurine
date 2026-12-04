#!/usr/bin/env python3
"""F1 compute sharing (coordinator rule 2026-12-05): before an Orca slice, wait until no snapmaker-orca /
orca-slicer process is running; before a heavy step, wait until at least --ram GB is free.  Checks every 20 s.

    python scripts/f1/waitfor.py [--orca] [--ram 3]
"""
import argparse
import time

import psutil

ap = argparse.ArgumentParser(); ap.add_argument("--orca", action="store_true"); ap.add_argument("--ram", type=float, default=0)
a = ap.parse_args()
t0 = time.time()
while True:
    busy = []
    if a.orca:
        busy += [p.info["name"] for p in psutil.process_iter(["name"])
                 if p.info["name"] and ("orca" in p.info["name"].lower() or "slicer" in p.info["name"].lower())]
    free = psutil.virtual_memory().available / 2 ** 30
    if a.ram and free < a.ram:
        busy.append(f"RAM {free:.1f} GB free")
    if not busy:
        break
    print(f"waiting ({int(time.time() - t0)} s): {', '.join(busy)}", flush=True)
    time.sleep(20)
print(f"waited {time.time() - t0:.0f} s")
