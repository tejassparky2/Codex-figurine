"""Gridded projection of one head twice: the texture, and the filament it got.
Mis-assignments show up directly as a region whose two panels disagree."""
from pathlib import Path
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, 'scripts'); sys.path.insert(0, str(JOB))
import mesh3mf
from cutfield import r as rfield

who = sys.argv[1] if len(sys.argv) > 1 else 'bride'
ZLO = float(sys.argv[2]) if len(sys.argv) > 2 else 108.0
ZHI = float(sys.argv[3]) if len(sys.argv) > 3 else 129.0

t = mesh3mf.read_3mf(JOB/'output/couple_tripo_heads_joined_150mm.3mf')
ci = np.asarray(t.mesh.face_color_index, np.int32)
lp = JOB/'painted_labels.npy'
if lp.exists():
    ci = np.load(lp); print('using painted labels')
pal = np.array([[int(c[i:i+2],16) for i in (1,3,5)] for c in [x[:7] for x in t.colorgroup]], float)
a = np.load(JOB/'joined_repaired.npz'); v, f = a['vertices'], a['triangles']
b = np.load(JOB/'conformed.npz'); sv, sc = b['tripo_v'], b['tripo_c']
c = v[f].mean(1)
sel = (c[:,2] > ZLO) & (c[:,2] < ZHI) & ((c[:,0] > 0) if who == 'bride' else (c[:,0] < 8))
_, j = cKDTree(sv).query(c[sel])
tex = sc[j]; fil = pal[ci[sel]]
tri = v[f[sel]]
u = tri[:,:,0].mean(1); w = tri[:,:,2].mean(1); d = -tri[:,:,1].mean(1)
S = 16
u0, u1 = u.min()-1, u.max()+1; w0, w1 = w.min()-1, w.max()+1
W = int((u1-u0)*S); H = int((w1-w0)*S)
px = ((u-u0)*S).astype(int); py = (H-1-(w-w0)*S).astype(int)
order = np.argsort(d)
panels = []
for col, name in ((tex,'texture'), (fil,'filament')):
    img = np.full((H,W,3), 245, np.uint8); zb = np.full((H,W), -1e9)
    for k in order:
        x, y = px[k], py[k]
        if 0 <= x < W and 0 <= y < H and d[k] > zb[y,x]:
            zb[y,x] = d[k]; img[y,x] = col[k]
    im = Image.fromarray(img).resize((W*2,H*2), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    for mm in range(int(np.ceil(u0)), int(u1)+1):
        if mm % 5: continue
        X = int((mm-u0)*S*2); dr.line([(X,0),(X,H*2)], fill=(0,150,255)); dr.text((X+2,4),'x%d'%mm, fill=(0,90,180))
    for mm in range(int(np.ceil(w0)), int(w1)+1):
        if mm % 5: continue
        Y = int((H-1-(mm-w0)*S)*2); dr.line([(0,Y),(W*2,Y)], fill=(255,130,0)); dr.text((4,Y+2),'z%d'%mm, fill=(190,80,0))
    dr.text((W*2-90, 6), name, fill=(0,0,0))
    panels.append(im)
out = Image.new('RGB',(panels[0].width*2+16, panels[0].height),(255,255,255))
out.paste(panels[0],(0,0)); out.paste(panels[1],(panels[0].width+16,0))
p = JOB/('cmp_%s.png' % who); out.save(p)
print('%s  z %.0f..%.0f  %d faces -> %s' % (who, ZLO, ZHI, sel.sum(), p.name))
