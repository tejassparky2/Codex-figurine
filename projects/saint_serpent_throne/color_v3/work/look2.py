import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
pre = sys.argv[1] if len(sys.argv) > 1 else "lab"; out = sys.argv[2] if len(sys.argv) > 2 else "look/lab.jpg"
Vs, Fs, Ls = [], [], []; off = 0
for p in ["serpent", "pot", "saint", "base"]:
    z = np.load(f"{pre}_{p}.npz"); Vs.append(z["v"]); Fs.append(z["f"] + off); off += len(z["v"]); Ls.append(z["l"])
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls).astype(np.int16)
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
c = (V.min(0) + V.max(0)) / 2; half = 78
t = [rv.label(lk.shot(c, half, y, 0, 600, mode="lit", Hh=840)[0], f"y{y}") for y in (0, 90, 180, 270)]
rv.grid(t, 4).save(out)
hc = np.array([0, -8, 112.0])
t = [rv.label(lk.shot(hc, 14, y, 0, 600)[0], f"face y{y}") for y in (0, 35, -35)]
rv.grid(t, 3).save(out.replace(".jpg", "_face.jpg"))
