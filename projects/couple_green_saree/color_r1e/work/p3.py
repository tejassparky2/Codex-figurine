import numpy as np
from scipy import ndimage as ndi
from PIL import Image
PPM=80
ims=[]
for k in (-4, 4):
    a,b,h = np.load(f'color_r1e/work/probe_h_{k}.npy')
    ok=np.isfinite(h); hh=h.copy(); hh[~ok]=np.nanmin(h)
    hs=ndi.gaussian_filter(hh,0.04*PPM)
    gb=-np.gradient(hs,axis=0)*PPM   # d h / d b (rows go down = b decreasing)
    lap=ndi.gaussian_laplace(hh,0.06*PPM)*PPM**2
    def n(x,lo,hi): return np.clip((x-lo)/(hi-lo)*255,0,255).astype(np.uint8)
    im=np.stack([n(gb,-1.5,1.5),n(-lap,-15,15),n(gb,-1.5,1.5)],-1)
    ims.append(Image.fromarray(im))
w=sum(i.width for i in ims); o=Image.new('RGB',(w,ims[0].height)); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width
o.resize((o.width*2//2,o.height)).save('color_r1e/work/p3.png')
