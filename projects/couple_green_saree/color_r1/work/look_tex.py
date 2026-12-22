import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv
from scipy.cluster.vq import kmeans2
z = np.load("projects/couple_green_saree/color_r1/work/nm.npz"); V = z["v"]; F = z["f"]
rgb = np.load("projects/couple_green_saree/color_r1/work/nm_rgb.npy").astype(float)
P = np.load("projects/couple_green_saree/color_r1/work/nm_person.npy")
keep = P == 1
print(V.shape, F.shape, rgb.shape)
np.random.seed(0)
sub = rgb[keep][::20]
cb, _ = kmeans2(sub, 30, minit="++", seed=0)
lab = np.argmin(((rgb[keep][:, None, :] - cb[None]) ** 2).sum(-1), 1)
hexes = ["#%02x%02x%02x" % tuple(np.clip(c, 0, 255).astype(int)) for c in cb]
lk = rv.Look(V, F[keep], lab, hexes)
p = tuple(float(a) for a in sys.argv[1].split(",")); half = float(sys.argv[2])
tiles = []
for y, e in [tuple(map(float, s.split("/"))) for s in sys.argv[3].split(",")]:
    tiles.append(rv.label(lk.shot(p, half, y, e, 600, mode="flat")[0], f"tex y{y:.0f} e{e:.0f}"))
rv.grid(tiles, 4).save(sys.argv[4])
