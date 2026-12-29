"""clean_front.py : last look at the Tripo front (owner 29 Dec 18:00 "Make sure all is perfect"): stray hairs at her hairline, the thin line beside her nose, his feathered beard edges, tiny white arrows on the remote,
the notch under her heels.  Only these spots change; Tripo would sculpt every hair (lesson H6).  art/tripo_long_front.png -> art/tripo_front_clean.png"""
import cv2, numpy as np
J='projects/couple_remote_bag/art/'; a=cv2.imread(J+'tripo_long_front.png'); k=a.shape[1]/1024; H,W=a.shape[:2]; o=a.copy(); Y,X=np.mgrid[:H,:W]/k; S='C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/'
def ip(poly,pick,r=5,grow=3):      # inside the outline: what pick() marks is filled from its surroundings
    global a
    m=np.zeros((H,W),'u1'); cv2.fillPoly(m,[(np.array(poly)*k).astype(int)],1); p=(pick(a.astype(int))&(m>0)).astype('u1'); p=cv2.dilate(p,np.ones((grow,grow),'u1'))&m; a=cv2.inpaint(a,p,r,cv2.INPAINT_TELEA); print('changed',int(p.sum()/k/k),'px')
lum=lambda v:v.max(2); allp=lambda v:np.ones(v.shape[:2],bool)
loc=lambda v,d: cv2.GaussianBlur(v.max(2).astype('f4'),(0,0),7*k)-v.max(2)>d
# z2.jpg: 3 px there = 1 px here, origin 120,300 (her) and 560,160 (him)
P=lambda L,ox,oy:[(ox+x/3,oy+y/3) for x,y in L]
ip(P([(484,517),(511,517),(520,560),(524,650),(492,650),(486,560)],120,300),allp,6,1)      # thin line beside the nose
ip(P([(468,468),(495,474),(497,512),(476,518)],120,300),allp,6,1)      # loose hairs before the brow
v=a.astype(int); w_=((v.min(2)>95)&(X>402)&(X<492)&(Y>100)&(Y<182)&(v.max(2)-v.min(2)<60)).astype('u1'); n_,L_,St,_=cv2.connectedComponentsWithStats(w_); arrows=np.isin(L_,[i for i in range(1,n_) if St[i,4]<60*k*k]); a=cv2.inpaint(a,cv2.dilate(arrows.astype('u1'),np.ones((9,9),'u1')),5,cv2.INPAINT_TELEA); print('arrows',int(arrows.sum()/k/k),'parts',[int(St[i,4]/k/k) for i in range(1,n_)])
# his beard edges: solid colour with a smooth border
def solid(poly,dark=None,edge=2.4):
    """hair | skin with one smooth border.  Both colours come from the real picture right beside (owner 29 Dec: "There seems shadow?": one flat colour per patch showed as a darker band); the shade that hair throws on skin is left out."""
    global a
    m=np.zeros((H,W),'u1'); cv2.fillPoly(m,[(np.array(poly)*k).astype(int)],1); x0,y0,w0,h0=cv2.boundingRect(m); g=int(26*k); sl=(slice(max(0,y0-g),y0+h0+g),slice(max(0,x0-g),x0+w0+g)); A=a[sl].astype('f4'); m=m[sl]>0
    l=A.max(2); s=cv2.GaussianBlur(l,(0,0),edge*k); d=s[m]; t=(np.percentile(d,8)+np.percentile(d,92))/2; dk=s<t; bgd=np.abs(A-214).max(2)<10
    ds=cv2.distanceTransform((~dk).astype('u1'),cv2.DIST_L2,5)/k; dh=cv2.distanceTransform(dk.astype('u1'),cv2.DIST_L2,5)/k; col=A[...,2]-A[...,0]
    S1=((ds>5)&(l>t+45)&(col>60)&~bgd).astype('f4'); H1=((dh>3)&(l<t-25)&(col<45)&~bgd).astype('f4')
    def field(q,sg):
        n=np.zeros_like(A); w=np.zeros(l.shape,'f4')
        for s_ in (sg,sg*2.2,sg*5): 
            b=cv2.GaussianBlur(q,(0,0),s_*k); c=cv2.GaussianBlur(A*q[...,None],(0,0),s_*k)/np.maximum(b,1e-4)[...,None]; u=np.clip(b/.12,0,1)*(1-w); n+=c*u[...,None]; w+=u
        return n/np.maximum(w,1e-3)[...,None]
    fs=field(S1,4.5); fh=field(H1,4.5) if dark is None else np.full_like(A,0)+np.array(dark,'f4'); w=cv2.GaussianBlur(dk.astype('f4'),(0,0),.7*k)[...,None]; n=fh*w+fs*(1-w); f=cv2.GaussianBlur(m.astype('f4'),(0,0),3.2*k)*np.clip(m*1.+cv2.GaussianBlur(m.astype('f4'),(0,0),3.2*k),0,1); f=np.where(bgd,0,f)[...,None]
    a[sl]=(A*(1-f)+n*f).clip(0,255).astype('u1')
solid(P([(446,268),(520,284),(600,315),(680,385),(720,440),(702,474),(640,424),(570,364),(480,328),(446,312)],120,300)); solid(P([(405,308),(330,337),(264,388),(210,470),(186,450),(214,386),(262,330),(330,292),(396,276)],120,300))      # her hairline
solid(P([(1590-900,800),(1640-900,790),(1700-900,800),(1712-900,850),(1690-900,900),(1540-900,898),(1560-900,850)],560,160)); solid(P([(1118-900,790),(1150-900,800),(1180-900,850),(1190-900,898),(1118-900,898)],560,160))
solid(P([(372,150),(412,150),(438,240),(470,282),(440,306),(400,304),(356,300),(380,240)],120,300))      # the parting
solid(P([(1290-900,796),(1410-900,796),(1410-900,872),(1290-900,872)],560,160),dark=(35,41,44)); solid(P([(1664-900,392),(1740-900,392),(1752-900,520),(1672-900,520)],560,160))      # small beard under the lip, his temple
m=np.zeros((H,W),'f4'); cv2.fillPoly(m,[(np.array(P([(478,515),(520,515),(528,655),(484,655)],120,300))*k).astype(int)],1); m=cv2.GaussianBlur(m,(0,0),1.5*k)[...,None]; a=(a*(1-m)+cv2.GaussianBlur(a,(0,0),3*k)*m).astype('u1')      # no edge where the thin line was
# her shoes: flat from heel to toe
for x0,x1 in ((150,262),(318,435)):
    r=(X>x0)&(X<x1)&(Y>1255)&(Y<1306); v=a.astype(int); bgd=np.abs(v-214).max(2)<12; sh=r&~bgd&(v.min(2)>95); c,_=cv2.findContours(sh.astype('u1'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(c,key=cv2.contourArea); h=np.zeros((H,W),'u1'); cv2.fillPoly(h,[cv2.convexHull(c)],1); new=(h>0)&bgd&(Y>1278); tone=np.array((176,186,197)); w=cv2.GaussianBlur(new.astype('f4'),(0,0),.5*k)[...,None]; a=(a*(1-w)+tone*w).astype('u1'); print('heel',int(new.sum()/k/k))
cv2.imwrite(J+'tripo_front_clean.png',a); z=lambda v,b,s=(900,900):cv2.resize(v[int(b[1]*k):int(b[3]*k),int(b[0]*k):int(b[2]*k)],s,interpolation=cv2.INTER_AREA)
cv2.imwrite(S+'c3.jpg',np.hstack([z(a,(350,0,550,300),(600,900)),z(a,(120,560,420,860))]))
cv2.imwrite(S+'c5.jpg',np.vstack([np.hstack([z(v,(170,360,400,480),(1150,600)),z(v,(610,270,860,480),(714,600))]) for v in (cv2.imread(J+'tripo_long_front.png'),a)]))
cv2.imwrite(S+'c1.jpg',np.hstack([z(a,(120,300,420,600)),z(a,(560,160,860,460))])); cv2.imwrite(S+'c2.jpg',np.hstack([z(a,(560,340,860,540),(900,600)),z(a,(130,1230,450,1320),(1200,338)).repeat(1,0) if 0 else cv2.copyMakeBorder(z(a,(130,1230,450,1320),(1200,338)),0,262,0,0,cv2.BORDER_CONSTANT,value=(255,255,255))]))
