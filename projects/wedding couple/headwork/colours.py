import sys, numpy as np
sys.path.insert(0,"scripts")
from colorspace import srgb_to_lab

d = np.load("projects/wedding couple/headwork/mesh_up.npz")
v, f, col = d["v"], d["f"], d["col"]
tri = v[f]
area = 0.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]), axis=1)
fc  = col[f].mean(1)
lab = srgb_to_lab(fc)

rng = np.random.default_rng(7)
K = 10
C = lab[rng.choice(len(lab), K, replace=False, p=area/area.sum())].copy()
for _ in range(60):
    g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in range(K):
        m = g == k
        if m.any(): C[k] = (lab[m]*area[m,None]).sum(0)/area[m].sum()
g = ((lab[:,None,:]-C[None])**2).sum(2).argmin(1)

rgb = np.zeros((K,3))
for k in range(K):
    m = g == k
    rgb[k] = (fc[m]*area[m,None]).sum(0)/area[m].sum()

print("area-weighted tone clusters:")
order = sorted(range(K), key=lambda k: -area[g==k].sum())
for k in order:
    print("  #%02X%02X%02X  L %6.1f  a %6.1f  b %6.1f   %5.1f%%"
          % (int(rgb[k,0]),int(rgb[k,1]),int(rgb[k,2]), C[k,0],C[k,1],C[k,2],
             100*area[g==k].sum()/area.sum()))

print("\npairwise dE (<22 bleeds, 22-35 tight, >35 fine):")
D = np.sqrt(((C[:,None,:]-C[None])**2).sum(2))
bad = sorted((D[i,j], i, j) for i in range(K) for j in range(i+1,K) if D[i,j] < 35)
for dd,i,j in bad:
    print("   %5.1f  #%02X%02X%02X vs #%02X%02X%02X"
          % (dd, int(rgb[i,0]),int(rgb[i,1]),int(rgb[i,2]),
                 int(rgb[j,0]),int(rgb[j,1]),int(rgb[j,2])))
if not bad: print("   none under 35")
