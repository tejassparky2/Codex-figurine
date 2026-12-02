"""Blank the eyes and emit the two honest 4-colour reductions.

At four filaments, white must pair with the shoes (they are white already) and
skin cannot merge with anything, so hair/shirt/jeans must lose one distinction.
Only two reductions are defensible:

  A  hair + shirt share a dark navy, jeans stay light blue
  B  shirt + jeans share a mid blue, hair stays black

A is the recommendation: hair and shirt are far apart on the figure, so sharing
a tone reads as a dark-haired man in a dark shirt. B merges the two LARGEST
adjacent regions (32.78% + 35.22% = 68% of the surface) into one colour, which
flattens the whole outfit into a jumpsuit.

Eyes are blanked by growing from the eye-white faces through the dark pupil and
stopping at the skin of the lids -- the two eyes come out as isolated islands of
4.21 and 4.08 mm2, so nothing leaks into the hair or the eyebrows, which stay
dark.
"""
import sys, numpy as np, scipy.sparse as sp
sys.path.insert(0, "scripts")
import mesh3mf

def to_lab(rgb):
    c = np.asarray(rgb, float)/255.0
    c = np.where(c > 0.04045, ((c+0.055)/1.055)**2.4, c/12.92)
    M = np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    xyz = c @ M.T / np.array([0.95047,1.0,1.08883])
    g = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787*xyz+16/116)
    return np.stack([116*g[:,1]-16, 500*(g[:,0]-g[:,1]), 200*(g[:,1]-g[:,2])], 1)

d = np.load("projects/navy shirt man/work/mesh.npz")
v, f, ci, vcol = d["v"], d["f"], d["ci"], d["vcol"]
p = v[f]; cen = p.mean(1)
area = np.linalg.norm(np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0]), axis=1)/2
lab = to_lab(vcol[f].mean(1))
n = len(f)

a_=np.sort(f[:,[0,1]],1); b_=np.sort(f[:,[1,2]],1); c_=np.sort(f[:,[2,0]],1)
E=np.vstack([a_,b_,c_]); fid=np.tile(np.arange(n),3)
o=np.lexsort((E[:,1],E[:,0])); E,fid=E[o],fid[o]
s=np.all(E[1:]==E[:-1],axis=1); i_,j_=fid[:-1][s],fid[1:][s]
A=sp.csr_matrix((np.ones(len(i_)*2),(np.concatenate([i_,j_]),np.concatenate([j_,i_]))),shape=(n,n)).tocsr()

# ---- eyes ------------------------------------------------------------------
head = cen[:,2] > 100
pool = head & ((ci==4) | (ci==0) | (ci==1))
idx = np.flatnonzero(pool)
nb, cl = sp.csgraph.connected_components(A[idx][:,idx], directed=False)
seed = set(cl[np.isin(idx, np.flatnonzero(head & (ci==4)))].tolist())
eye = np.zeros(n, bool)
for k in seed:
    m = idx[cl == k]
    if area[m].sum() < 50:            # guard: a big island would be hair
        eye[m] = True
print("blank eyes: %d faces, %.2f mm2, z %.1f..%.1f mm"
      % (eye.sum(), area[eye].sum(), cen[eye,2].min(), cen[eye,2].max()))

# ---- base regions ----------------------------------------------------------
hair  = (ci==0) & (lab[:,2] > -11.0) & (cen[:,2] > 95.0)
shirt = (ci==0) & ~hair
jeans = ci==2
skin  = (ci==1) | (ci==3)
white = ci==4

VARIANTS = {
 "A": (["#1F2338","#6D8DB0","#C29155","#D8D4CF"],
       ["hair+shirt","jeans","skin","shoes+eyes"],
       [hair|shirt, jeans, skin, white]),
 "B": (["#1A1A1A","#4C6383","#C29155","#D8D4CF"],
       ["hair","shirt+jeans","skin","shoes+eyes"],
       [hair, shirt|jeans, skin, white]),
}
for tag,(pal,names,masks) in VARIANTS.items():
    out = np.zeros(n, np.int32)
    for i,m in enumerate(masks):
        out[m] = i
    out[eye] = 3                       # blank eyes -> the white slot
    print("\nvariant %s" % tag)
    for i,h in enumerate(pal):
        print("   %s  %-12s %6.2f%% area" % (h, names[i], 100*area[out==i].sum()/area.sum()))
    mesh3mf.write_colorgroup_3mf("projects/navy shirt man/work/nsm_4col_%s.3mf"%tag, v, f, out, pal)
