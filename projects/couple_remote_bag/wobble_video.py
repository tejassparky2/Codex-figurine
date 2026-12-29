"""wobble_video.py : owner 29 Dec ~18:10 "Won't it looks odd when half hair stays and half wobbles?" -> decided: ALL hair is one piece with the head (wobble/long_hair_check.py); the finished picture moving.
Drawn from the picture layers (not a 3D simulation).  -> renders/Wobble-hair-video.mp4 + look strip"""
import cv2, numpy as np, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
J='projects/couple_remote_bag/'; W,H=1024,1535; c=cv2.resize(cv2.imread(J+'art/long_cut.png',-1),(W,H),interpolation=cv2.INTER_AREA); bg=cv2.imread(J+'art/long_bg.png'); yy,xx=np.mgrid[:H,:W].astype('f4')
a_=(c[...,3]>60).astype('u1'); n,L=cv2.connectedComponents(cv2.erode(a_,np.ones((3,3),'u1'))); w0,m0=L==L[750,300],L==L[700,700]
if L[750,300]==L[700,700]: w0=(L>0)&(xx<500+np.clip(yy-560,0,60)*.4)&(yy>300); m0=(L>0)&~w0
dw,dm=(cv2.distanceTransform((~m).astype('u1'),cv2.DIST_L2,5) for m in (w0,m0)); her=(a_>0)&(dw<=dm)&(yy>300); him=(a_>0)&~her
rgb=c[...,2::-1].astype(int); r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]; mx=c[...,:3].max(2).astype(int); mn=c[...,:3].min(2).astype(int); skin=(r-b>45)&(r>150); red=(r-g>70)&(g<90); cand=her&(mx<125)&(mx-mn<45)&(yy>560)&(yy<780)&(xx<260); nq,Lq=cv2.connectedComponents(cv2.erode(cand.astype('u1'),np.ones((3,3),'u1'))); phone=cv2.dilate((Lq==Lq[660,118]).astype('u1'),np.ones((5,5),'u1'))>0
dark=her&(mx<120)&(mx-mn<45)&~phone; dark&=~((yy>870)|((xx>300)&(xx<480)&(yy>700)&(mx-mn>18)))
seam=649+5*np.sin(xx/13.); face=(yy<654-((xx-338)/60)**2*16); head=her&~phone&(yy<seam)&~((xx>302)&(xx<386)&(yy>640)&skin&~face); body=her&~head
A=lambda m,s=.7: cv2.GaussianBlur(m.astype('f4'),(0,0),s)*np.minimum(1,c[...,3]/255.+.0)
col=c[...,:3].astype('f4')
def comp(out,m,color,M=None):
    if M is not None: m=cv2.warpAffine(m,M,(W,H),flags=1); color=cv2.warpAffine(color,M,(W,H),flags=1,borderMode=cv2.BORDER_REPLICATE)
    m=m[...,None]; return out*(1-m)+color*m
def rot(p,ang,push,sh):      # lean ang degrees about the spring, small sideways push, sh = place in the finished picture
    M=cv2.getRotationMatrix2D(p,-ang,1.); M[0,2]+=push+sh; return M
SH,SM=-27.,24.; T=lambda s:np.float32([[1,0,s],[0,1,0]])
# lower hair goes up inside the upper hair (3 mm narrower), so nothing white shows through
up=((yy>seam-26)&(yy<=seam+2)&her&~phone&~skin); up=cv2.erode(up.astype('u1'),np.ones((1,29),'u1'))>0; up|=(yy>seam-26)&(yy<seam+2)&(xx>200)&(xx<478)&~((xx>300)&(xx<388)); hairc=np.full_like(col,0); hairc[:]=(30,33,34)
# all hair as one piece: silhouette filled behind arms and dress, straight across where an arm hides its edge
full=np.zeros((H,W),bool); lx=np.full(H,np.nan); rx=np.full(H,np.nan)
hair=cv2.morphologyEx((dark&~phone).astype('u1'),cv2.MORPH_OPEN,np.ones((5,5),'u1'))>0
for y in range(600,858):
    x=np.flatnonzero(hair[y]&(xx[y]>150)&(xx[y]<545))
    if len(x)<3: continue
    lx[y]=x[0] if x[0]<215 else np.nan; rx[y]=x[-1] if x[-1]>455 else np.nan
ys=np.arange(H); fi=lambda v:cv2.GaussianBlur(np.interp(ys,ys[~np.isnan(v)],v[~np.isnan(v)])[None].astype('f4'),(0,0),1.5)[0]; l_,r_=fi(lx),fi(rx)
bot=857-34*(np.clip(247-xx,0,99)/72)**2; full=(yy>600)&(yy<bot)&(xx>=l_[:,None])&(xx<=r_[:,None])&(yy<np.where(xx>440,848,900)); full|=hair&(yy>600); full=cv2.morphologyEx(full.astype('u1'),cv2.MORPH_CLOSE,np.ones((7,7),'u1'))>0
near=cv2.inpaint(c[...,:3],((~hair)&cv2.dilate(full.astype('u1'),np.ones((9,9),'u1')).astype(bool)).astype('u1'),3,cv2.INPAINT_TELEA).astype('f4'); near=np.where((near.max(2)>95)[...,None],hairc,near); fullc=np.where(hair[...,None],col,cv2.GaussianBlur(near,(0,0),2))
hm=him&(xx>583)&(yy<516); hm&=~((yy>498)&(xx>640)&(xx<765)&(mx>95)); hm|=him&(xx>745)&(yy<535)&(mx<=95); bm=him&~hm; neckm=him&(yy>500)&(yy<530)&(xx>650)&(xx<752)&skin; bm|=neckm
neck=((yy>636)&(yy<668)&(xx>313+np.clip(662-yy,0,40)*.15)&(xx<371-np.clip(662-yy,0,40)*.15)).astype('f4'); neck=cv2.GaussianBlur(neck,(0,0),1.0); neckc=np.zeros_like(col); neckc[:]=np.median(col[(yy>660)&(yy<676)&(xx>320)&(xx<368)],0)*.93
LA=dict(body=A(body),head=A(head),up=cv2.GaussianBlur(up.astype('f4'),(0,0),1.2),nohair=A(body&~(cv2.dilate((hair&(yy>600)).astype('u1'),np.ones((3,3),'u1'))>0),1.1),full=cv2.GaussianBlur(full.astype('f4'),(0,0),.8),hb=A(bm),hh=A(hm))
LA['nohair']=LA['nohair']*cv2.GaussianBlur((~(cv2.dilate(((mx>185)&(mx-mn<40)&her&(((xx>425)&(xx<505)&(yy>765)&(yy<850))|((xx>165)&(xx<240)&(yy>795)&(yy<850)))).astype('u1'),np.ones((5,5),'u1'))>0)).astype('f4'),(0,0),.7)      # white rests of the old background
np.savez(J+'art/long_layers.npz',full=LA['full'],fullc=fullc.astype('u1'),head=LA['head'],nohair=LA['nohair'],neck=neck,neckc=neckc.astype('u1'),col=col.astype('u1'))
edge=cv2.GaussianBlur(((yy>seam-1)&(yy<seam+7)&her&~phone&~skin&~red).astype('f4'),(0,0),2.2)*.55      # shadow under the upper hair
def frame(kind,ah,am):
    out=bg.astype('f4'); out=comp(out,LA['hb'],col,T(SM)); out=comp(out,LA['hh'],col,rot((702,512),am,am*.55,SM)); Mh=rot((343,664),ah,ah*.55,SH)
    if kind=='two':
        out=comp(out,LA['up'],hairc,T(SH)); out=comp(out,LA['body'],col,T(SH)); out=comp(out,edge,hairc*.35,Mh); out=comp(out,LA['head'],col,Mh)
    else:
        out=comp(out,LA['full'],fullc,Mh); out=comp(out,neck,neckc,T(SH)); out=comp(out,LA['nohair'],col,T(SH)); out=comp(out,LA['head'],col,Mh)
    return out.clip(0,255).astype('u1')
PW,PH=720,1080
if len(sys.argv)>1:
    z=lambda q:q[300:900,20:560]; cv2.imwrite(sys.argv[1],np.hstack([z(frame('one',a,-a)) for a in (0,7,-7)])); sys.exit()
# fast: everything at the size of the video, only the moving part is drawn again, the 4 s loop is written twice
from concurrent.futures import ThreadPoolExecutor
s=PW/W; rz=lambda m:cv2.resize(m,(PW,PH),interpolation=cv2.INTER_AREA).astype('f4'); K_=lambda M:np.float32([[M[0,0],M[0,1],M[0,2]*s],[M[1,0],M[1,1],M[1,2]*s]])
L_={k:rz(v) for k,v in LA.items()}; C=rz(col); F=rz(fullc); Nk=rz(neck); NC=rz(neckc)
def cp(out,m,color,M):
    M=K_(M); m=cv2.warpAffine(m,M,(PW,PH))[...,None]; return out*(1-m)+cv2.warpAffine(color,M,(PW,PH),borderMode=cv2.BORDER_REPLICATE)*m
base=cp(rz(bg),L_['hb'],C,T(SM)); top=cv2.warpAffine(L_['nohair'],K_(T(SH)),(PW,PH))[...,None]; topc=cv2.warpAffine(C,K_(T(SH)),(PW,PH))
nk=cv2.warpAffine(Nk,K_(T(SH)),(PW,PH))[...,None]; nkc=cv2.warpAffine(NC,K_(T(SH)),(PW,PH)); Y1=int(700*s*1.35)
def one(i):
    tt=i/FPS; e=np.exp(-tt/1.5)*min(1,tt/.08); ah,am=7*e*np.sin(2*np.pi*3.3*tt),-7*e*np.sin(2*np.pi*4*tt+.4); Mh=rot((343,664),ah,ah*.55,SH)
    o=cp(base,L_['hh'],C,rot((702,512),am,am*.55,SM)); o=cp(o,L_['full'],F,Mh); o=o*(1-nk)+nkc*nk; o=o*(1-top)+topc*top; return cp(o,L_['head'],C,Mh).clip(0,255).astype('u1')
FPS=30
with ThreadPoolExecutor(6) as ex: fr=list(ex.map(one,range(FPS*4)))
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s','%dx%d'%(PW,PH),'-r',str(FPS),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-movflags','+faststart',J+'renders/Couple-wobble-video.mp4'],stdin=subprocess.PIPE)
for q in fr+fr: p.stdin.write(q.tobytes())
p.stdin.close(); p.wait(); print('video done')
