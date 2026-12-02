"""Family 70th: the girl's hair strand along grandma's side (x -11..-3, z 32-76) was segmented as grandma and printed
red.  Dark, low-chroma texture (hair: L < 22, chroma < 22) inside grandma's piece below z 85 that touches the girl goes
back to the girl, labelled dark brown.  Same rule is now an anchor in segment_people.py."""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, "../../../scripts")
from colorspace import srgb_to_lab
import meshops
z = np.load("printable.npz"); V = z["v"]; F = z["f"].astype(np.int64)
t = np.asarray(srgb_to_lab(z["rgb"] / 255.0)); ch = np.hypot(t[:, 1], t[:, 2])
person = np.load("person.npy"); lab = np.load("labels.npy"); c = V[F].mean(1)
_, area = meshops.face_normals_areas(V, F)
hair = (person == 1) & (t[:, 0] < 22) & (ch < 22) & (c[:, 2] > 25) & (c[:, 2] < 85)
fa, fb, _ = meshops.face_adjacency(F, len(V))
e = hair[fa] & hair[fb]
n, cc = connected_components(coo_matrix((np.ones(e.sum()), (fa[e], fb[e])), shape=(len(F), len(F))), directed=False)
touch = np.zeros(n, bool)
touch[cc[fa[hair[fa] & (person[fb] == 3)]]] = True; touch[cc[fb[hair[fb] & (person[fa] == 3)]]] = True
mv = hair & touch[cc]
# close small grandma pockets left inside the moved strand
for _ in range(3):
    nb3 = np.zeros(len(F), int)
    np.add.at(nb3, fa, (person[fb] == 3) | mv[fb]); np.add.at(nb3, fb, (person[fa] == 3) | mv[fa])
    mv |= (person == 1) & (nb3 >= 2) & (t[:, 0] < 30) & (ch < 30) & (c[:, 2] > 25) & (c[:, 2] < 85)
print(f"girl's hair back from grandma: {mv.sum()} faces, {area[mv].sum():.1f} mm2")
person[mv] = 3; lab[mv] = 5
np.save("person.npy", person); np.save("labels.npy", lab)
