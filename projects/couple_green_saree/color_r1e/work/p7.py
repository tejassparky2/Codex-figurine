import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam, hmap
PPM=80
z=r1e.load('color_r1d/work/final/groom.npz','groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load('color_r1e/work/frame0.npy'); cap=z['cap'].astype(bool)
o,eu,ev,en,_=r1e.frame('groom')
keep=~fr&~cap
ims=[]; res={}
for k in (-4,4):
    a,b,h=np.load(f'color_r1e/work/probe_h_{k}.npy')
    hh=np.where(np.isfinite(h),h,np.nanmin(h)); hs=ndi.gaussian_filter(hh,0.03*PPM)
    db=np.gradient(hs,axis=0)*PPM   # rows down: positive db = h increases going DOWN in b
    lk=rv.Look(V,F[keep],L[keep]); c=ffcam.cam(o,eu,ev,en,(k,-0.3),3.2,512,fov_deg=1.0)
    im=np.array(ffcam.shot(lk,c,mode='grey',ss=2)).copy()
    gg=hmap.grid(V,F,keep,o,eu,ev,en,ab=(k,-0.3),half=3.2,ppm=PPM)
    lab=np.where(gg['fid']>=0,L[np.clip(gg['fid'],0,None)],-1); edge=ndi.morphological_gradient(lab,size=3)>0
    im[edge]=[255,0,0]
    up=[];lo=[]
    for j in range(0,512,4):
        bb=b[:,j]; aa=a[256,j]
        s=(bb>-0.6)&(bb<0.7)
        if not s.any(): continue
        r=np.flatnonzero(s); i=r[np.argmin(db[r,j])]   # h drops most going down = upper margin (lid in front)
        up.append((aa,bb[i],db[i,j])); im[max(i-1,0):i+2,max(j-1,0):j+2]=[0,0,255]
        s2=(bb>-1.6)&(bb<bb[i]-0.3)
        r=np.flatnonzero(s2)
        if len(r):
            i2=r[np.argmax(-db[r,j])] if False else r[np.argmax(db[r,j]*-1)]
            # lower lid: h rises going down => db>0 max
            i2=r[np.argmax(db[r,j])]; lo.append((aa,bb[i2],db[i2,j])); im[max(i2-1,0):i2+2,max(j-1,0):j+2]=[0,170,0]
    res[k]=(np.array(up),np.array(lo))
    ims.append(Image.fromarray(im))
    for nm,arr in (('up',np.array(up)),('lo',np.array(lo))):
        print(k,nm,' '.join(f'{x:.1f}:{y:+.2f}({s:.1f})' for x,y,s in arr[::6]))
r1e.row(ims).save('color_r1e/work/p7.png')
