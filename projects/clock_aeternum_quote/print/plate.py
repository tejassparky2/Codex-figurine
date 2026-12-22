"""plate layout for the A1: clock 10 mm right of the middle, turned 180 deg so that every seam lands at 6 o'clock, on the stand; hands in the front left corner, prime tower in the back left corner"""
import numpy as np, os; H = os.path.dirname(os.path.abspath(__file__)) + "/one/"
for n in ("clock_white", "clock_black", "clock_red"): z = np.load(f"{H}{n}.npz"); np.savez(f"{H}p_{n}.npz", v=z["v"] * [-1, -1, 1] + [10, 0, 0], f=z["f"])
z = np.load(H + "hands.npz"); v = z["v"]; t = np.radians(305); q = v[:, :2] @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); w = q - q.min(0) + [-120, -120]
np.savez(H + "p_hands.npz", v=np.c_[w, v[:, 2]], f=z["f"]); print("hands to clock on the plate", round(np.hypot(w[:, 0] - 10, w[:, 1]).min() - 100.1, 1), "mm")
