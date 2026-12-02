"""Give back the lash, brow and beard lines that despeckling absorbed.

`clean_regions --min-area 4.0` cleared 6,902 speckle islands, but eyelashes on
a closed eye are a thin dark LINE only a few mm2 in area, so the same rule gave
them to the surrounding skin. Area alone cannot tell a lash from a speck.

Lightness can. Of the 30.90 mm2 of dark features absorbed into skin on the two
heads, the texture underneath splits cleanly at L* 40:

    L*  0-40   17.78 mm2   #2D1C0E .. #724B2D   lash / brow / beard
    L* 40-50   13.08 mm2   #915B39              face shadow, correctly skin

So only the genuinely dark ones come back, and they come back as hair rather
than as their original slot, because a lash is hair -- some had quantised to
maroon off the turban's bleed.
"""
import sys, numpy as np
sys.path.insert(0, "scripts")
import mesh3mf
from mesh3mf import read_3mf

CUT = 40.0
a = read_3mf("projects/wedding couple/work/couple6_s.3mf")
b = read_3mf("projects/wedding couple/models/wedding_couple_6col.3mf")
v = np.asarray(b.mesh.vertices, float); f = np.asarray(b.mesh.triangles, int)
ca = np.asarray(a.mesh.face_color_index).astype(np.int32)
ci = np.asarray(b.mesh.face_color_index).astype(np.int32).copy()
pal = [h[:7].upper() for h in b.colorgroup]
HAIR = pal.index("#2B170E"); SKIN = pal.index("#C08A5A"); MAROON = pal.index("#6E1F18")

vcol = np.load("projects/wedding couple/work/mesh.npz")["vcol"]
p = v[f]; cen = p.mean(1)
area = np.linalg.norm(np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0]), axis=1)/2
fc = vcol[f].mean(1)
c = fc/255.0
c = np.where(c > 0.04045, ((c+0.055)/1.055)**2.4, c/12.92)
Y = c @ np.array([0.2126, 0.7152, 0.0722])
L = 116*np.where(Y > 0.008856, np.cbrt(Y), 7.787*Y + 16/116) - 16

back = (cen[:,2] > 104) & (ci == SKIN) & ((ca == HAIR) | (ca == MAROON)) & (L < CUT)
ci[back] = HAIR
print("restored %d faces, %.2f mm2 of lash/brow/beard line" % (back.sum(), area[back].sum()))
for i, h in enumerate(pal):
    print("   %s  %6.2f%% area" % (h, 100*area[ci == i].sum()/area.sum()))
mesh3mf.write_colorgroup_3mf("projects/wedding couple/models/wedding_couple_6col.3mf",
                             v, f, ci, b.colorgroup)
print("-> models/wedding_couple_6col.3mf")
