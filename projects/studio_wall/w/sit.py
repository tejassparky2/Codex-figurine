"""Figures sitting on the wall with their legs down (owner 2026-12-27 18:05: "Other better idea something like sitting on wall with legs down"): preview on w/done_local.jpg with the camera of hc_cam.py.
Art = sitters/art_v1.png (ChatGPT, green background).  -> Wall-sitting-figures.jpg + close-up (local: his room)"""
import json,sys,numpy as np,cv2; sys.path.insert(0,'projects/studio_wall/w'); import film as M, hc_cam as C
q=C.q; Z=2; im=M.srgb('projects/studio_wall/w/done_local.jpg'); K=im.shape[1]/1500*Z; im=cv2.resize(im,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC).astype(np.float32)/255; H,W=im.shape[:2]
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); enc=lambda o:np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); L=lin(im); P=lambda x,y,o=0.:C.pr(q,x,y,o)*K
A=cv2.imread('projects/studio_wall/sitters/art_v1.png').astype(np.float32)/255; g=A[...,1]-np.maximum(A[...,0],A[...,2]); al=1-np.clip((g-.06)/.22,0,1); al=cv2.erode(al,np.ones((3,3))); al=cv2.GaussianBlur(al,(0,0),.8); A[...,1]=np.minimum(A[...,1],np.maximum(A[...,0],A[...,2])+.02)      # no green rim
n,lb,st,_=cv2.connectedComponentsWithStats((al>.5).astype(np.uint8)); big=sorted([i for i in range(1,n) if st[i,4]>15000],key=lambda i:st[i,0]); print('groups',[st[i,:4].tolist() for i in big])
S=json.loads(sys.argv[1]) if len(sys.argv)>1 else [dict(g=0,x=395,seat=512,h=180,frac=.655,o=48,ledge=0),dict(g=1,x=760,seat=1000,h=180,frac=.655,o=62,ledge=230),dict(g=2,x=1190,seat=330,h=150,frac=.655,o=62,ledge=150)]
def poly(p,col,L):
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.int32((p*16).round())],255,cv2.LINE_AA,4); m=(m/255.)[...,None]; c=lin(np.array([int(col[i:i+2],16) for i in(5,3,1)])/255.); return L*(1-m)+c*m
def shade(L,m,dx,dy,s,k): m=cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,dx*K],[0,1,dy*K]]),(W,H)),(0,0),s*K); return L*(1-k*m)[...,None]
for s in S:                                                       # slim ledge: 60 deep, 12 high, gold front edge; wall face hidden, one or two screws through a back lip
    if not s['ledge']: continue
    a,b,y0,y1,d=s['x']-s['ledge']/2,s['x']+s['ledge']/2,s['seat'],s['seat']+12,60.; m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[np.int32(np.vstack([P([a,b],[y0,y0]),P([b,a],[y1,y1],d)]))],1.); L=shade(L,m,9,16,9,.55)
    cam_y=None; under=P([a,b,b,a],[y1]*4,np.array([0,0,d,d])); top=P([a,b,b,a],[y0]*4,np.array([0,0,d,d])); lf=P([a]*4,[y0,y0,y1,y1],np.array([0,d,d,0])); rt=P([b]*4,[y0,y0,y1,y1],np.array([0,d,d,0]))
    for p,c in((top,'#2B2C30'),(under,'#0B0B0D'),(rt,'#141416'),(lf,'#1D1E21')): L=poly(p,c,L) if (p is not top or P([a],[y0],0)[0,1]<P([a],[y0],d)[0,1]) and (p is not under or P([a],[y1],0)[0,1]>P([a],[y1],d)[0,1]) else L
    L=poly(P([a,b,b,a],[y0,y0,y1,y1],d),'#E3B429',L); L=poly(P([a,b,b,a],[y0,y0,y0+2,y0+2],d+.1),'#F4D061',L)
for s in S:
    x,y,w,h=st[big[s['g']],:4]; pad=12; c=A[max(0,y-pad):y+h+pad,max(0,x-pad):x+w+pad]; m=(al*np.isin(lb,[big[s['g']]]+[0]))[max(0,y-pad):y+h+pad,max(0,x-pad):x+w+pad]; k=s['h']/h; ox=min(pad,x); oy=min(pad,y); hh,ww=m.shape
    X0=s['x']-(w/2+ox)*k; Y0=s['seat']-(s['frac']*h+oy)*k; dst=P([X0,X0+ww*k,X0+ww*k,X0],[Y0,Y0,Y0+hh*k,Y0+hh*k],s['o']).astype(np.float32); f=max(1.,ww/np.hypot(*(dst[1]-dst[0]))/1.5); sm=(max(8,int(ww/f)),max(8,int(hh/f))); c,m=cv2.resize(c,sm,interpolation=cv2.INTER_AREA),cv2.resize(m,sm,interpolation=cv2.INTER_AREA)
    T=cv2.getPerspectiveTransform(np.float32([[0,0],[sm[0],0],[sm[0],sm[1]],[0,sm[1]]]),dst); wp=lambda a:cv2.warpPerspective(a,T,(W,H),flags=cv2.INTER_LINEAR); mw=wp(m.astype(np.float32)); cw=wp((lin(c)*m[...,None]).astype(np.float32)); L=shade(L,mw,14,10,8,.5); L=L*(1-mw[...,None])+cw*.86
o=(enc(L).clip(0,1)*255+.5).astype(np.uint8); cv2.imwrite('projects/studio_wall/Wall-sitting-figures.jpg',o,[cv2.IMWRITE_JPEG_QUALITY,90]); a,b=P([240],[300])[0],P([1330],[1180])[0]; cv2.imwrite('projects/studio_wall/Wall-sitting-figures-close-up.jpg',o[int(40*K):int(1000*K),int(400*K):int(1160*K)],[cv2.IMWRITE_JPEG_QUALITY,92])
