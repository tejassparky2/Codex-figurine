import numpy as np, sys
from scipy import ndimage as ndi
from PIL import Image
PPM=80
def fit_sphere(P):
    A=np.c_[2*P,np.ones(len(P))]; b=(P**2).sum(1); x=np.linalg.lstsq(A,b,rcond=None)[0]; c=x[:3]; return c,np.sqrt(x[3]+c@c)
ims=[]
for k in (-4,4):
    a,b,h=np.load(f'color_r1e/work/probe_h_{k}.npy'); ok=np.isfinite(h)
    P=np.stack([a,b,h],-1)
    c0=np.array([k-0.1*np.sign(k), -0.35])
    sel=ok&(np.hypot(a-c0[0],b-c0[1])<0.6)
    sel=ok&(np.hypot(a-c0[0],b-c0[1])<1.0)
    for tol in (0.2,0.12,0.08,0.06,0.05,0.05):
        cs,rs=fit_sphere(P[sel]); print("  it",np.round(cs,2),round(rs,2),sel.sum()); res=np.linalg.norm(P-cs,axis=-1)-rs
        sel=ok&(np.abs(res)<tol)&(np.hypot(a-c0[0],b-c0[1])<2.5)
        lb,n=ndi.label(sel); cc=lb[np.hypot(a-c0[0],b-c0[1])<0.3]; cc=np.bincount(cc[cc>0]).argmax() if (cc>0).any() else 0; sel=(lb==cc) if cc else sel
    print(k,'sphere c',np.round(cs,3),'r',round(rs,3),'inliers mm2',round(sel.sum()/PPM**2,2),'a',round(a[sel].min(),2),round(a[sel].max(),2),'b',round(b[sel].min(),2),round(b[sel].max(),2))
    for t in (0.03,0.05,0.08,0.12):
        m=ok&(np.abs(res)<t); lb,n=ndi.label(m); cc=lb[np.hypot(a-c0[0],b-c0[1])<0.3]; cc=np.bincount(cc[cc>0]).argmax(); m=ndi.binary_fill_holes(lb==cc)
        print('   tol',t,'a',round(a[m].min(),2),round(a[m].max(),2),'mid',round((a[m].min()+a[m].max())/2,2),'b',round(b[m].min(),2),round(b[m].max(),2),'area',round(m.sum()/PPM**2,2))
    im=np.clip(128+res*400,0,255).astype(np.uint8); im=np.stack([im]*3,-1)
    m=ok&(np.abs(res)<0.05); im[m]=(im[m]*0.5+np.array([0,120,0])).astype(np.uint8)
    ims.append(Image.fromarray(im))
    np.save(f'color_r1e/work/sph_{k}.npy',np.r_[cs,rs])
o=Image.new('RGB',(1024,512)); o.paste(ims[0],(0,0)); o.paste(ims[1],(512,0)); o.save('color_r1e/work/p5.png')
