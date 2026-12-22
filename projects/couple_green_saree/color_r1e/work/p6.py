import sys, os, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam, hmap
z=r1e.load('color_r1d/work/final/groom.npz','groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load('color_r1e/work/frame0.npy'); cap=z['cap'].astype(bool)
# hide also black faces in front of the face inside the rim box that are not near the eyes (remaining rim walls)
o,eu,ev,en,_=r1e.frame('groom')
PPM=100
out=[]
for k in (-4.1,3.9):
    ab=(k,-0.3); half=2.6
    keep=~fr&~cap
    lk=rv.Look(V,F[keep],L[keep])
    c=ffcam.cam(o,eu,ev,en,ab,half,int(2*half*PPM),fov_deg=1.0)
    g=ffcam.shot(lk,c,mode='grey',ss=2)
    f=ffcam.shot(lk,c,mode='flat',ss=2)
    gg=hmap.grid(V,F,keep,o,eu,ev,en,ab=ab,half=half,ppm=PPM)
    lab=np.where(gg['fid']>=0,L[np.clip(gg['fid'],0,None)],-1)
    edge=ndi.morphological_gradient(lab,size=3)>0
    ga=np.array(g).copy(); ga[edge]=[255,0,0]
    # mm grid lines every 0.5 mm in a,b
    A=gg['a'];B=gg['b']
    for arr,col in ((A,[0,0,255]),(B,[0,160,0])):
        fl=np.floor(np.nan_to_num(arr)*2)
        gl=ndi.morphological_gradient(fl,size=2)>0
        ga[gl]=(ga[gl]*0.4+np.array(col)*0.6).astype(np.uint8)
    im=Image.fromarray(ga); d=ImageDraw.Draw(im)
    for ai in np.arange(np.ceil((k-half)*2)/2,k+half,0.5):
        x=(ai-(k-half))*PPM; d.text((x+2,2),f'{ai:.1f}',fill=(0,0,255))
    for bi in np.arange(-2.5,2.5,0.5):
        y=((-0.3+half)-bi)*PPM; d.text((2,y+2),f'{bi:.1f}',fill=(0,120,0))
    out.append(im)
r1e.row(out).save('color_r1e/work/p6.png')
# nose ridge: max h per row for b in [-6,-2], |a|<2
gg=hmap.grid(V,F,~fr&~cap,o,eu,ev,en,ab=(0,-3.5),half=3.0,ppm=50)
for bi in (-2.0,-3.0,-4.0,-5.0,-5.8):
    r=np.argmin(np.abs(np.nanmean(gg['b'],1)-bi)); h=gg['h'][r]; a=gg['a'][r]
    j=np.nanargmax(h); print('nose b',bi,'a at max h',round(a[j],3),'h',round(h[j],2))
