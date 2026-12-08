"""quick look: look.py mesh.npz labels.npy|- out.png [yaws] [mode]  (full turnaround of a labelled mesh)"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]
L = z["l"] if sys.argv[2] == "-" else np.load(sys.argv[2])
yaws = [int(a) for a in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0, 90, 180, 270]
mode = sys.argv[5] if len(sys.argv) > 5 else "flat"
lk = rv.Look(V, F, L)
rv.turnaround(lk, yaws, W=700, Hh=860, mode=mode).save(sys.argv[3])
