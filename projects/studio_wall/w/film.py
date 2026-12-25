"""Black film rolls + the sign in the owner's tall photo (w/photo2_local.jpg, 2026-12-25).  Points measured in a 1500 px wide copy.  Scale: poster width taken as 12 inch (305 mm); 13 x 19 inch posters would make everything 8 % bigger."""
import numpy as np,cv2,subprocess,sys,trimesh
D='projects/studio_wall/w/'; im=cv2.imread(D+'photo2_local.jpg'); K=im.shape[1]/1500; H,WW=im.shape[:2]
S,C,U0=.7442,3.25e-5,787.6                                                       # px per mm at the joint of the posters, perspective, that joint
ux=lambda X:U0+S*X/(1+C*X); Xu=lambda u:(u-U0)/(S-C*(u-U0)); YH=1150.               # height of the eye line in the picture (level lines are level there)
def px(X,Y): return np.array([ux(X),YH-S*Y/(1+C*X)])*K                             # wall mm (X from that joint, Y up from the eye line) -> pixel of the photo
Yu=lambda u,v:(YH-v)*(1+C*Xu(u))/S
if __name__=='__main__':
    print('window frame - corner %.0f mm'%(Xu(1311)-Xu(330)),'| end of the curtain rod - corner %.0f mm'%(Xu(1307)-Xu(412)),'| under the socket - table top %.0f mm'%(Yu(609,520)-Yu(700,1700)),'| beam - table %.0f mm'%(Yu(609,372)-Yu(700,1700)))
    n,wid,hei,ov=int(sys.argv[1]),int(sys.argv[3]) if len(sys.argv)>3 else 300,1520,5; xr=Xu(1307)-2; xl=xr-(n*wid-(n-1)*ov); yt=Yu(609,524); yb=yt-hei; print('film: %d rolls = %.0f mm wide'%(n,xr-xl),'left edge px',round(ux(xl)),'bottom px',(px(0,yb)/K).round())
    lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); L=lin(im.astype(np.float32)/255)
    q=np.array([px(xl,yt),px(xr,yt),px(xr,yb),px(xl,yb)],np.float32); film=np.zeros((H,WW),np.uint8); cv2.fillPoly(film,[np.int32((q*16).round())],255,cv2.LINE_AA,4)
    # wall light: a smooth surface through clean wall pixels
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); wall=(hsv[...,1]<34)&(hsv[...,2]>105); post=np.zeros_like(film); cv2.rectangle(post,tuple(int(v*K) for v in (545,822)),tuple(int(v*K) for v in (1025,1190)),255,-1)
    yy,xx=np.mgrid[0:H,0:WW]; ok=wall&(post==0)&(film>0)&(yy<1120*K); A=lambda x,y:np.stack([np.ones_like(x),x,y,x*y,x*x,y*y,x*x*y,x*y*y],-1); nx,ny=xx/WW-.5,yy/H-.5; g=cv2.GaussianBlur(L.mean(2),(0,0),3)
    idx=np.argwhere(ok)[::97]; a,b=idx[:,0],idx[:,1]; c=np.linalg.lstsq(A(nx[a,b],ny[a,b]),np.log(g[a,b]),rcond=None)[0]; fit=np.exp(A(nx,ny)@c); fit=np.clip(fit,*np.percentile(g[ok],[1,99]))
    # what stands in front of the wall
    m=np.full((H,WW),cv2.GC_PR_BGD,np.uint8); m[:int(1105*K)]=cv2.GC_BGD; dark=(hsv[...,2]<88)|(hsv[...,1]>70); m[dark]=cv2.GC_PR_FGD
    P=lambda *p:np.int32([[round(x*K),round(y*K)] for x,y in p])
    for p in (P((150,1230),(300,1225),(320,1290),(300,1360),(180,1370)),P((400,1250),(520,1240),(530,1330),(480,1380),(400,1370)),P((570,1575),(860,1575),(885,2000),(560,2000)),P((950,1385),(1300,1385),(1480,1500),(1480,1990),(1010,1990),(1040,1500)),P((165,1410),(480,1410),(480,1430),(165,1430)),P((445,1440),(480,1440),(480,1700),(445,1700)),P((900,1480),(975,1480),(975,1620),(905,1620)),P((925,1700),(965,1700),(965,1840),(925,1840))): cv2.fillPoly(m,[p],cv2.GC_FGD)
    for p in (P((560,1200),(900,1200),(880,1400),(560,1540)),P((560,1380),(870,1400),(860,1540),(530,1540)),P((1262,1200),(1300,1200),(1300,1340),(1262,1340))): cv2.fillPoly(m,[p],cv2.GC_BGD)
    m[post>0]=cv2.GC_BGD; x0,x1,y0,y1=[int(v*K) for v in (300,1420,1060,1760)]; sub=m[y0:y1,x0:x1].copy(); cv2.grabCut(im[y0:y1,x0:x1],sub,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK)
    front=np.zeros((H,WW),np.uint8); front[y0:y1,x0:x1]=np.where((sub==1)|(sub==3),255,0); cv2.imwrite(D+'s/front.png',front)
    al=(film.astype(np.float32)/255)*(1-cv2.GaussianBlur(front,(0,0),.8).astype(np.float32)/255); al=cv2.GaussianBlur(al,(0,0),.6)[...,None]
    base=np.array([.0125,.0118,.0118])                                             # matte black film, linear BGR
    f=(fit/np.median(fit[film>0]))[...,None]*base; f*=(1+.05*cv2.GaussianBlur(np.random.default_rng(1).normal(size=(H,WW)).astype(np.float32),(0,0),1.1)*3)[...,None]
    for i in range(1,n): X=xr-i*(wid-ov); s=np.zeros((H,WW),np.uint8); cv2.line(s,tuple(np.int32(px(X,yt))),tuple(np.int32(px(X,yb))),255,1,cv2.LINE_AA); f*=(1+.55*s.astype(np.float32)/255)[...,None]
    # the sign: rendered with and without on the same dark board; the ratio goes on the film
    Z=np.load(D+'s/whole2.npz'); lab=Z['l']; np.savez(D+'s/board.npz',v=Z['v'],f=Z['f'][lab==4],l=lab[lab==4])
    for nm in ('whole2','board'): subprocess.run([sys.executable,'scripts/quick_render.py',D+f's/r_{nm}',D+f's/{nm}.npz','--pal','#17171A,#4C2C21,#D9A62E,#F4F4F2,#2F3035','--shot','front:0','--size','1900x1640'],check=True,capture_output=True)
    r1,r0=[cv2.imread(D+f's/r_{nm}_front.png').astype(np.float32)/255 for nm in ('whole2','board')]
    g0=cv2.cvtColor((r0*255).astype(np.uint8),cv2.COLOR_BGR2GRAY); cn=max(cv2.findContours((g0<110).astype(np.uint8)*255,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); p=cv2.approxPolyDP(cn,.02*cv2.arcLength(cn,True),True).reshape(-1,2).astype(np.float32); print('board corners',p.tolist()); assert len(p)==4
    p=p[np.argsort(p[:,1])]; tl,tr=p[:2][np.argsort(p[:2,0])]; bl,br=p[2:][np.argsort(p[2:,0])]
    cx=(xl+xr)/2-60; cy=float(sys.argv[2]) if len(sys.argv)>2 else 395.                 # middle of the big Y on the wall; the board reaches 380 left/right, 255 up, 385 down of it
    dst=np.array([px(cx-380,cy+255),px(cx+380,cy+255),px(cx+380,cy-385),px(cx-380,cy-385)],np.float32); M=cv2.getPerspectiveTransform(np.array([tl,tr,br,bl],np.float32),dst)
    ra=(lin(r1)+1e-4)/(lin(r0)+1e-4); ra=cv2.warpPerspective(ra,M,(WW,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=(1,1,1))
    alb=lin(np.array([0x35,0x30,0x2F])/255.); obj=ra*alb*(fit/.60)[...,None]*1.1; mk=np.clip((ra.max(2)-1.15)/.35,0,1)[...,None]; mk=cv2.warpPerspective(np.ones(r1.shape[:2],np.float32),M,(WW,H))[...,None]*mk; f=f*np.minimum(ra,1)*(1-mk)+obj*mk      # shadow and black parts: ratio on the film; gold, brown, white: their own colour in the light of the wall
    w0=fit[...,None]*np.median(L[ok]/fit[ok][:,None],0); Lw=np.where(((post>0)&(film==0))[...,None],w0,L); o=Lw*(1-al)+f*al; s=np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); out=(s.clip(0,1)*255+.5).astype(np.uint8); cv2.imwrite(D+'s/film.png',out); cv2.imwrite('projects/studio_wall/Wall-black-film-and-sign.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,90])
