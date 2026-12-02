"""Pick the kiss landmarks in the front-on face images and read them in 3D.

Groom: lip pixels (pink, inside the beard) in a window under the moustache.
Bride: the bindi (most saturated red in a window on the forehead centre line),
and the matha-patti pendant above it. The kiss target in the art is the upper
forehead between the two.
"""
from pathlib import Path
import sys, json
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
from colorspace import srgb_to_lab

def load(who):
    im = np.array(Image.open(J/('face_%s.png' % who)).convert('RGB')).astype(float)
    mp = np.load(J/('face_%s_map.npz' % who)); d = np.load(J/('%s_r.npz' % who))
    return im, mp, d['v']

def window_pts(im, mp, v, x0, x1, y0, y1, test):
    sub = im[y0:y1, x0:x1].reshape(-1, 3)
    lab = srgb_to_lab(sub)
    yy, xx = np.mgrid[y0:y1, x0:x1]; yy = yy.ravel(); xx = xx.ravel()
    sel = test(lab) & (mp['vid'][yy, xx] >= 0)
    ids = mp['vid'][yy[sel], xx[sel]]
    return xx[sel], yy[sel], v[ids], lab[sel]

out = {}
# ---- groom lips --------------------------------------------------------
im, mp, v = load('groom')
xs, ys, P, L = window_pts(im, mp, v, 250, 360, 320, 375, lambda l: (l[:,1] > 14) & (l[:,0] > 40) & (l[:,0] < 75) & (l[:,2] < 30))
print('groom lip pixels: %d   Lab mean %s' % (len(xs), np.round(L.mean(0),1) if len(L) else None))
lips = np.median(P, axis=0); out['groom_lips'] = lips.tolist(); out['groom_lips_px'] = [float(np.median(xs)), float(np.median(ys))]
fg = -mp['vd']                              # groom faces opposite to its camera's look direction
lips_front = P[np.argsort(-(P @ fg))[:max(3, len(P)//5)]].mean(0); out['groom_lips_front'] = lips_front.tolist()
print('groom lips median %s   front-most fifth %s' % (np.round(lips,2), np.round(lips_front,2)))
G = Image.open(J/'face_groom.png').convert('RGB'); dg = ImageDraw.Draw(G)
cx, cy = out['groom_lips_px']; dg.ellipse([cx-6, cy-6, cx+6, cy+6], outline=(0,200,0), width=2)
# ---- bride bindi + pendant -------------------------------------------
im, mp, v = load('bride')
xs, ys, P, L = window_pts(im, mp, v, 160, 225, 225, 262, lambda l: (l[:,1] > 30) & (l[:,0] < 62))
print('bride bindi pixels: %d   Lab mean %s' % (len(xs), np.round(L.mean(0),1) if len(L) else None))
bindi = np.median(P, axis=0); bpx = [float(np.median(xs)), float(np.median(ys))]
xs2, ys2, P2, L2 = window_pts(im, mp, v, 165, 220, 180, 225, lambda l: (l[:,2] > 45) & (l[:,0] > 55))
print('bride pendant (gold) pixels: %d' % len(xs2))
pend = np.median(P2, axis=0); ppx = [float(np.median(xs2)), float(np.median(ys2))]
# forehead target: skin pixels on the centre line between pendant and bindi
fx = int(round((bpx[0]+ppx[0])/2)); y_lo = int(ppx[1]) + 4; y_hi = int(bpx[1]) - 3
xs3, ys3, P3, L3 = window_pts(im, mp, v, fx-3, fx+4, y_lo, y_hi, lambda l: (l[:,1] > 8) & (l[:,0] > 55))
fore = np.median(P3, axis=0) if len(P3) else (bindi + pend)/2
print('bride bindi %s  pendant %s  forehead target %s (from %d skin px)' % (np.round(bindi,2), np.round(pend,2), np.round(fore,2), len(P3)))
out.update(bride_bindi=bindi.tolist(), bride_pendant=pend.tolist(), bride_forehead=fore.tolist(),
           bride_bindi_px=bpx, bride_pendant_px=ppx)
B = Image.open(J/'face_bride.png').convert('RGB'); db = ImageDraw.Draw(B)
for (cx, cy), col in ((bpx,(0,200,0)), (ppx,(0,120,255)), ((fx,(y_lo+y_hi)/2),(255,0,255))):
    db.ellipse([cx-6, cy-6, cx+6, cy+6], outline=col, width=2)
o = Image.new('RGB', (G.width+B.width, G.height), (255,255,255)); o.paste(G,(0,0)); o.paste(B,(G.width,0))
o.save(J/'picks.png')
delta = np.array(out['bride_forehead']) - lips_front
print('\nfrom groom lips (front) to bride forehead target: %s mm   |d| %.2f mm' % (np.round(delta,2), np.linalg.norm(delta)))
out['lips_to_forehead'] = delta.tolist()
json.dump(out, open(J/'picks.json','w'), indent=2)
