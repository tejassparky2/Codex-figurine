"""More ideas for the wall (owner 2026-12-27: "Also give some different ideas"): figures of sitters/wall_builders_v1.png + wall_fun_v1.png on the straight front view.  -> Wall-idea-builders.jpg, Wall-idea-fun.jpg (local)"""
import numpy as np,cv2,sys; sys.path.insert(0,'projects/studio_wall/w'); import front6cam as C
s=2.4; X0,X1,Y0,Y1=8.,1409.,14.,1087.; W,H=int((X1-X0)*s),int((Y1-Y0)*s); a=cv2.imread('projects/studio_wall/w/s/p6x4.png'); k=a.shape[1]/1160.; c=np.array([[X0,Y0],[X1,Y0],[X1,Y1],[X0,Y1]]); src=((C.pr(C.q,c[:,0],c[:,1])-[0,220])*k).astype(np.float32); T=cv2.getPerspectiveTransform(src,np.float32([[0,0],[W,0],[W,H],[0,H]])); im=cv2.warpPerspective(a,T,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/255
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); enc=lambda o:np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); BASE=lin(im); col=lambda h:lin(np.array([int(h[i:i+2],16) for i in(5,3,1)])/255.)
def art(n):
    A=cv2.imread(f'projects/studio_wall/sitters/{n}.png').astype(np.float32)/255; g=A[...,1]-np.maximum(A[...,0],A[...,2]); al=1-np.clip((g-.06)/.22,0,1); al=cv2.GaussianBlur(cv2.erode(al,np.ones((3,3))),(0,0),.7); A[...,1]=np.minimum(A[...,1],np.maximum(A[...,0],A[...,2])+.02); return A,al
AR={'b':art('wall_builders_v1'),'f':art('wall_fun_v1')}
def rope(A,al,x0,x1,n):                       # the drawn rope goes on upwards: its own twist repeated
    st=A[:150,x0:x1].mean((1,2)); st=st-st.mean(); ac=[(st[:-p]*st[p:]).sum()/(150-p) for p in range(18,70)]; p=18+int(np.argmax(ac)); r=np.ceil(n/p).astype(int); return np.tile(A[:p,x0:x1],(r,1,1))[-n:],np.tile(al[:p,x0:x1],(r,1))[-n:]
def shade(L,m,dx,dy,b,q): m=cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,dx*s],[0,1,dy*s]]),(W,H)),(0,0),b*s); return L*(1-q*m)[...,None]
def ledge(L,x0,x1,y):
    m=np.zeros((H,W),np.float32); m[int((y-Y0)*s):int((y+12-Y0)*s),int((x0-X0)*s):int((x1-X0)*s)]=1; L=shade(L,m,12,20,9,.75); L=L*(1-m[...,None])+col('#DDAE27')*m[...,None]; m[int((y+2.2-Y0)*s):]=0; return L*(1-m[...,None])+col('#F2CD58')*m[...,None]
def put(L,src,box,px,mm,at,flip=False,ropes=(),up=0):   # px = point in the picture that lands on the wall point `at`; mm per picture pixel
    A,al=AR[src]; x0,x1,y0,y1=box; c,m=A[y0:y1,x0:x1].copy(),al[y0:y1,x0:x1].copy(); u,v=px[0]-x0,px[1]-y0
    if up:
        cc=np.zeros((up,x1-x0,3),np.float32); mm_=np.zeros((up,x1-x0),np.float32)
        for a,b in ropes: rc,rm=rope(A,al,a,b,up); cc[:,a-x0:b-x0]=rc; mm_[:,a-x0:b-x0]=rm
        c=np.vstack([cc,c]); m=np.vstack([mm_,m]); v+=up
    if flip: c=c[:,::-1]; m=m[:,::-1]; u=c.shape[1]-u
    f=mm*s; M=np.float32([[f,0,(at[0]-X0)*s-u*f],[0,f,(at[1]-Y0)*s-v*f]]); g=max(1.,1/f); cp,mp=cv2.GaussianBlur((lin(c)*m[...,None]).astype(np.float32),(0,0),.42*g),cv2.GaussianBlur(m.astype(np.float32),(0,0),.42*g); mw=cv2.warpAffine(mp,M,(W,H),flags=cv2.INTER_LINEAR); cw=cv2.warpAffine(cp,M,(W,H),flags=cv2.INTER_LINEAR); L=shade(L,mw,13,11,8,.55); return L*(1-mw[...,None])+cw*.9
def save(L,n): cv2.imwrite(f'projects/studio_wall/Wall-idea-{n}.jpg',(enc(L).clip(0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,91])
# 1 builders finishing the logo
L=ledge(BASE.copy(),1086,1232,1012); L=put(L,'b',(1070,1536,290,975),(1290,955),.216,(604,488)); L=put(L,'b',(520,1040,0,790),(735,290),.26,(1222,440),True,((712,748),),1700); L=put(L,'b',(0,470,40,985),(235,962),.262,(1160,1012)); save(L,'builders')
# 2 having fun on the logo
L=put(BASE.copy(),'f',(1175,1536,300,565),(1345,533),.31,(374,486)); L=put(L,'f',(790,1160,330,680),(975,536),.31,(603,488)); L=put(L,'f',(505,765,225,825),(630,245),.27,(484,826)); L=put(L,'f',(0,485,0,910),(230,690),.247,(1215,385),False,((36,66),(396,420)),1300); save(L,'fun')
