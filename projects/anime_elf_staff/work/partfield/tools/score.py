"""Per colour label: best single-cluster IoU and IoU of the union of clusters whose majority is that label."""
import sys, glob, time, numpy as np
sys.path.insert(0, r"C:/Users/tejas/tools/partfield")
from run_part_clustering import construct_face_adjacency_matrix_naive, hierarchical_clustering_labels
from sklearn.cluster import AgglomerativeClustering
O = r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/partfield"
d = np.load(O + "/data_dec.npz"); f = d["f"]; lab = d["l"]
X = np.load(glob.glob(O + "/exp_results/partfield_features/elf/part_feat_*.npy")[0]).astype(np.float32)
X /= np.linalg.norm(X, axis=1, keepdims=True)
cl = AgglomerativeClustering(connectivity=construct_face_adjacency_matrix_naive(f), n_clusters=1).fit(X)
H = hierarchical_clustering_labels(cl.children_, len(X), max_cluster=150)
C = dict(np.load(O + "/clusters.npz"))
for k in (80, 150): _, C["agglo%d" % k] = np.unique(np.array(H[150 - k]), return_inverse=True)
np.savez(O + "/clusters.npz", **C)
names = {0: "skin", 1: "black", 2: "white", 3: "gold", 5: "gem"}
print("%-9s " % "" + " ".join("%-17s" % n for n in names.values()) + "  (best1 / majority-union IoU)")
for key in ["agglo10", "agglo20", "agglo40", "agglo80", "agglo150", "kmeans40"]:
    c = C[key]; n = c.max() + 1; maj = np.array([np.bincount(lab[c == i], minlength=6).argmax() for i in range(n)])
    row = []
    for L in names:
        m = lab == L; best = max(((c == i) & m).sum() / ((c == i) | m).sum() for i in range(n))
        u = maj[c] == L; row.append("%.2f / %.2f" % (best, (u & m).sum() / max((u | m).sum(), 1)))
    print("%-9s " % key + " ".join("%-17s" % r for r in row))
