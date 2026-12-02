"""Weld a Tripo GLB, convert Y-up to Z-up, keep per-vertex texture colour.
Usage: prep_glb.py <in.glb> <out.npz>"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'scripts'))
from glbread import load_colored
import meshutil
src, dst = sys.argv[1], sys.argv[2]
v, f, col = load_colored(src)[:3]
v = np.asarray(v, float); f = np.asarray(f, np.int64); col = np.asarray(col, float)
if col.max() <= 1.001: col *= 255.0
u, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True); inv = inv.ravel()
ff = inv[f]; ff = ff[(ff[:,0]!=ff[:,1]) & (ff[:,1]!=ff[:,2]) & (ff[:,0]!=ff[:,2])]
n = np.bincount(inv, minlength=len(u)).astype(float)
vv = np.zeros((len(u),3)); np.add.at(vv, inv, v); vv /= n[:,None]
cc = np.zeros((len(u),3)); np.add.at(cc, inv, col); cc /= n[:,None]
vv = vv @ np.array([[1,0,0],[0,0,-1],[0,1,0]], float).T        # glTF Y-up -> Z-up (front faces -Y)
vv[:,2] -= vv[:,2].min()
print('%s: %d -> %d verts, %d faces  %s  bbox %s' % (Path(src).name, len(v), len(vv), len(ff),
      meshutil.topology_report(vv, ff), np.round(np.ptp(vv, axis=0), 4)), flush=True)
np.savez_compressed(dst, v=vv, f=ff, c=cc)
