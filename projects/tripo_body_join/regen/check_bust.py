"""Free pre-check on a freshly generated bust, before anything is built on it."""
import sys, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf
from glbread import load_colored
from colorspace import srgb_to_lab

src = Path(sys.argv[1]); out = src.parent
v, f, col = load_colored(src)[:3]
v = np.asarray(v, float); f = np.asarray(f, int); col = np.asarray(col, float)
if col.max() <= 1.001: col *= 255.0
print('as stored: %d verts  %d faces' % (len(v), len(f)))

for nd in (5, 4, 3):
    key = np.round(v, nd)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    ff = inv[f]; ff = ff[(ff[:,0]!=ff[:,1])&(ff[:,1]!=ff[:,2])&(ff[:,0]!=ff[:,2])]
    E = np.sort(np.vstack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]), axis=1)
    _, cnt = np.unique(E, axis=0, return_counts=True)
    ob, nm = int((cnt==1).sum()), int((cnt>2).sum())
    print('  weld@%d: %d verts  %d faces  open %d  non-manifold %d' % (nd, len(u), len(ff), ob, nm))
    if ob == 0 and nm == 0:
        n = np.bincount(inv, minlength=len(u)).astype(float)
        acc = np.zeros((len(u),3)); np.add.at(acc, inv, col); vc = acc/n[:,None]
        pacc = np.zeros((len(u),3)); np.add.at(pacc, inv, v); vv = pacc/n[:,None]
        break
else:
    print('  WOULD NOT WELD CLOSED'); vv, ff, vc = v, f, col

ext = np.ptp(vv, axis=0)
print('bbox %.3f x %.3f x %.3f   aspect W/H %.3f (crop was 0.957)' % (*ext, ext[0]/ext[1]))

# orient Y-up -> Z-up, scale to 150 mm, write clay + texture previews
R = np.array([[1,0,0],[0,0,-1],[0,1,0]], float)
w = vv @ R.T; w -= w.mean(0); w *= 150.0/np.ptp(w[:,2]); w -= w.min(0)
print('at 150 mm: %.1f x %.1f x %.1f mm' % tuple(np.ptp(w, axis=0)))
mesh3mf.write_colorgroup_3mf(out/'clay.3mf', w, ff, np.zeros(len(ff),np.int32), ['#C8C8C8'])
fc = vc[ff].mean(1)
q = np.clip(np.round(fc/8.0),0,31).astype(np.int32)
code = q[:,0]*1024+q[:,1]*32+q[:,2]
uq, idx = np.unique(code, return_inverse=True)
cn = np.bincount(idx, minlength=len(uq))
cen = np.stack([np.bincount(idx, weights=fc[:,c], minlength=len(uq))/cn for c in range(3)], 1)
mesh3mf.write_colorgroup_3mf(out/'tex.3mf', w, ff, idx.astype(np.int32),
    ['#%02X%02X%02X' % tuple(int(round(x)) for x in c) for c in cen])
np.savez_compressed(out/'mesh.npz', v=w, f=ff, col=vc)
print('wrote clay.3mf, tex.3mf, mesh.npz')
