"""Gridded side projection of the registered bust, to read the neck heights off
directly instead of inferring them. Every automatic neck finder so far has
locked onto a chin or a turban tip."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz'); v, f, c = a['head_v'], a['head_f'], a['head_c']
tri = v[f]; col = c[f].mean(1)
u = tri[:,:,0].mean(1); w = tri[:,:,2].mean(1); d = -tri[:,:,1].mean(1)
keep = w > 95
u, w, d, col = u[keep], w[keep], d[keep], col[keep]
S = 11
u0, u1 = u.min()-1, u.max()+1; w0, w1 = w.min()-1, w.max()+1
W = int((u1-u0)*S); H = int((w1-w0)*S)
img = np.full((H, W, 3), 245, np.uint8); zb = np.full((H, W), -1e9)
px = ((u-u0)*S).astype(int); py = (H-1-(w-w0)*S).astype(int)
for k in np.argsort(d):
    x, y = px[k], py[k]
    if 0 <= x < W and 0 <= y < H and d[k] > zb[y, x]:
        zb[y, x] = d[k]; img[y, x] = col[k]
im = Image.fromarray(img).resize((W*2, H*2), Image.NEAREST)
dr = ImageDraw.Draw(im)
for mm in range(int(np.ceil(u0)), int(u1)+1):
    if mm % 5: continue
    X = int((mm-u0)*S*2); dr.line([(X,0),(X,H*2)], fill=(0,150,255)); dr.text((X+2,4), 'x%d'%mm, fill=(0,90,180))
for mm in range(int(np.ceil(w0)), int(w1)+1):
    if mm % 5: continue
    Y = int((H-1-(mm-w0)*S)*2); dr.line([(0,Y),(W*2,Y)], fill=(255,120,0)); dr.text((4,Y+2), 'z%d'%mm, fill=(190,80,0))
im.save(JOB/'grid.png'); print('grid.png  %dx%d  %.0f px/mm  x %.1f..%.1f  z %.1f..%.1f'
                              % (W*2, H*2, S*2, u0, u1, w0, w1))
