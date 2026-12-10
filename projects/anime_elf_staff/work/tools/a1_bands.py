import sys, json, numpy as np
sys.path.insert(0, "../../../scripts"); import pause_plan as PP
z = np.load("strong_a1.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(int).copy()
G = json.load(open("staff_geo.json")); m = np.array(G["m"]); d = np.array(G["d"])
c = V[F].mean(1); w = c - m; t = w @ d; r = np.linalg.norm(w - np.outer(t, d), axis=1)
staff = (r < 7) | ((t > 50) & (r < 20))
L[(L == 5) & ~staff & (c[:, 2] > 75) & (c[:, 2] < 100) & (c[:, 1] < -5)] = 1
N = ["skin", "black", "white", "gold", "silver", "red"]; out = {}
for deg in (-45.0, 0.0):
    Vt = PP.tilt(V, deg); rng, lo, hi = PP.slot_ranges(Vt, F, L)
    print(f"== tilt {deg:+.0f}: height {Vt[:,2].max():.1f}")
    for k, q in sorted(rng.items()): print(f"   {N[k]:<6} core z {q['core_z'][0]:6.1f}-{q['core_z'][1]:6.1f}  area {q['area_mm2']:7.0f} mm2")
    zs = np.arange(0, Vt[:, 2].max(), 0.5); cnt = []
    for zz in zs:
        pres = [N[k] for k, q in rng.items() if q['core_z'][0] - 0.3 <= zz <= q['core_z'][1] + 0.3]
        cnt.append(len(pres))
    cnt = np.array(cnt); bad = zs[cnt > 4]
    print(f"   heights with >4 colours: {len(bad)*0.5:.1f} mm of {zs[-1]:.0f} (from {bad.min() if len(bad) else 0:.1f} to {bad.max() if len(bad) else 0:.1f}); max {cnt.max()}")
    # red only on the staff: how much of the >4 band is due to red?
    out[deg] = {N[k]: q['core_z'] for k, q in rng.items()}
json.dump(out, open("bands_a1.json", "w"), indent=1)
