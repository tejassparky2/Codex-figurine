"""Render the UNION itself, clipped to the shoulder band, large enough to judge."""
from pathlib import Path
import sys, numpy as np
sys.path.insert(0, 'scripts')
import mesh3mf
JOB = Path('projects/tripo_body_join')
a = np.load(JOB/'joined_raw.npz'); v, f = a['vertices'], a['triangles']
c = v[f].mean(1)
keep = (c[:,2] > 96) & (c[:,2] < 132)
ff = f[keep]
used, inv = np.unique(ff, return_inverse=True)
vv = v[used]; ff = inv.reshape(-1,3)
print('clipped: %d verts %d faces  z %.1f..%.1f' % (len(vv), len(ff), vv[:,2].min(), vv[:,2].max()))
s = 90.0/np.ptp(vv[:,2]); vv = vv*s; vv -= vv.min(0)
mesh3mf.write_colorgroup_3mf(JOB/'seam_zoom.3mf', vv, ff, np.zeros(len(ff),np.int32), ['#C0C0C0'])
