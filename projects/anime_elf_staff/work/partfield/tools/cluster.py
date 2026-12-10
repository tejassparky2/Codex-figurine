"""Cluster PartField per-face features of the decimated elf (agglomerative over face adjacency, as the repo's
run_part_clustering.py --use_agglo True --option 0) + KMeans for comparison.  Writes clusters.npz (k -> labels)
and prints colour-label purity per k (proxy: how often a cluster stays inside one of our colour labels)."""
import sys, time, glob, numpy as np
sys.path.insert(0, r"C:/Users/tejas/tools/partfield")
from run_part_clustering import construct_face_adjacency_matrix_naive, hierarchical_clustering_labels
from sklearn.cluster import AgglomerativeClustering, KMeans
O = r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/partfield"
KS = [10, 20, 40]
d = np.load(O + "/data_dec.npz"); f = d["f"]; lab = d["l"]
fe = sorted(glob.glob(O + "/exp_results/partfield_features/elf/part_feat_elf_a5_0*.npy"))[0]
X = np.load(fe).astype(np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
print("features", X.shape, fe)
out = {}
t = time.time()
A = construct_face_adjacency_matrix_naive(f)
cl = AgglomerativeClustering(connectivity=A, n_clusters=1).fit(X)
H = hierarchical_clustering_labels(cl.children_, len(X), max_cluster=max(KS))   # H[i] has max(KS)-i clusters
print("AGGLO_S %.1f" % (time.time() - t))
for k in KS:
    _, out["agglo%d" % k] = np.unique(np.array(H[max(KS) - k]), return_inverse=True)
t = time.time()
for k in KS:
    out["kmeans%d" % k] = KMeans(n_clusters=k, random_state=0, n_init=1).fit(X).labels_
print("KMEANS_S %.1f" % (time.time() - t))
np.savez(O + "/clusters.npz", **out)
for name, c in out.items():
    n = c.max() + 1; pur = 0
    for i in range(n):
        pur += np.bincount(lab[c == i], minlength=6).max()
    print("%-9s clusters %2d  label purity %.3f" % (name, n, pur / len(c)))
