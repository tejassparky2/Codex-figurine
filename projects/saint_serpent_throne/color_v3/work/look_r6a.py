"""r6 geometry look: union of the r5 saint + serpent, coloured by part; conflict faces (saint outer surface behind the
serpent's front-most outer surface along +y) magenta, serpent outer surface in front of the saint's rear cyan."""
import sys, numpy as np
sys.path.insert(0, "tools"); import rv, pal
a, b = np.load("r5_saint.npz"), np.load("r5_serpent.npz")
ca = a["v"][a["f"]].mean(1); cb = b["v"][b["f"]].mean(1); oa = ~a["cap"].astype(bool); ob = ~b["cap"].astype(bool)
G = 0.5
def key(c): return np.floor(c[:, 0] / G).astype(int) + 300, np.floor(c[:, 2] / G).astype(int)
SB = np.full((600, 400), 1e9); i, j = key(cb[ob]); np.minimum.at(SB, (i, j), cb[ob, 1])
SA = np.full((600, 400), -1e9); i, j = key(ca[oa]); np.maximum.at(SA, (i, j), ca[oa, 1])
ia, ja = key(ca); ib, jb = key(cb)
ma = oa & (ca[:, 1] > SB[ia, ja] + 0.3); mb = ob & (cb[:, 1] < SA[ib, jb] - 0.3)
La = np.where(ma, 9, np.where(a["cap"], 7, 1)); Lb = np.where(mb, 10, np.where(b["cap"], 7, 4))
V = np.vstack([a["v"], b["v"]]); F = np.vstack([a["f"], b["f"] + len(a["v"])]); L = np.concatenate([La, Lb])
lk = rv.Look(V, F, L, pal.PREVIEW_HEX)
c = (V.min(0) + V.max(0)) / 2; h = 76
t = [rv.label(lk.shot(c, h, y, el, 420, mode="lit", Hh=600)[0], f"y{y} el{el}") for y, el in ((0, 0), (35, 0), (-35, 0), (90, 0), (270, 0), (0, 89), (60, 20), (-60, 20))]
hc = np.array([40, 0, 55.0]); t += [rv.label(lk.shot(hc, 22, y, el, 420, mode="lit")[0], f"R hip y{y} el{el}") for y, el in ((0, 0), (60, 0), (90, 0), (0, 89))]
hc = np.array([-40, 0, 55.0]); t += [rv.label(lk.shot(hc, 22, y, el, 420, mode="lit")[0], f"L hip y{y} el{el}") for y, el in ((0, 0), (-60, 0), (270, 0), (0, 89))]
rv.grid(t, 4).save("look/r6_geom.jpg", quality=85)
print("conflict saint mm2 faces", int(ma.sum()), "serpent", int(mb.sum()))
