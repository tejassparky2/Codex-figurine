"""Orthographic projection of one head with a mm grid, so feature coordinates
can be read off instead of guessed."""
from pathlib import Path
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
from cutfield import r as rfield

a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
b = np.load(JOB/'conformed.npz'); sv, sc = b['tripo_v'], b['tripo_c']
c = v[f].mean(1)
which = sys.argv[1] if len(sys.argv) > 1 else 'bride'
sel = ((c[:,2] < 129) & (c[:,0] > 0)) if which == 'bride' else ((c[:,2] > 129) & (c[:,0] < 8))
sel &= rfield(c) > 3.0
_, j = cKDTree(sv).query(c[sel]); col = sc[j]
tri = v[f[sel]]
print('%s head: %d faces  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f'
      % (which, sel.sum(), tri[:,:,0].min(), tri[:,:,0].max(),
         tri[:,:,1].min(), tri[:,:,1].max(), tri[:,:,2].min(), tri[:,:,2].max()))

for axis, name, depth_sign in ((1, 'fromY-', +1), (1, 'fromY+', -1)):
    u = tri[:,:,0].mean(1); w = tri[:,:,2].mean(1); d = depth_sign*tri[:,:,1].mean(1)
    S = 14                                     # px per mm
    u0, u1 = u.min()-1, u.max()+1; w0, w1 = w.min()-1, w.max()+1
    W = int((u1-u0)*S); H = int((w1-w0)*S)
    img = np.full((H, W, 3), 245, np.uint8); zb = np.full((H, W), -1e9)
    px = ((u-u0)*S).astype(int); py = (H-1-(w-w0)*S).astype(int)
    order = np.argsort(d)
    for k in order:
        x, y = px[k], py[k]
        if 0 <= x < W and 0 <= y < H and d[k] > zb[y, x]:
            zb[y, x] = d[k]; img[y, x] = col[k]
    im = Image.fromarray(img).resize((W*2, H*2), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    for mm in range(int(np.ceil(u0)), int(u1)+1):
        if mm % 5: continue
        X = int((mm-u0)*S*2); dr.line([(X,0),(X,H*2)], fill=(0,140,255), width=1)
        dr.text((X+2, 4), 'x%d' % mm, fill=(0,90,180))
    for mm in range(int(np.ceil(w0)), int(w1)+1):
        if mm % 5: continue
        Y = int((H-1-(mm-w0)*S)*2); dr.line([(0,Y),(W*2,Y)], fill=(255,120,0), width=1)
        dr.text((4, Y+2), 'z%d' % mm, fill=(190,80,0))
    out = JOB/('grid_%s_%s.png' % (which, name))
    im.save(out); print('  %s  (%dx%d px, %.1f px/mm)' % (out.name, W*2, H*2, S*2))
