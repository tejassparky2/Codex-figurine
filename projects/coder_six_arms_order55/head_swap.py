"""head_swap.py BODY.png HEAD.png OUT.png SCALE : the head traced from the customer photo (same crop: photo 390,5-820,530) goes on the body picture.
Keeps the body's neck, cuts the new head along its own jaw, erases the old head. SCALE = body pixels per 1212-px-picture pixel."""
import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as N
body=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32).copy(); hd=Image.open(sys.argv[2]).convert('RGB'); S=float(sys.argv[4])
k=1.022*S*430/hd.width; hd=hd.resize((round(hd.width*k),round(hd.height*k)),3); H=np.asarray(hd).astype(np.float32); h,w=H.shape[:2]
m=N.binary_opening(H.min(2)<238,iterations=2); lab,n=N.label(m); m=lab==np.argmax(np.bincount(lab.ravel())[1:])+1; m=N.binary_fill_holes(m)
# jaw line: lowest dark (beard) pixel per column, below the mouth
dark=(H.max(2)<95); y0=int(.72*h); jaw=np.full(w,-1); 
for x in range(w):
    y=np.nonzero(dark[y0:int(.965*h),x])[0]; jaw[x]=y0+y.max() if len(y) else -1
cols=np.nonzero(jaw>0)[0]; L,R=cols.min(),cols.max(); j=np.interp(np.arange(w),cols,jaw[cols]); j=N.gaussian_filter1d(j,3*S/2.6)
yy=np.arange(h)[:,None]; m&=~((yy>j[None])&(np.arange(w)>=L)&(np.arange(w)<=R)); m[int(.965*h):]=False
lab,n=N.label(m); m=lab==np.argmax(np.bincount(lab.ravel())[1:])+1
chin=np.nonzero(m)[0].max(); ox=round((604-(604-390)*1.022)*S)-round(1*S); oy=round(505*S)-chin; print('chin row',chin,'offset',ox,oy)
# erase the old head: everything not white above the collar between the ears
a,b,c,d=[round(v*S) for v in (385,820,0,512)]; old=body[c:d,a:b].min(2)<250; lab,n=N.label(old); keep=lab==lab[round(300*S)-c,round(604*S)-a]
reg=body[c:d,a:b]; reg[N.binary_dilation(keep,iterations=round(2*S))]=(255,255,255)
# the neck goes up behind the new jaw
ny=round(513*S); row=body[ny:ny+3].mean(0); xs=[x for x in range(round(500*S),round(710*S)) if row[x].min()<235 and row[x][0]>row[x][2]+40]; nl,nr=min(xs),max(xs); up=round(60*S)
for y in range(ny-up,ny): body[y,nl:nr+1]=row[nl:nr+1]*(1-.10*min(1,(ny-y)/(12*S)))
al=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.35*S))).astype(np.float32)[...,None]/255
al=np.clip(al*1.6-.6,0,1); Y=slice(max(oy,0),oy+h); X=slice(ox,ox+w); al=al[max(-oy,0):]; H=H[max(-oy,0):]; T=body[Y,X]; q=min(T.shape[0],al.shape[0]); body[Y,X][:q]=T[:q]*(1-al[:q])+H[:q]*al[:q]
Image.fromarray(body.clip(0,255).astype(np.uint8)).save(sys.argv[3]); print('neck',(nr-nl)/S,'px')
