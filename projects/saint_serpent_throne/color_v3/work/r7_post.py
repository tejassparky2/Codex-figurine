"""r7 post-split label steps on the saint and part 1 (the r7 decisions, scripted):
 1 saint: brown left on the saint (seat rim faces next to the drape, 114 mm2) -> nearest saint colour (orange/red)
 2 saint: stray coil black outside the loops (z < 108, not z 44-68): HIDDEN or back/top-only -> nearest saint colour;
   front-visible ones behind the shoulders (z > 75, 4.1 mm2 in the gap between shoulder and hood) -> nearest colour
 3 part 1: skin/red slivers (12 mm2, 3 mm2 front-visible, along the joint) -> nearest part-1 colour
usage: r7_post.py SAINT_IN PART1_IN SAINT_OUT PART1_OUT   (needs r7_vis.py run on the inputs first for the seen arrays)"""
import sys, json, subprocess
import numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
si, pi, so, po = sys.argv[1:5]; rep = {}
def nearest(L, c, tgt, src):
    if tgt.any() and src.any(): L[tgt] = L[src][cKDTree(c[src]).query(c[tgt], workers=-1)[1]]
z = dict(np.load(si)); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); cap = z["cap"].astype(bool); c = V[F].mean(1); a = meshops.face_areas(V, F)
b = (L == pal.BROWN) & ~cap; nearest(L, c, b, ~cap & ~np.isin(L, [pal.BROWN, pal.BLACK])); L[cap & (L == pal.BROWN)] = pal.ORANGE
rep["saint_brown_relabelled_mm2"] = round(float(a[b].sum()), 1)
fr = np.load("r7_seen_front.npy")
blk = (L == pal.BLACK) & ~cap; loops = blk & (c[:, 2] > 44) & (c[:, 2] < 68); stray = blk & (c[:, 2] < 108) & ~loops
hid = stray & (fr == 0); sh = stray & (fr > 0) & (c[:, 2] > 75)
nearest(L, c, hid | sh, ~cap & (L != pal.BLACK))
rep["saint_stray_black_hidden_relabelled_mm2"] = round(float(a[hid].sum()), 2); rep["saint_stray_black_front_visible_shoulder_gap_relabelled_mm2"] = round(float(a[sh].sum()), 2)
rep["saint_stray_black_kept_mm2"] = round(float(a[stray & ~hid & ~sh].sum()), 2)
z["l"] = L.astype(np.int8); np.savez(so, **z)
z = dict(np.load(pi)); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); cap = z["cap"].astype(bool); c = V[F].mean(1); a = meshops.face_areas(V, F)
f1 = np.load("r7_seen_front_p1.npy"); sl = np.isin(L, [pal.SKIN, pal.RED]) & ~cap
KEEPVIS = "--keep-visible" in sys.argv          # r8: visible skin/red on part 1 keep their colour (front look)
if KEEPVIS: sl = sl & ~((L == pal.RED) & (f1 > 0) & (c[:, 2] < 30))   # r8: keep only the front-visible red robe hem that moved with the seat rim
rep["part1_skin_red_relabelled_mm2"] = round(float(a[sl].sum()), 2); rep["part1_skin_red_front_visible_mm2"] = round(float(a[sl & (f1 > 0)].sum()), 2)
rep["part1_skin_red_kept_mm2"] = round(float(a[np.isin(L, [pal.SKIN, pal.RED]) & ~cap & ~sl].sum()), 2)
nearest(L, c, sl, ~cap & ~np.isin(L, [pal.SKIN, pal.RED])); L[cap & np.isin(L, [pal.SKIN, pal.RED])] = pal.BLACK
z["l"] = L.astype(np.int8); np.savez(po, **z)
print(json.dumps(rep)); json.dump(rep, open("r7_post.json", "w"), indent=1)
