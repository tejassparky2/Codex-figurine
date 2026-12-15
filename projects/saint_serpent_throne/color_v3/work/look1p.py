import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
rv.GREY = 7
P = ["serpent", "pot", "saint", "base"]; HX = ["#141416", "#D4AF37", "#C86A30", "#4C2C21", "#B9B9B9", "#B9B9B9", "#B9B9B9", "#B9B9B9", "#20D0D0"]
Vs, Fs, Ls = [], [], []; off = 0; D = {}
for i, p in enumerate(P):
    z = np.load(f"part_{p}.npz"); D[p] = z; Vs.append(z["v"]); Fs.append(z["f"] + off); off += len(z["v"])
    Ls.append(np.where(z["cap"], 8, i))
V = np.vstack(Vs); F = np.vstack(Fs); L = np.concatenate(Ls)
lk = rv.Look(V, F, L, HX)
c = (V.min(0) + V.max(0)) / 2; half = 78
t = [rv.label(lk.shot(c, half, y, 0, 450, mode="lit", Hh=650)[0], f"all y{y}") for y in (0, 90, 180, 270)]
for p in ("saint", "serpent"):
    z = D[p]; k = rv.Look(z["v"], z["f"], np.where(z["cap"], 8, P.index(p)), HX)
    t += [rv.label(k.shot(c, half, y, el, 450, mode="lit", Hh=650)[0], f"{p} y{y} el{el} (cap cyan)") for y, el in ((0, 0), (180, 0), (90, 0), (0, 89))]
rv.grid(t, 4).save("look/parts.jpg")
