"""Wall + printer figures of real people on the owner's room photo (28 Dec 2026).  Art: sitters/wall_real_v2_local.png, printer_buddies_v1_local.png (green), camera w/s/cam5.json (hc_cam.py).
-> Wall-real-people.jpg, Wall-real-people-figures.jpg (both local: his room, real people)"""
import cv2,json,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageOps
R='projects/studio_wall/'; NAMES='2  '+(open(R+'w/couple_name_local.txt').read().strip()); q=np.array(json.load(open(R+'w/s/cam5.json'))['q']); im=cv2.cvtColor(np.array(ImageOps.exif_transpose(Image.open(R+'w/done_local.jpg')).convert('RGB')),cv2.COLOR_RGB2BGR); H,W=im.shape[:2]; K=W/1500.
def pr(X,Y,o=0.): M=cv2.Rodrigues(q[:3])[0]; X,Y=np.broadcast_arrays(np.asarray(X,float),np.asarray(Y,float)); c=M@np.stack([X-650,Y-600,-np.broadcast_to(np.asarray(o,float),X.shape)])+q[3:6,None]; return np.stack([q[6]*c[0]/c[2]+750,q[6]*c[1]/c[2]+1000],-1)*K
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); enc=lambda o:np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); L=lin(im.astype(np.float32)/255)
def art(n):
    A=cv2.imread(R+f'sitters/{n}.png').astype(np.float32)/255; g=A[...,1]-np.maximum(A[...,0],A[...,2]); al=1-np.clip((g-.06)/.22,0,1); al=cv2.GaussianBlur(cv2.erode(al,np.ones((3,3))),(0,0),.7); A[...,1]=np.minimum(A[...,1],np.maximum(A[...,0],A[...,2])+.02); return A,al
WA,PA=art('wall_real_v2_local'),art('printer_buddies_v1_local')

def nozzle(k=6):                                                # front view of a printed hot end (block 116 x 106 mm hides the old plate) from its height map, k px per mm
    X,Y=np.meshgrid(np.arange(-64,64,1/k),np.arange(118,-152,-1/k)); Z=np.zeros_like(X); C=np.zeros(X.shape+(3,)); hexc=lambda h:np.array([int(h[i:i+2],16) for i in(5,3,1)])/255.
    SI,GO,DK=hexc('#B9BDC2'),hexc('#E2AE22'),hexc('#26282B')
    def add(d,top,col,bev=3.): z=top-bev+np.sqrt(np.clip(1-(1-np.clip(d,0,bev)/bev)**2,0,1))*bev; m=(d>0)&(z>Z); Z[m]=z[m]; C[m]=col
    rr=lambda cx,cy,w,h,r:r-np.hypot(np.maximum(abs(X-cx)-w/2+r,0),np.maximum(abs(Y-cy)-h/2+r,0))-np.minimum(np.maximum(abs(X-cx)-w/2+r,abs(Y-cy)-h/2+r),0)
    add(rr(0,82,40,62,3),15,DK)
    for i in range(6): add(rr(0,59+i*9.6,84,5.6,2.6),24,SI,2.6)
    add(rr(0,0,116,106,10),27,SI,5); add(rr(0,0,98,88,6),25.5,SI,.01); inn=rr(0,0,98,88,6); Z[(inn>0)&(inn<1.6)]-=1.6
    for cx,cy in((-44,-39),(44,-39),(-44,39),(44,39)): add(6-np.hypot(X-cx,Y-cy),29,DK,1.5)
    s=np.hypot(X,Y-4); add(24-s,30,DK,2); add(19-s,29.5,GO,.01); Z[(s<19)]=30-(s[s<19]<17)*1.2; C[s<19]=GO
    for a,b in(((-9,14),(0,3)),((9,14),(0,3)),((0,3),(0,-9))):   # the Y in the dial
        a,b=np.array(a,float),np.array(b,float); u=np.clip(((X-a[0])*(b-a)[0]+(Y-a[1])*(b-a)[1])/((b-a)**2).sum(),0,1); add(3.4-np.hypot(X-a[0]-u*(b-a)[0],Y-a[1]-u*(b-a)[1]),32,DK,1)
    f=np.interp(np.abs(X),[0,14,14.2,27],[24,24,23.5,10]); m=(abs(X)<27)&(Y<-51)&(Y>-68); Z[m]=np.maximum(Z[m],f[m]); C[m]=GO
    w=np.interp(-Y,[68,72,100,104],[21,21,6,5]); m=(Y<=-68)&(Y>-104)&(abs(X)<w); Z[m]=4+np.sqrt(np.clip(w[m]**2-X[m]**2,0,None)); C[m]=GO
    m=(Y<=-102)&(Y>-146)&(np.hypot(X,np.minimum(Y+142,0))<3.6); Z[m]=np.maximum(Z[m],6+np.sqrt(np.clip(3.6**2-X[m]**2,0,None))); C[m]=hexc('#F0C437')
    al=(Z>.5).astype(np.float32); Zs=cv2.GaussianBlur(Z,(0,0),1.2); gx,gy=np.gradient(Zs,1/k,axis=1),-np.gradient(Zs,1/k,axis=0); n=np.stack([-gx,-gy,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); l=np.array([-.35,.62,.7]); l/=np.linalg.norm(l); h=l+[0,0,1]; h/=np.linalg.norm(h)
    sh=.34+.72*np.clip(n@l,0,1); sp=.35*np.clip(n@h,0,1)**28; ao=np.clip(1-(cv2.GaussianBlur(Z,(0,0),2.2*k)-Z)/38,.55,1); c=enc((lin(C)*(sh*ao)[...,None]+sp[...,None]).clip(0,1)); return c.astype(np.float32),cv2.GaussianBlur(al,(0,0),.8)
NA=nozzle(); nk=6
def paste(L,A,box,quad,light=.62,sh=(10,16,9,.7)):       # quad = where the box corners tl tr br bl land in the photo
    c,m=A; x0,y0,x1,y1=box; c,m=c[y0:y1,x0:x1],m[y0:y1,x0:x1]; quad=np.float32(quad); f=np.linalg.norm(quad[1]-quad[0])/(x1-x0); b=max(.3,.42/f); src=np.float32([[0,0],[x1-x0,0],[x1-x0,y1-y0],[0,y1-y0]]); T=cv2.getPerspectiveTransform(src,quad)
    cp=cv2.GaussianBlur((lin(c)*m[...,None]).astype(np.float32),(0,0),b); mp=cv2.GaussianBlur(m.astype(np.float32),(0,0),b); cw,mw=cv2.warpPerspective(cp,T,(W,H)),cv2.warpPerspective(mp,T,(W,H))
    if sh: s=cv2.GaussianBlur(cv2.warpAffine(mw,np.float32([[1,0,sh[0]],[0,1,sh[1]]]),(W,H)),(0,0),sh[2]); L=L*(1-sh[3]*s*(1-mw))[...,None]
    return L*(1-mw)[...,None]+cw*light
def wall(box,px,mm,at,o): x0,y0,x1,y1=box; return pr([at[0]+(x-px[0])*mm for x in(x0,x1,x1,x0)],[at[1]+(y-px[1])*mm for y in(y0,y0,y1,y1)],o)
hx,hy=float(q[7]),float(q[8])
b=(0,0,NA[1].shape[1],NA[1].shape[0]); L=paste(L,NA,b,wall(b,(64*nk,118*nk),1/nk,(388,163),24.),.72)      # block over the plate 344-442 x 119-211
b=(100,250,670,785); L=paste(L,WA,b,wall(b,(382,751),.172,(hx-103,hy-168),34.))
sx,sy=755.,1000.                                               # ledge 170 x 12 mm, 60 deep, gold
for o,col,y0,y1 in((60.,'#DDAE27',0,12),(60.,'#F2CD58',0,2.2)):
    P=pr([sx-88,sx+88,sx+88,sx-88],[sy+y0,sy+y0,sy+y1,sy+y1],o); m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[np.round(P*16).astype(np.int32)],1.,cv2.LINE_AA,4); s=cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,9],[0,1,16]]),(W,H)),(0,0),8); L=L*(1-.7*s*(1-m))[...,None] if y1>5 else L; cc=lin(np.array([int(col[i:i+2],16) for i in(5,3,1)])/255.)*.62; L=L*(1-m)[...,None]+cc*m[...,None]
b=(840,15,1485,1015); L=paste(L,WA,b,wall(b,(1162,712),.205,(sx,sy),66.))
def flat(box,px,s,at,kx=1.,tilt=0.): x0,y0,x1,y1=box; return [(at[0]+(x-px[0])*s*kx,at[1]+(y-px[1])*s+(x-px[0])*s*tilt) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
b=(78,25,550,1000); L=paste(L,PA,b,flat(b,(320,735),.15,(1449,1339),.93,-.07),.78,(4,5,4,.45))
b=(725,190,1465,735); L=paste(L,PA,b,flat(b,(1095,724),.165,(196,1137)),.72,(3,5,4,.4))
out=(enc(L).clip(0,1)*255+.5).astype(np.uint8); P=Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB)); d=ImageDraw.Draw(P); F=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',n); c=pr([1222.],[318.])[0]; r=94
for a in range(0,360,20): d.arc((c[0]-r,c[1]-r,c[0]+r,c[1]+r),a,a+11,fill=(235,235,235),width=4)
d.multiline_text(tuple(c),'You + Mom\non the swing\n(need her photo)',font=F(19),fill=(240,240,240),anchor='mm',align='center'); P.save(R+'Wall-real-people.jpg',quality=93)
# the figures big, on light grey
S=Image.new('RGB',(2200,1500),(236,236,238)); d=ImageDraw.Draw(S)
for A,b,x,y,h,t in((WA,(100,250,670,785),60,190,470,'1  You, on the Y'),(WA,(840,15,1485,1015),770,120,830,''+NAMES+', on the ledge'),(PA,(78,25,550,1000),1540,120,830,'3  You, on the U1'),(PA,(725,190,1465,735),60,900,480,'4  You, on the A1'),(NA,(0,0,NA[1].shape[1],NA[1].shape[0]),1050,1030,380,'5  Printer nozzle, hides the old plate')):
    c,m=A; x0,y0,x1,y1=b; c=(c[y0:y1,x0:x1]*255).clip(0,255).astype(np.uint8)[...,::-1]; m=(m[y0:y1,x0:x1]*255).astype(np.uint8); w=int((x1-x0)*h/(y1-y0)); S.paste(Image.fromarray(c.copy()).resize((w,h),3),(x,y),Image.fromarray(m).resize((w,h),3)); d.text((x+w/2,y+h+38),t,font=F(38),fill=(35,35,38),anchor='mm')
S.crop((0,60,2130,1490)).save(R+'Wall-real-people-figures.jpg',quality=93)
