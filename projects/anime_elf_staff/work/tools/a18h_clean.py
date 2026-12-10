"""A18h: leftovers. (1) red (label 5) left in the upper-fist staff SOCKET (all figure red sits there: 2 patches, 43.7 mm2, centre
(-12.4,-9.1,90.8); Tripo paint, A2c relabelled the same to skin) -> the label of its
longest-border neighbour. (2) colour_cleanup.py rule 4 'specks': every patch < 0.5 mm2 takes its longest-border neighbour label;
patches touching the eye protect boxes (r < 8.5 mm round each iris) are left alone. Two passes. Eye-box diff reported.
python tools/a18h_clean.py IN OUT"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
RED, MM2, SOCK = 5, 0.5, 8.5
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64).copy(); lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
rel = V[F].mean(1) - o; A_, B_, H_ = rel @ eu, rel @ ev, rel @ en
eyebox = np.zeros(len(F), bool)
for e in EJ.values(): eyebox |= (np.hypot(A_ - e["iris_c_ab"][0], B_ - e["iris_c_ab"][1]) < SOCK) & (H_ > -6)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3); el = np.linalg.norm(V[Ed[:, 0]] - V[Ed[:, 1]], axis=1); Ed.sort(1)
key = Ed[:, 0] * len(V) + Ed[:, 1]; oo = np.argsort(key, kind="stable"); k_ = key[oo]; f_ = fi[oo]; sm = k_[1:] == k_[:-1]
a_, b_, L_ = f_[:-1][sm], f_[1:][sm], el[oo][:-1][sm]
def comps(lb):
    same = lb[a_] == lb[b_]
    return connected_components(coo_matrix((np.ones(same.sum()), (a_[same], b_[same])), shape=(len(F), len(F))), directed=False)[1]
def relabel(lb, sel_comp, cl):
    """each selected component -> label with the longest shared border"""
    x = np.r_[a_, b_]; y = np.r_[b_, a_]; ll = np.r_[L_, L_]; q = sel_comp[cl[x]] & (cl[x] != cl[y])
    cx, ly, w = cl[x[q]], lb[y[q]], ll[q]; NL = int(lb.max()) + 1
    acc = coo_matrix((w, (cx, ly)), shape=(cl.max() + 1, NL)).tocsr(); best = np.asarray(acc.argmax(1)).ravel(); has = np.asarray(acc.sum(1)).ravel() > 0
    m = sel_comp[cl] & has[cl]; new = lb.copy(); new[m] = best[cl[m]]; return new, int(sel_comp[has].sum())
INFO = {}
cl = comps(lb); nC = cl.max() + 1
red_sock = np.zeros(nC, bool); SC = np.array([-12.4, -9.1, 90.8]); red_sock[np.unique(cl[(lb == RED) & (np.linalg.norm(V[F].mean(1) - SC, axis=1) < 8)])] = True
INFO["red_left_elsewhere_faces"] = int(((lb == RED) & ~red_sock[cl]).sum())
INFO["socket_red_mm2"] = round(float(ar[red_sock[cl]].sum()), 4); INFO["socket_red_faces_by_label_before"] = {int(k): int(v) for k, v in zip(*np.unique(lb[red_sock[cl]], return_counts=True))}
lb, n = relabel(lb, red_sock, cl); INFO["socket_red_patches"] = n
INFO["socket_red_new_labels"] = {int(k): int(v) for k, v in zip(*np.unique(lb[red_sock[cl]], return_counts=True))}
for p in range(2):
    cl = comps(lb); nC = cl.max() + 1; car = np.bincount(cl, ar, minlength=nC)
    touch = np.zeros(nC, bool); touch[np.unique(cl[eyebox])] = True
    small = (car < MM2) & ~touch
    INFO[f"pass{p}_specks"] = int(small.sum()); INFO[f"pass{p}_specks_mm2"] = round(float(car[small].sum()), 4)
    INFO[f"pass{p}_by_label"] = {int(k): int(v) for k, v in zip(*np.unique(lb[np.isin(cl, np.where(small)[0])], return_counts=True))}
    if not small.any(): break
    lb, _ = relabel(lb, small, cl)
ch = lb != lb0
INFO["changed_mm2"] = round(float(ar[ch].sum()), 4)
INFO["DIFF_eyebox_non_red"] = int((ch & eyebox & (lb0 != RED)).sum()); INFO["DIFF_eyebox_red"] = int((ch & eyebox & (lb0 == RED)).sum())
print(INFO, flush=True); z["l"] = lb.astype(np.asarray(z["l"]).dtype); np.savez(sys.argv[2], **z); json.dump(INFO, open("a18h_clean.json", "w"), indent=1)
