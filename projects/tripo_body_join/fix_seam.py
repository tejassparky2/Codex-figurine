"""Make the colour continuous across the neck cut.

Above the cut the colour is read from the bust's texture; below it the body's
own paint is kept verbatim. Where those two disagree the cut line shows as a
hard colour break -- which is what is circled on the groom's neck and the
bride's shoulder. The body's paint also carries maroon bleed onto his cream
collar that the texture does not have.

The bust's geometry reaches ~45 mm below the cut, so its texture is available
there too. Re-deriving the band just below the cut from that texture removes
the discontinuity and the inherited bleed in one step. Everything deeper than
BAND keeps the body's paint, so the garment below is untouched.
"""
from pathlib import Path
import sys, numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf, meshutil, colorspace
from cutfield import r as rfield

BAND, BLEND, SMOOTH = -14.0, -4.0, 6
TONES = ['#6C1111','#4C0B09','#580B0A','#C52620',
         '#2A2937','#0F2064',
         '#E9B230','#E0A62E',
         '#ECE3CA','#DFCFAA','#C8B286','#A0865A',
         '#C58643','#E3AA72','#975B20','#693910',
         '#251A10','#150C04','#42301F','#7E5A3E']
ROUTE = np.array([0,0,0,0, 1,1, 2,2, 3,3,3,3, 4,4,4,4, 5,5,5,5])

a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
ci = np.load(JOB/'painted_labels.npy').copy()
b = np.load(JOB/'conformed.npz'); sv, sc = b['tripo_v'], b['tripo_c']
c = v[f].mean(1); r = rfield(c)
area = meshutil.face_areas(v, f)

d, j = cKDTree(sv).query(c)
band = (r < 0) & (r > BAND) & (d < 3.0)          # only where the bust really covers it
print('seam band faces: %d  (%.1f mm2)' % (band.sum(), area[band].sum()), flush=True)

hx = lambda hs: np.array([[int(h[k:k+2],16) for k in (1,3,5)] for h in hs], float)
feat = colorspace.srgb_to_lab(sc[j][band])*[.5,1,1]
seed = colorspace.srgb_to_lab(hx(TONES))*[.5,1,1]
cost = np.stack([np.linalg.norm(feat[:,None]-seed[ROUTE==i][None], axis=2).min(1) for i in range(6)], 1)
new = cost.argmin(1).astype(np.int32)
old = ci[band]
print('  changed by re-derivation: %d of %d faces' % (int((new != old).sum()), band.sum()), flush=True)
lab, cnt = np.unique(old[new != old], return_counts=True)
names = ['red','blue','gold','cream','skin','dark']
for L, n in zip(lab, cnt): print('     was %-5s : %5d faces' % (names[L], n), flush=True)
ci[band] = new

# majority smoothing confined to the band, so the re-derived patch knits into
# both neighbours instead of swapping one hard edge for two
idx = np.flatnonzero(band)
E = np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), axis=1)
o = np.lexsort((E[:,1], E[:,0])); Es = E[o]; own = np.tile(np.arange(len(f)),3)[o]
same = np.all(Es[1:] == Es[:-1], axis=1)
A = np.concatenate([own[:-1][same], own[1:][same]])
B = np.concatenate([own[1:][same], own[:-1][same]])
soft = band & (r < BLEND + 2) & (r > BAND)
for _ in range(SMOOTH):
    cnt6 = np.zeros((len(f), 6)); np.add.at(cnt6, (A, ci[B]), area[B])
    maj = cnt6.argmax(1)
    ci = np.where(soft, maj, ci).astype(np.int32)
print('  smoothed %d faces in the blend sub-band' % int(soft.sum()), flush=True)

np.save(JOB/'painted_labels.npy', ci)
pal = ['#931D1B','#123C9C','#D8A13B','#F0DCBC','#E9AC70','#211913']
vv = v.copy(); vv[:,0] = -vv[:,0]; ff = f[:, [0,2,1]]
vv[:,:2] -= (vv[:,:2].min(0)+vv[:,:2].max(0))/2; vv[:,2] -= vv[:,2].min()
rep = meshutil.topology_report(vv, ff); assert rep['body_count'] == 1 and rep['open_edges'] == 0, rep
dst = JOB/'output/couple_tripo_final_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dst, vv, ff, ci, pal, name='Tripo heads joined, seam reconciled, 150mm')
mesh3mf.write_obj_mtl(dst.with_suffix('.obj'), vv, ff, ci, pal)
ar = meshutil.face_areas(vv, ff)
print(rep)
for i, h in enumerate(pal): print('  %s %5.2f%%' % (h, 100*ar[ci==i].sum()/ar.sum()))
