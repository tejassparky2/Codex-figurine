"""Pixel-level check that each isolated figure sits exactly where it sits in
the approved couple image.

For each figure: its silhouette in the key image is (key foreground) minus
(the other figure's cut-out), then compared with its own cut-out:
  - IoU of the two silhouettes,
  - outline drift: distance from every cut-out edge pixel to the nearest key
    edge pixel, reported as median / 95th percentile / max, in px and mm,
  - per-band breakdown, so a bad region (usually the hands) is located.
Edges inside the contact zones (hands, kiss) are expected to differ, since
those were hidden in the key -- they are reported separately.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
K, B, G = sys.argv[1:4]
k = np.asarray(Image.open(K).convert('RGB')).astype(float)
b = np.asarray(Image.open(B).convert('RGB')).astype(float)
g = np.asarray(Image.open(G).convert('RGB')).astype(float)
def fg(a):
    m = (765 - a.sum(2)) > 30
    m = ndi.binary_opening(m, iterations=1); m = ndi.binary_fill_holes(m)
    return m
mk, mb, mg = fg(k), fg(b), fg(g)
ys, xs = np.nonzero(mk); H_px = ys.max() - ys.min(); mm_per_px = 150.0/H_px
print('key figure height %d px -> %.3f mm/px at 150 mm' % (H_px, mm_per_px))
contact = ndi.binary_dilation(mb & mg, iterations=25)          # hands + kiss neighbourhood
def edge(m): return m & ~ndi.binary_erosion(m)
def report(name, own, key_own):
    inter = (own & key_own).sum(); union = (own | key_own).sum()
    dist_to_key = ndi.distance_transform_edt(~edge(key_own))
    e = edge(own); away = e & ~contact & ~shared
    d = dist_to_key[away]
    print('\n%s: IoU %.3f   outline drift (outside contacts): median %.1f px, 95%% %.1f px, max %.1f px  ->  95%% = %.2f mm'
          % (name, inter/union, np.median(d), np.percentile(d,95), d.max(), np.percentile(d,95)*mm_per_px))
    ys = np.nonzero(away)[0]
    for lo, hi, nm in ((0,330,'head'),(330,700,'chest/arms'),(700,900,'waist/hands'),(900,1250,'skirt'),(1250,1536,'hem/feet')):
        m = (ys >= lo) & (ys < hi)
        if m.any(): print('   %-12s 95%% drift %5.1f px (%.2f mm)   max %5.1f px' % (nm, np.percentile(d[m],95), np.percentile(d[m],95)*mm_per_px, d[m].max()))
    return d
key_bride = mk & ~ndi.binary_dilation(mg, iterations=2)
key_groom = mk & ~ndi.binary_dilation(mb, iterations=2)
# only the FREE outline counts: edges within 40 px of the partner were hidden or
# shared in the key, so the key has no true edge there to compare against
shared = ndi.binary_dilation(mg, iterations=40)
report('BRIDE', mb, key_bride)
shared = ndi.binary_dilation(mb, iterations=40)
report('GROOM', mg, key_groom)
# visual: key outline black, bride cut-out outline blue, groom cut-out outline red
vis = np.full(k.shape, 255.0)
for m, col in ((mk, (0,0,0)), (mb, (30,80,255)), (mg, (230,30,30))):
    e = ndi.binary_dilation(edge(m), iterations=1); vis[e] = col
Image.fromarray(vis.astype(np.uint8)).save(sys.argv[4] if len(sys.argv) > 4 else 'outlines.png')
both = mb & mg
print('\noverlap of the two cut-outs: %d px total; outside the contact zones: %d px' % (both.sum(), (both & ~contact).sum()))
