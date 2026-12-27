"""Black film rolls + the sign in the owner's tall photo (w/photo2_local.jpg, 2026-12-25).  Points measured in a 1500 px wide copy.  Scale: poster width taken as 12 inch (305 mm); 13 x 19 inch posters would make everything 8 % bigger."""
import io,numpy as np,cv2,subprocess,sys,trimesh
from PIL import Image,ImageCms
D='projects/studio_wall/w/'; 
def srgb(p):                                                                       # phone photos are Display P3: without this step every colour is pale
    q=Image.open(p); ic=q.info.get('icc_profile'); q=q.convert('RGB'); q=ImageCms.profileToProfile(q,ImageCms.ImageCmsProfile(io.BytesIO(ic)),ImageCms.createProfile('sRGB')) if ic else q; return np.asarray(q)[...,::-1].copy()
im=srgb(D+'photo2_local.jpg'); K=im.shape[1]/1500; H,WW=im.shape[:2]
S,C,U0=.7442,3.25e-5,787.6                                                       # px per mm at the joint of the posters, perspective, that joint
ux=lambda X:U0+S*X/(1+C*X); Xu=lambda u:(u-U0)/(S-C*(u-U0)); YH=1150.               # height of the eye line in the picture (level lines are level there)
def px(X,Y): return np.array([ux(X),YH-S*Y/(1+C*X)])*K                             # wall mm (X from that joint, Y up from the eye line) -> pixel of the photo
Yu=lambda u,v:(YH-v)*(1+C*Xu(u))/S
if __name__=='__main__':
    print('window frame - corner %.0f mm'%(Xu(1311)-Xu(330)),'| end of the curtain rod - corner %.0f mm'%(Xu(1307)-Xu(412)),'| under the socket - table top %.0f mm'%(Yu(609,520)-Yu(700,1700)),'| beam - table %.0f mm'%(Yu(609,372)-Yu(700,1700)))
    n,wid,hei,ov=int(sys.argv[1]),int(sys.argv[3]) if len(sys.argv)>3 else 300,int(sys.argv[4]) if len(sys.argv)>4 else 1520,5; xr=Xu(1307)-2; xl=xr-(n*wid-(n-1)*ov); yt=Yu(609,524); yb=yt-hei; print('film: %d rolls = %.0f mm wide'%(n,xr-xl),'left edge px',round(ux(xl)),'bottom px',(px(0,yb)/K).round())
    lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); L=lin(im.astype(np.float32)/255)
    q=np.array([px(xl,yt),px(xr,yt),px(xr,yb),px(xl,yb)],np.float32); film=np.zeros((H,WW),np.uint8); cv2.fillPoly(film,[np.int32((q*16).round())],255,cv2.LINE_AA,4)
    # wall light: a smooth surface through clean wall pixels
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); wall=(hsv[...,1]<34)&(hsv[...,2]>105); post=np.zeros_like(film); cv2.rectangle(post,tuple(int(v*K) for v in (545,822)),tuple(int(v*K) for v in (1025,1190)),255,-1)
    yy,xx=np.mgrid[0:H,0:WW]; ok=wall&(post==0)&(film>0)&(yy<1120*K); A=lambda x,y:np.stack([np.ones_like(x),x,y,x*y,x*x,y*y,x*x*y,x*y*y],-1); nx,ny=xx/WW-.5,yy/H-.5; g=cv2.GaussianBlur(L.mean(2),(0,0),3)
    idx=np.argwhere(ok)[::97]; a,b=idx[:,0],idx[:,1]; c=np.linalg.lstsq(A(nx[a,b],ny[a,b]),np.log(g[a,b]),rcond=None)[0]; fit=np.exp(A(nx,ny)@c); fit=np.clip(fit,*np.percentile(g[ok],[1,99]))
    # what stands in front of the wall
    m=np.full((H,WW),cv2.GC_PR_BGD,np.uint8); m[:int(1105*K)]=cv2.GC_BGD; dark=(hsv[...,2]<88)|(hsv[...,1]>70); m[dark]=cv2.GC_PR_FGD
    P=lambda *p:np.int32([[round(x*K),round(y*K)] for x,y in p])
    for p in (P((150,1230),(300,1225),(320,1290),(300,1360),(180,1370)),P((400,1250),(520,1240),(530,1330),(480,1380),(400,1370)),P((570,1575),(860,1575),(885,2000),(560,2000)),P((950,1385),(1270,1388),(1310,1406),(1480,1500),(1480,1990),(1010,1990),(1040,1500)),P((165,1410),(480,1410),(480,1430),(165,1430)),P((445,1440),(480,1440),(480,1700),(445,1700)),P((900,1480),(975,1480),(975,1620),(905,1620)),P((925,1700),(965,1700),(965,1840),(925,1840))): cv2.fillPoly(m,[p],cv2.GC_FGD)
    for p in (P((560,1200),(900,1200),(880,1400),(560,1540)),P((560,1380),(870,1400),(860,1540),(530,1540)),P((1262,1200),(1304,1200),(1304,1393),(1262,1374)),P((421,1432),(439,1432),(439,1584),(421,1606)),P((532,1540),(561,1540),(560,1565),(557,1668),(530,1664),(534,1600)),P((869,1545),(892,1545),(896,1580),(899,1604),(896,1612),(895,1642),(873,1641)),P((874,1660),(890,1665),(880,1672),(874,1674))): cv2.fillPoly(m,[p],cv2.GC_BGD)
    m[post>0]=cv2.GC_BGD; x0,x1,y0,y1=[int(v*K) for v in (300,1420,1060,1900)]; sub=m[y0:y1,x0:x1].copy(); cv2.grabCut(im[y0:y1,x0:x1],sub,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
    front=np.zeros((H,WW),np.uint8); front[y0:y1,x0:x1]=np.where((sub==1)|(sub==3),255,0); cv2.imwrite(D+'s/front.png',front)
    G=lambda a,s:cv2.GaussianBlur(a.astype(np.float32),(0,0),s); el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)); mean=lambda w,s:G(L*w[...,None],s)/np.maximum(G(w,s),1e-4)[...,None]
    inn=cv2.erode(front,el(3))>0; out_=(cv2.dilate(front,el(7))==0)&(hsv[...,2]>70); B_=mean(out_.astype(np.float32),6); F_=mean(inn.astype(np.float32),2.2); band=(cv2.dilate(front,el(5))>0)&~(cv2.erode(front,el(5))>0); d=B_-F_; dd=(d*d).sum(2)
    a_=np.clip(((B_-L)*d).sum(2)/np.maximum(dd,1e-6),0,1); soft=G(front,.8)/255; a_=np.where(dd>.02,a_,soft); a_=np.where(band,a_,front/255.).astype(np.float32); Lf=np.where((band&(a_>.02))[...,None],np.clip((L-(1-a_[...,None])*B_)/np.maximum(a_,.15)[...,None],0,1),L); fl=G(film/255.,.6)
    base=np.array([.0125,.0118,.0118])                                             # matte black film, linear BGR
    f=(fit/np.median(fit[film>0]))[...,None]*base; f*=(1+.05*cv2.GaussianBlur(np.random.default_rng(1).normal(size=(H,WW)).astype(np.float32),(0,0),1.1)*3)[...,None]
    for i in range(1,n): X=xr-i*(wid-ov); s=np.zeros((H,WW),np.uint8); cv2.line(s,tuple(np.int32(px(X,yt))),tuple(np.int32(px(X,yb))),255,1,cv2.LINE_AA); f*=(1+.55*s.astype(np.float32)/255)[...,None]
    # the sign: rendered with and without on the same dark board; the ratio goes on the film
    SG=sys.argv[5] if len(sys.argv)>5 else 'whole2'; import json; Q=json.load(open(D+f's/{SG}.json')) if SG!='whole2' else None; BB=Q['board'] if Q else [-380,-385,380,255]; OUT='projects/studio_wall/Wall-'+('black-film-and-sign' if not Q else SG.replace('side_','side-by-side-')); SZ='1900x1640' if not Q else '%dx%d'%((BB[2]-BB[0])*2.5,(BB[3]-BB[1])*2.5+40)
    Z=np.load(D+f's/{SG}.npz'); lab=Z['l']; np.savez(D+'s/board.npz',v=Z['v'],f=Z['f'][lab==4],l=lab[lab==4])
    for nm in (SG,'board'): subprocess.run([sys.executable,'scripts/quick_render.py',D+f's/r_{nm}',D+f's/{nm}.npz','--pal','#17171A,#4C2C21,#EFC13A,#F4F4F2,#2F3035','--shot','front:0','--size',SZ],check=True,capture_output=True)
    r1,r0=[cv2.imread(D+f's/r_{nm}_front.png').astype(np.float32)/255 for nm in (SG,'board')]
    g0=cv2.cvtColor((r0*255).astype(np.uint8),cv2.COLOR_BGR2GRAY); cn=max(cv2.findContours((g0<110).astype(np.uint8)*255,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); p=cv2.approxPolyDP(cn,.02*cv2.arcLength(cn,True),True).reshape(-1,2).astype(np.float32); print('board corners',p.tolist()); assert len(p)==4
    p=p[np.argsort(p[:,1])]; tl,tr=p[:2][np.argsort(p[:2,0])]; bl,br=p[2:][np.argsort(p[2:,0])]
    cx=(xl+xr)/2-(60 if not Q else (BB[0]+BB[2])/2); cy=float(sys.argv[2]) if len(sys.argv)>2 else 395.                 # middle of the big Y on the wall; the board reaches 380 left/right, 255 up, 385 down of it
    print('on the film: A is %.0f mm from its left edge, %.0f mm under its top; left tip of the Y %.0f mm from the left edge; end of the word %.0f mm from the right edge'%(cx-113-xl,yt-cy-104,cx+(Q['Y'][0] if Q else -175)-xl,xr-cx-(Q['W'][2]+Q['dx'] if Q else 250)))
    dst=np.array([px(cx+BB[0],cy+BB[3]),px(cx+BB[2],cy+BB[3]),px(cx+BB[2],cy+BB[1]),px(cx+BB[0],cy+BB[1])],np.float32); M=cv2.getPerspectiveTransform(np.array([tl,tr,br,bl],np.float32),dst)
    ra=(lin(r1)+1e-4)/(lin(r0)+1e-4); ed=np.zeros(r1.shape[:2],np.uint8); cv2.fillPoly(ed,[np.int32([tl,tr,br,bl])],1); ed=cv2.GaussianBlur(cv2.erode(ed,np.ones((41,41))).astype(np.float32),(0,0),8)[...,None] if Q else 1.; ra=(1+(ra-1)*ed).astype(np.float32); ra=cv2.warpPerspective(ra,M,(WW,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=(1,1,1))
    # gold, brown, white: the real plastic (measured in his photo of the printed arm: gold / white = #F0CD3F on white) in the light that falls on this wall; the render gives only the shading
    hc=cv2.cvtColor((r1*255).astype(np.uint8),cv2.COLOR_BGR2HSV); hh,ss,vv=[hc[...,i].astype(int) for i in range(3)]; col=lambda h:lin(np.array([int(h[i:i+2],16) for i in (5,3,1)])/255.); lum=lin(r1).mean(2)
    yy1=np.arange(r1.shape[0])[:,None]+0*hh; ysplit=(tl[1]+(bl[1]-tl[1])*(255+185)/640); gold=(ss>120)&(vv>90)&(hh>12)&(hh<35); big=yy1<ysplit if not Q else np.arange(r1.shape[1])[None]+0*hh<tl[0]+(tr[0]-tl[0])*(Q['split_x']-BB[0])/(BB[2]-BB[0]); big=big if not Q or 'foot' not in SG else big|(yy1<tl[1]+(bl[1]-tl[1])*(BB[3]-Q['W'][3]-Q['dy']-8)/(BB[3]-BB[1])); kinds=((gold&big,'#EFC13A'),(gold&~big,'#EDBF22'),((ss<40)&(vv>150),'#F1F1EE'),((ss>40)&(vv<=110)&(vv>40)&((hh<14)|(hh>165)),'#533A33'))
    obj=np.zeros_like(r1); mk=np.zeros(r1.shape[:2],np.float32); inside=np.zeros(r1.shape[:2],np.uint8); cv2.fillPoly(inside,[np.int32([tl,tr,br,bl])],1); inside=cv2.erode(inside,np.ones((15,15)))
    for k,h in kinds:
        k=k&(inside>0); print(h,int(k.sum()),'px'); sh=lum/max(np.median(lum[k]),1e-6); obj[k]=(np.clip(sh,.25,1.35)[...,None]*col(h))[k]; mk[k]=1
    obj,mk=[cv2.GaussianBlur(a,(0,0),.9) for a in (obj,mk)]; mv=cv2.warpPerspective(mk,M,(WW,H),flags=cv2.INTER_AREA); ob=cv2.warpPerspective(obj,M,(WW,H),flags=cv2.INTER_AREA)
    ill=fit/.66; sheen=1+.10*np.clip((xx-px(cx,cy)[0])/(-260*S*K),-1,1)+.05*np.clip((px(cx,cy)[1]-yy)/(300*S*K),-1,1)                                   # cream wall = 0.66; silk is a little brighter toward the window (left) and the ceiling
    f0=f
    f=f*np.minimum(ra,1)*(1-mv[...,None])+ob*(ill*sheen)[...,None]
    w0=fit[...,None]*np.median(L[ok]/fit[ok][:,None],0); Lw=np.where(((post>0)&(film==0))[...,None],w0,L)
    o=Lw*(1-fl[...,None])+fl[...,None]*(a_[...,None]*Lf+(1-a_[...,None])*f); s=np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); out=(s.clip(0,1)*255+.5).astype(np.uint8); cv2.imwrite(D+'s/film.png',out); cv2.imwrite(OUT+'.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,92])
    # close-up, three times finer: only film and sign in this window
    z=3 if not Q else 2; bx=[int(v*K) for v in (590,1040,650,1138)] if not Q else [int(v) for v in (dst[:,0].min(),dst[:,0].max(),dst[:,1].min(),dst[:,1].max())]; T=np.array([[z,0,-z*bx[0]+(z-1)/2],[0,z,-z*bx[2]+(z-1)/2],[0,0,1.]])@M; sz=((bx[1]-bx[0])*z,(bx[3]-bx[2])*z); up=lambda a:cv2.resize(a[bx[2]:bx[3],bx[0]:bx[1]].astype(np.float32),sz,interpolation=cv2.INTER_CUBIC); wp=lambda a,b=0:cv2.warpPerspective(a,T,sz,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(b,b,b))
    rr=1+((lin(r1)+1e-4)/(lin(r0)+1e-4)-1)*ed; mm=wp(mk)[...,None]; c=up(f0)*np.minimum(wp(rr.astype(np.float32),1),1)*(1-mm)+wp(obj)*up(ill*sheen)[...,None]; s=np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-6,None)**(1/2.4)-.055); cv2.imwrite('projects/studio_wall/Wall-sign-close-up.jpg' if not Q else OUT+'-close-up.jpg',(s.clip(0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,92])
