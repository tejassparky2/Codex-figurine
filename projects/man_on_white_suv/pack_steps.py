"""pack_steps.py : how the car goes into its parcel, 4 pictures (owner 30 Dec "How i pack and courier that long item") -> renders/Pack-the-car.jpg.  Item 285 x 131 x 180 mm, box inside 13 x 7 x 9 inch = 23 mm of room on every side."""
import sys,math; sys.path.insert(0,'scripts'); import numpy as np,quick_render as Q,cv2; from PIL import Image,ImageDraw,ImageFont,ImageFilter
J='projects/man_on_white_suv/'; z=np.load(J+'car/w/opt_man9.npz'); v,f,l=z['v'].astype('f4'),z['f'].astype(np.int64),z['l'].astype(int); PAL=['#F4F4F2','#141416','#A3AAB0','#F28A1E','#C8241C','#E6BAA8','#14408C','#D9AE1E','#FF8FB1','#B98A5A','#8A6238']; Q.whiten(); F=lambda s:ImageFont.truetype('arialbd.ttf',s)
keep=np.ones(len(f),bool); keep=~((l==0)&(v[f][:,:,1].max(1)<6)&(v[f][:,:,2].max(1)<15.7))           # the name is not drawn
import trimesh
def cr(v,f,l): t=v[f]; return t.reshape(-1,3),np.arange(3*len(f)).reshape(-1,3),l
def box(lo,hi,c,r=0): m=trimesh.creation.box(bounds=[lo,hi]).subdivide(); return cr(m.vertices.astype('f4'),m.faces,np.full(len(m.faces),c))
def st(P):
    V,G,L,n=[],[],[],0
    for a,b,c in P: V.append(a); G.append(b+n); L.append(c); n+=len(a)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(G),np.concatenate(L),PAL,-1)
car=(v,f[keep],l[keep]); yb=v[:,1]
foam=[box([-38,-30,16],[38,2,42],8),box([-41,-6,120],[-31,22,170],8),box([31,-6,120],[41,22,170],8),box([-24,36,96],[24,62,150],8)]
W,H=1000,820; I=Image.new('RGB',(2*W,2*(H+130)),'white'); D=ImageDraw.Draw(I); RED='#E02020'
def arr(p,q,c=RED,w=12): D.line((*p,*q),fill=c,width=w); a=math.atan2(q[1]-p[1],q[0]-p[0]); D.polygon([q]+[(q[0]-38*math.cos(a+k),q[1]-38*math.sin(a+k)) for k in(.45,-.45)],fill=c)
S=st([car]+foam); p1=S.shot(-38,[-80,80,-45,265,0,190],W-20,H-10,elev=16,margin=.02); I.paste(p1,(10,130))
SS=st([car]); bx_=[-80,80,-75,300,-32,212]; side=SS.shot(-90,bx_,W-20,H-10,elev=0,margin=.07); g=np.asarray(SS.shot(-90,bx_,W-20,H-10,elev=0,margin=.07,fast=True).convert('RGB')).astype(int); m=((g.max(2)-g.min(2)>25)|(g.max(2)<150)).astype(np.uint8); n,lab,sts,_=cv2.connectedComponentsWithStats(m); pts=np.concatenate([np.argwhere(lab==k) for k in range(1,n) if sts[k,4]>400]); hull=cv2.convexHull(pts[:,::-1].astype(np.int32)); M=np.zeros_like(m); cv2.fillPoly(M,[hull],1)
xs=np.flatnonzero(M.any(0)); ys=np.flatnonzero(M.any(1)); px=(xs[-1]-xs[0])/285.
def wrapped():
    r=int(17*px); B=cv2.dilate(M,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))); a=np.asarray(side.convert('RGB')).astype(float); a[M==0]=(222,236,248); o=a*.72+np.array([170,205,235])*.28; im=Image.fromarray(o.astype(np.uint8)); d=ImageDraw.Draw(im)
    for i,yy in enumerate(range(0,im.height,15)):
        for xx in range((i%2)*8,im.width,16): d.ellipse((xx-5,yy-5,xx+5,yy+5),outline=(140,180,215))
    return im,Image.fromarray((B*255).astype(np.uint8)),B
wi,wm,B=wrapped(); I.paste(wi,(W+10,130),wm)
s3=.84; ww,hh=int(wi.width*s3),int(wi.height*s3); q3=wi.resize((ww,hh)); m3=wm.resize((ww,hh)); px3=px*s3; bw,bh=int(330*px3),int(229*px3); cx,cy=W//2-45,130+(H+130)+int(H*.46); x0,y0=cx-bw//2,cy-bh//2
D.rectangle((x0-14,y0-14,x0+bw+14,y0+bh+14),fill='#B98A5A'); D.rectangle((x0,y0,x0+bw,y0+bh),fill='#F3E6D3'); rng=np.random.default_rng(2)
for _ in range(900): a,b=rng.integers(x0+6,x0+bw-30),rng.integers(y0+6,y0+bh-24); c=int(rng.integers(205,240)); D.arc((a,b,a+26,b+20),int(rng.integers(0,360)),int(rng.integers(360,560)),fill=(c,c-12,c-32),width=3)
b3=np.argwhere(np.asarray(m3)>127); I.paste(q3,(cx-int(b3[:,1].min()+b3[:,1].max())//2,cy-int(b3[:,0].min()+b3[:,0].max())//2),m3)
D.line((x0,y0+bh+48,x0+bw,y0+bh+48),fill='black',width=5); D.text((cx,y0+bh+84),'13 inch long inside (7 inch wide)',font=F(36),fill='black',anchor='mm'); D.line((x0+bw+44,y0,x0+bw+44,y0+bh),fill='black',width=5); D.text((x0+bw+60,cy),'9\ninch\nhigh',font=F(36),fill='black',anchor='lm')
bx=st([box([-91,0,0],[91,335,235],9),box([-25,-.6,-.1],[25,335.6,235.7],10),box([-91.5,-.7,212],[91.5,335.7,235.4],10)]); I.paste(bx.shot(-40,[-120,120,-20,355,-5,250],W-20,H-10,elev=22,margin=.04),(W+10,H+260))
X,Y=W+10,H+260
D.text((W+W*.70,H+260+H*.60),'FRAGILE',font=F(66),fill='#C01818',anchor='mm',stroke_width=2,stroke_fill='white')
for k in(0,1): arr((W+W*.63+k*110,H+260+H*.80),(W+W*.63+k*110,H+260+H*.67),'#C01818',16)
T=[('Soft foam (pink): under his shoes, behind','his back and at both sides of his head.'),('4 to 5 layers of bubble wrap all round,','one extra layer over the head and shoes.'),('Box inside 13 x 7 x 9 inch. Fill the gaps','with paper. Shake it: nothing may move.'),('Strong 5 ply box, tape all edges.','FRAGILE and arrows up on all sides.')]
for i,(a,b) in enumerate(T):
    X,Y=(i%2)*W,(i//2)*(H+130); D.ellipse((X+16,Y+16,X+108,Y+108),fill=RED); D.text((X+62,Y+62),str(i+1),font=F(62),fill='white',anchor='mm'); D.text((X+126,Y+16),a,font=F(38),fill='black'); D.text((X+126,Y+66),b,font=F(38),fill='black'); D.rectangle((X+3,Y+3,X+W-3,Y+H+127),outline='#BBBBBB',width=3)
I.save(J+'renders/Pack-the-car.jpg',quality=90); print(I.size)
