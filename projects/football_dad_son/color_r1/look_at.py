"""look_at.py mesh.npz labels.npy|- out.png cx cy cz half [yaws] [elev] [modes] : crop sheet (grey/lit/flat)"""
import sys
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, rv
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"]
L = z["l"] if sys.argv[2] == "-" else np.load(sys.argv[2])
p = [float(t) for t in sys.argv[4:7]]; half = float(sys.argv[7])
yaws = [int(a) for a in sys.argv[8].split(",")] if len(sys.argv) > 8 else [0]
elev = float(sys.argv[9]) if len(sys.argv) > 9 else 0
modes = sys.argv[10].split(",") if len(sys.argv) > 10 else ["grey", "flat"]
W = int(sys.argv[11]) if len(sys.argv) > 11 else 600
lk = rv.Look(V, F, L)
rv.sheet(lk, p, half, yaws, elev, W, modes).save(sys.argv[3])
