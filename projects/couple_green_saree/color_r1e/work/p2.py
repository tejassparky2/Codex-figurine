import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image
PPM=80
ims=[]
for k in (-4, 4):
    a,b,h = np.load(f'color_r1e/work/probe_h_{k}.npy')
    ok=np.isfinite(h); hh=h.copy(); hh[~ok]=np.nanmin(h)
    for s in (0.5,0.8,1.2):
        rel = hh-ndi.gaussian_filter(hh, s*PPM)
        # eye region: |a-k|<2.6, |b+0.3|<1.4
        cen=(np.abs(a-k)<0.6)&(np.abs(b+0.3)<0.3)
        print(k, s, 'rel at centre', np.round(np.percentile(rel[cen],[10,50,90]),3))
        for t in (-0.05,-0.08,-0.12):
            m=(rel<t)&(np.abs(a-k)<2.8)&(np.abs(b+0.2)<1.3)
            lb,n=ndi.label(m); c=lb[cen]; c=np.bincount(c[c>0]).argmax() if (c>0).any() else 0
            mm=lb==c
            if c: print('   t',t,'a',round(a[mm].min(),2),round(a[mm].max(),2),'ac',round((a[mm].min()+a[mm].max())/2,2),'b',round(b[mm].min(),2),round(b[mm].max(),2),'area',round(mm.sum()/PPM**2,2))
    rel = hh-ndi.gaussian_filter(hh, 0.8*PPM)
    ims.append(Image.fromarray(np.clip((rel+0.3)/0.6*255,0,255).astype(np.uint8)))
