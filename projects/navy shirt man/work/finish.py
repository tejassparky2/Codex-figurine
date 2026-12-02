"""Split the merged dark slot into hair and shirt, then write the print file.

Hair (#40403E) and the navy shirt (#2C3956) are only dE 21 apart -- inside the
range that bleeds -- so they quantise into one slot and no palette separates
them. Connectivity does not either: they touch at the nape, so the dark slot is
one island spanning z 45.9..120.

What DOES separate them is blue chroma, measured on the model: the shirt sits at
b* ~ -22 and the hair at b* ~ +0.5, with a clean transition across z 97..105.
Splitting on b* keeps sideburns and the hair at the nape with the hair instead
of shearing them off at a plane. The height term is only a guard, so a dark
shadow low on the garment cannot be called hair.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf

PRINT = ["#1A1A1A", "#2C3956", "#6D8DB0", "#C29155", "#D8D4CF"]
NAMES = ["hair", "shirt", "jeans", "skin", "shoes+watch"]
B_STAR, Z_GUARD = -11.0, 95.0

def to_lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055)/1.055)**2.4, c/12.92)
    M = np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    g = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787*xyz + 16/116)
    return np.stack([116*g[:,1]-16, 500*(g[:,0]-g[:,1]), 200*(g[:,1]-g[:,2])], 1)

d = np.load("projects/navy shirt man/work/mesh.npz")
v, f, ci, vcol = d["v"], d["f"], d["ci"], d["vcol"]
p = v[f]; cen = p.mean(1)
area = np.linalg.norm(np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0]), axis=1)/2
lab = to_lab(vcol[f].mean(1))

out = np.empty(len(f), np.int32)
out[ci == 0] = 1                                    # dark -> shirt
hair = (ci == 0) & (lab[:,2] > B_STAR) & (cen[:,2] > Z_GUARD)
out[hair] = 0                                       # neutral + high -> hair
out[ci == 1] = 3                                    # #734E29 shadow -> skin
out[ci == 2] = 2
out[ci == 3] = 3
out[ci == 4] = 4
print("hair taken from the dark slot: %.1f mm2, z %.1f..%.1f mm"
      % (area[hair].sum(), cen[hair,2].min(), cen[hair,2].max()))
for i, h in enumerate(PRINT):
    print("   %s  %-12s %6.2f%% area" % (h, NAMES[i], 100*area[out == i].sum()/area.sum()))
mesh3mf.write_colorgroup_3mf("projects/navy shirt man/work/nsm_print.3mf", v, f, out, PRINT)
print("-> work/nsm_print.3mf")
