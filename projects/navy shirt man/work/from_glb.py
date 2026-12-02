"""Build a printable coloured 3MF from Tripo's textured GLB alone.

The documented path spends a second Tripo call (convert_model) to get repaired
geometry, because the GLB is normally "many shells, thousands of open edges".
Measured on THIS model that is simply not true: welding the GLB by vertex
position gives 0 open edges, 1 body, 131 non-manifold edges -- the same sliver
count Tripo's own repaired output carries. So the geometry is taken from the
GLB and the conversion is not bought.

It also sidesteps the nearest-vertex colour fusion entirely. Fusion exists to
carry colour from the GLB onto a SEPARATE mesh; here the colour and the
geometry are the same mesh, so every face already knows its own colour and
nothing has to be matched across two coordinate frames.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf
from glbread import load_colored

GLB    = "projects/navy shirt man/models/navy_shirt_man_textured.glb"
OUT    = "projects/navy shirt man/work/nsm_quant.3mf"
HEIGHT = 120.0
ASSIGN = ["#1F2338", "#734E29", "#7491B2", "#BD8642", "#CBC7C3"]

def to_lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805],
                  [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    g = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * g[:, 1] - 16,
                     500 * (g[:, 0] - g[:, 1]),
                     200 * (g[:, 1] - g[:, 2])], 1)

v, f, col = load_colored(GLB)[:3]
v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
if col.max() <= 1.001:
    col = col * 255.0
print("GLB: %d verts, %d faces" % (len(v), len(f)))

# --- weld by position, averaging the colour of merged vertices --------------
key = np.round(v, 6)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
nv = len(uniq)
acc = np.zeros((nv, 3)); cnt = np.zeros(nv)
np.add.at(acc, inv, col); np.add.at(cnt, inv, 1.0)
vcol = acc / cnt[:, None]
vw = uniq
fw = inv[f]
fw = fw[(fw[:, 0] != fw[:, 1]) & (fw[:, 1] != fw[:, 2]) & (fw[:, 0] != fw[:, 2])]
print("welded: %d verts, %d faces (%d degenerate dropped)" % (nv, len(fw), len(f) - len(fw)))

# --- orient upright and scale to height -------------------------------------
e = vw.max(0) - vw.min(0)
up = int(np.argmax(e))
if up != 2:                      # bring the tall axis to Z with a ROTATION
    order = [i for i in range(3) if i != up] + [up]
    M = np.zeros((3, 3))
    for i, j in enumerate(order):
        M[i, j] = 1.0
    if np.linalg.det(M) < 0:
        M[0] *= -1.0             # keep det +1: a swap alone would mirror him
    vw = vw @ M.T
vw -= vw.min(0)
vw *= HEIGHT / vw[:, 2].max()
print("oriented+scaled: %.2f x %.2f x %.2f mm" % tuple(vw.max(0)))

# --- quantise face colours to the assign palette in Lab ---------------------
pal = np.array([[int(h[1 + 2 * k:3 + 2 * k], 16) for k in range(3)] for h in ASSIGN], float)
pal_lab = to_lab(pal)
fcol = vcol[fw].mean(1)
d = ((to_lab(fcol)[:, None, :] - pal_lab[None, :, :]) ** 2).sum(2)
ci = d.argmin(1).astype(np.int32)

p = vw[fw]; area = np.linalg.norm(np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0]), axis=1) / 2
for i, h in enumerate(ASSIGN):
    print("   %s  %6.2f%% area" % (h, 100 * area[ci == i].sum() / area.sum()))

np.savez_compressed("projects/navy shirt man/work/mesh.npz", v=vw, f=fw, ci=ci, vcol=vcol)
mesh3mf.write_colorgroup_3mf(OUT, vw, fw, ci, ASSIGN)
print("-> " + OUT)
