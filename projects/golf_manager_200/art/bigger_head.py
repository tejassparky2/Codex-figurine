"""bigger_head.py : the approved picture with the man's head 1.00 / 1.15 / 1.28 times as big, face pixels unchanged (scaled round the chin), and a sheet with the real sizes at 200 mm (owner 31 Dec 13:16)"""
import cv2,numpy as np; from PIL import Image,ImageDraw,ImageFont
J='projects/golf_manager_200/'; T0=60; im=cv2.copyMakeBorder(cv2.imread(J+'input/customer_art.jpg'),T0,0,0,0,cv2.BORDER_CONSTANT,value=(255,255,255)); K=2; I=cv2.resize(im,None,fx=K,fy=K,interpolation=cv2.INTER_LANCZOS4).astype(np.float32); H,W=I.shape[:2]
jaw=np.array([(150,560),(192,600),(215,740),(262,815),(290,860),(330,922),(385,975),(450,1012),(520,1032),(600,1034),(670,1016),(735,975),(790,920),(828,868),(855,815),(905,730),(930,600),(980,560),(980,20),(150,20)],float)/6+[610,T0]; jaw*=K
m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.round(jaw*16).astype(np.int32)],255,cv2.LINE_AA,4); m=cv2.GaussianBlur(m,(0,0),1.1).astype(np.float32)/255; piv=np.array([610+560/6,T0+1000/6])*K
def big(s):
    A=np.array([[s,0,piv[0]*(1-s)],[0,s,piv[1]*(1-s)]]); h=cv2.warpAffine(I,A,(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255)); a=cv2.warpAffine(m,A,(W,H),flags=cv2.INTER_LINEAR)[...,None]
    base=I.copy(); y1=int(jaw[:,1].max()); return h*a+base*(1-a)
TOP=0; out=[]; F=lambda n:ImageFont.truetype('arialbd.ttf',n); hp,mp=156.,821.
for s in(1.,1.15,1.28):
    J2=cv2.copyMakeBorder(np.clip(big(s),0,255).astype(np.uint8),TOP,0,0,0,cv2.BORDER_CONSTANT,value=(255,255,255)); cv2.imwrite(J+f'art/head_{round(s*100)}.png',J2); body=mp+hp*(s-1); mm=200/body; out.append((J2,s,body/(hp*s),hp*s*mm,43*s*mm)); print(s,'heads tall %.2f, head %.1f mm, eye to eye %.1f mm at 200 mm'%(body/(hp*s),hp*s*mm,43*s*mm))
C=700; S=Image.new('RGB',(3*C,1500),'white'); D=ImageDraw.Draw(S)
for i,((a,s,n,h,e),t) in enumerate(zip(out,('As in his picture','15 % bigger (my pick)','28 % bigger'))):
    c=Image.fromarray(a[...,::-1]).crop((520*K,0,900*K,(850+60)*K)); w=C-20; c=c.resize((w,int(c.height*w/c.width)),3).crop((0,0,w,1500-190)) if c.height*w/c.width<=1320 else c.resize((int(c.width*1300/c.height),1300),3); S.paste(c,(i*C+(C-c.width)//2,190)); D.text((i*C+20,14),'ABC'[i],font=F(80),fill='#E02020'); D.text((i*C+100,22),t,font=F(42),fill='black'); D.text((i*C+100,78),'head %.0f mm, eyes %.0f mm apart'%(h,e),font=F(32),fill='#444444'); D.text((i*C+100,122),'%.1f heads tall'%n,font=F(32),fill='#444444'); D.rectangle((i*C+3,3,(i+1)*C-3,1497),outline='#BBBBBB',width=3)
S.save(J+'art/head_sizes.jpg',quality=92)
