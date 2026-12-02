"""Quantise the couple using many ASSIGN tones mapped down to six PRINT colours.

At six slots, area-weighted clustering puts 54.77% of the surface in ONE warm
slot: cream sherwani, gold trim, skin and the garland together. That is the
documented failure where a large region swallows a small, salient one.

The fix is to separate the two jobs a palette hex does. Gathering is done with
TEN tones measured on the model, which is enough for skin to pull away from
gold (they are only ~dE 22 apart, so six tones cannot). Each of those ten is
then mapped to the nearest of six real filament colours. Faces still gather on
the model's own baked tone; what prints is the clean colour from the art.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf

ASSIGN = ["#580B0A","#EED7AD","#0F2064","#DDAD58","#E7CD99",
          "#C58956","#CB9649","#783B1F","#E5C17C","#2C1E1A"]
PRINT  = ["#6E1F18","#10326F","#C2924A","#E7D5B8","#C08A5A","#2B170E"]
NAMES  = ["maroon","blue","gold","cream","skin","hair"]

def to_lab(rgb):
    c=np.asarray(rgb,float)/255.0
    c=np.where(c>0.04045,((c+0.055)/1.055)**2.4,c/12.92)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    xyz=c@M.T/np.array([0.95047,1.0,1.08883])
    g=np.where(xyz>0.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*g[:,1]-16,500*(g[:,0]-g[:,1]),200*(g[:,1]-g[:,2])],1)
hx = lambda L:[[int(h[1+2*k:3+2*k],16) for k in range(3)] for h in L]

d=np.load("projects/wedding couple/work/mesh.npz")
v,f,vcol=d["v"],d["f"],d["vcol"]
p=v[f]; area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
fc=vcol[f].mean(1)

A=to_lab(np.array(hx(ASSIGN),float)); P=to_lab(np.array(hx(PRINT),float))
gather=((to_lab(fc)[:,None,:]-A[None])**2).sum(2).argmin(1)     # which model tone
route =((A[:,None,:]-P[None])**2).sum(2).argmin(1)              # tone -> filament
print("assign tone -> filament:")
for i,h in enumerate(ASSIGN):
    print("   %s -> %s %-7s  (%5.2f%% of surface)"
          % (h, PRINT[route[i]], NAMES[route[i]], 100*area[gather==i].sum()/area.sum()))
ci = route[gather].astype(np.int32)
print("\nprint colours:")
for i,h in enumerate(PRINT):
    print("   %s  %-7s %6.2f%% area" % (h, NAMES[i], 100*area[ci==i].sum()/area.sum()))
mesh3mf.write_colorgroup_3mf("projects/wedding couple/work/couple6.3mf", v, f, ci, PRINT)
print("-> work/couple6.3mf")
