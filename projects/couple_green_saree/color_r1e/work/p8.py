import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam, hmap
PPM=120
z=r1e.load('color_r1d/work/final/groom.npz','groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load('color_r1e/work/frame0.npy'); cap=z['cap'].astype(bool)
o,eu,ev,en,_=r1e.frame('groom'); keep=~fr&~cap
lk=rv.Look(V,F[keep],L[keep])
ims=[]
for k in (-4.2,4.1):
  for el in (0,25,-25):
    half=2.2; ab=(k,-0.4)
    c=ffcam.cam(o,eu,ev,en,ab,half,int(2*half*PPM),fov_deg=1.0, elev=el)
    im=ffcam.shot(lk,c,mode='grey',ss=2); d=ImageDraw.Draw(im)
    for ai in np.arange(-6.5,6.5,0.5):
        x=(ai-(k-half))*PPM
        if 0<x<im.width: d.line([(x,0),(x,8)],fill=(0,0,255)); d.text((x+1,9),f'{ai:.1f}',fill=(0,0,255))
    if el==0:
      for bi in np.arange(-2.5,2.0,0.25):
        y=((ab[1]+half)-bi)*PPM
        if 0<y<im.height: d.line([(0,y),(10,y)],fill=(0,140,0)); d.line([(im.width-10,y),(im.width,y)],fill=(0,140,0)); d.text((12,y-5),f'{bi:.2f}',fill=(0,120,0))
    ims.append(rv.label(im,f'a{k} e{el}'))
rv.grid(ims,3).save('color_r1e/work/p8.png')
