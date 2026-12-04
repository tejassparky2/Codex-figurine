"""Couple r5: the brows are joined to the hair through black paint (r4g), so s1's hair mask ('frm' = keep, black
components > 150 mm2) swallowed them and brow_trace found no seed. Faces in a brow box above each eye (eye frame,
scaled mm; box sized from base/dbg_brow_win.png so the bride's hairline arc stays outside) are taken out of keep.
usage: brow_unkeep.py in.npz out.npz"""
import json, sys, numpy as np, geo
BOX = {"bride": (3.8, 3.0, 7.5), "groom": (5.5, 3.0, 8.0)}     # |a| max, b min, b max
z = dict(np.load(sys.argv[1])); V = z["v"]; F = z["f"].astype(np.int64); per = geo.person_of(z["parent"])
fr = json.load(open("eye_frames.json")); cen = V[F].mean(1); keep = z["frm"].copy(); n0 = keep.sum()
for nm, _ in geo.EYES:
    p = geo.NAMES.index(nm[:-2]); e = fr[nm]; am, b0, b1 = BOX[nm[:-2]]
    d = cen - np.array(e["c"]); a = d @ np.array(e["r"]); b = d @ np.array(e["u"]); h = d @ np.array(e["n"])
    m = (per == p) & (np.abs(a) < am) & (b > b0) & (b < b1) & (h > -3)
    keep[m] = False
z["frm"] = keep; np.savez(sys.argv[2], **z); print("keep faces %d -> %d" % (n0, keep.sum()))
