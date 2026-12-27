"""The old plate at the top left, two professional ways (owner 2026-12-28: "Na anything which matches i want it to look proffessional"): 1 = flat cover in the same black film, 2 = round black + gold clock.  -> Wall-hide-plate.jpg (local)"""
import re,sys; src=open('projects/studio_wall/w/real_people.py',encoding='utf-8').read(); exec(src[:src.index('WA,PA=')]); exec(src[src.index('def paste('):src.index('hx,hy=')])
rng=np.random.default_rng(3)
def poly(P): m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[np.round(np.asarray(P)*16).astype(np.int32)],1.,cv2.LINE_AA,4); return m
rect=lambda x0,x1,y0,y1,o=0.:pr([x0,x1,x1,x0],[y0,y0,y1,y1],o)
hole=poly(rect(322,466,98,234)); ring=(poly(rect(292,498,72,262))>.99)&(hole<.01); yy,xx=np.mgrid[0:H,0:W]; cx,cy=xx[ring].mean(),yy[ring].mean(); B=lambda x,y:np.stack([np.ones_like(x),x,y,x*y,x*x,y*y],-1); u,v=(xx-cx)/100.,(yy-cy)/100.
bx=cv2.boundingRect((hole>0).astype(np.uint8)); sl=np.s_[bx[1]-4:bx[1]+bx[3]+4,bx[0]-4:bx[0]+bx[2]+4]; im0=im.astype(np.float32); clean=im0.copy(); s=np.median(im0[ring]-cv2.GaussianBlur(im0,(0,0),2)[ring],0)
for c in range(3): k=np.linalg.lstsq(B(u[ring],v[ring]),im0[...,c][ring],rcond=None)[0]; clean[sl][...,c]=B(u[sl],v[sl])@k
noise=cv2.GaussianBlur(rng.normal(0,1,(H,W,3)).astype(np.float32),(0,0),1.1); noise*=1.3/noise.std(); h=cv2.GaussianBlur(hole,(0,0),3)[...,None]; clean=im0*(1-h)+(clean+noise)*h; C0=lin(clean/255)
# 1 cover 124 x 118 x 14 mm in the same film
x0,x1,y0,y1=331,455,106,224; f=rect(x0,x1,y0,y1,14.); b=rect(x0,x1,y0,y1,0.); body=np.maximum(poly(f),poly(cv2.convexHull(np.float32(np.r_[f,b]))[:,0])); sh=cv2.GaussianBlur(cv2.warpAffine(body,np.float32([[1,0,5],[0,1,8]]),(W,H)),(0,0),7); L1=C0*(1-.55*sh*(1-body))[...,None]; face=poly(f); side=np.clip(body-face,0,1); L1=L1*(1-side*.35)[...,None]
edge=np.clip(face-cv2.erode(face,np.ones((3,3))),0,1); up=np.linspace(1,0,H)[:,None]*0+1; L1=L1*(1+.05*face)[...,None]+edge[...,None]*.012
# 2 clock 190 mm
k=6; X,Y=np.meshgrid(np.arange(-100,100,1/k),np.arange(100,-100,-1/k)); r=np.hypot(X,Y); hexc=lambda q:np.array([int(q[i:i+2],16) for i in(5,3,1)])/255.; GO,BL,LG=hexc('#D9A928'),hexc('#1B1C1E'),hexc('#EAC04A'); Z=np.zeros_like(X); Cc=np.zeros(X.shape+(3,))
m=r<95; Z[m]=14; Cc[m]=BL; g=(r>86)&(r<95); Z[g]=18+np.sqrt(np.clip(1-((r[g]-90.5)/4.5)**2,0,1))*5; Cc[g]=GO
for i in range(12):
    a=np.radians(30*i); p,t=X*np.sin(a)+Y*np.cos(a),X*np.cos(a)-Y*np.sin(a); L_,w=(17,2.6) if i%3==0 else (10,1.6); q_=(abs(p-79+L_/2)<L_/2)&(abs(t)<w); Z[q_]=16.5; Cc[q_]=LG
for a,l,w,z in((305,42,2.9,18),(60,63,2.1,19.5)):
    a=np.radians(a); p,t=X*np.sin(a)+Y*np.cos(a),X*np.cos(a)-Y*np.sin(a); q_=(p>-12)&(p<l)&(abs(t)<w); Z[q_]=z; Cc[q_]=LG
q_=r<5; Z[q_]=21; Cc[q_]=GO
al=cv2.GaussianBlur((r<95).astype(np.float32),(0,0),.9); Zs=cv2.GaussianBlur(Z,(0,0),1.1); gx,gy=np.gradient(Zs,1/k,axis=1),-np.gradient(Zs,1/k,axis=0); n=np.stack([-gx,-gy,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); l=np.array([-.35,.62,.7]); l/=np.linalg.norm(l); hv=l+[0,0,1]; hv/=np.linalg.norm(hv); ao=np.clip(1-(cv2.GaussianBlur(Z,(0,0),1.6*k)-Z)/30,.6,1)
art_=enc((lin(Cc)*((.36+.7*np.clip(n@l,0,1))*ao)[...,None]+(.4*np.clip(n@hv,0,1)**24)[...,None]*(Cc.max(-1,keepdims=True)>.3)).clip(0,1)).astype(np.float32); art_[r>95]=GO
box=(0,0,X.shape[1],X.shape[0]); Q=pr([293,493,493,293],[65,65,265,265],18.); L2=paste(C0,(art_,al),box,Q,.8,(6,10,8,.6))
save=lambda L:Image.fromarray(cv2.cvtColor((enc(L).clip(0,1)*255+.5).astype(np.uint8),cv2.COLOR_BGR2RGB)); cut=(190,0,1290,1020); F=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',40); S=Image.new('RGB',(2220,1110),'white'); d=ImageDraw.Draw(S)
for i,(L_,t) in enumerate(((L1,'1  Same black film: it disappears'),(L2,'2  Black and gold clock, 19 cm'))): S.paste(save(L_).crop(cut),(i*1120,90)); d.text((i*1120+550,45),t,font=F,fill=(25,25,28),anchor='mm')
S.save('projects/studio_wall/Wall-hide-plate.jpg',quality=93)
