"""Wobble picture from ChatGPT -> the customer's ORIGINAL faces and base (letters) pasted back, pixel for pixel, soft edge.
python faces_back.py [wobble|long] : art/NAME_x4.png + art/front_x4.png -> art/NAME_final.png
long = the customer's answer of 29 Dec 17:42: long hair stays, no full stop on the base (dot painted out in the original letters; hair ends at the original length)."""
import cv2, numpy as np, sys
J='projects/couple_remote_bag/art/'; o=cv2.imread(J+'front_x4.png').astype('f4'); NAME=sys.argv[1] if len(sys.argv)>1 else 'wobble'; n=cv2.resize(cv2.imread(J+NAME+'_x4.png'),(o.shape[1],o.shape[0]),interpolation=3).astype('f4'); k=o.shape[1]/1024
assert o.shape==n.shape
g0=n.copy()
if NAME=='long':      # hair no longer than in the approved picture (owner + customer 29 Dec)
    Y,X=np.mgrid[:o.shape[0],:o.shape[1]]/k; L=(X>140)&(X<265)&(Y>805)&(Y<960)&(Y>857-34*(np.clip(247-X,0,99)/72)**2)
    c=n.max(2)-n.min(2); keep=(c>55)&(n.max(2)>105); hair=cv2.dilate(((n.max(2)<125)&(c<45)).astype('u1'),np.ones((int(5*k)|1,)*2,'u1'))>0; m=(L&hair&~keep).astype('f4'); m=cv2.GaussianBlur(m,(0,0),1.0)[...,None]; n=n*(1-m)+255*m
def paste(name,poly,box,feather=5):
    global n
    x0,y0,x1,y1=[int(v*k) for v in box]; T=o[y0:y1,x0:x1]; r=int(40*k); Y0,X0=max(0,y0-r),max(0,x0-r)
    R=cv2.matchTemplate(n[Y0:y1+r,X0:x1+r],T,cv2.TM_CCOEFF_NORMED); _,s,_,p=cv2.minMaxLoc(R); dx,dy=p[0]+X0-x0,p[1]+Y0-y0
    m=np.zeros(o.shape[:2],'f4'); cv2.fillPoly(m,[(np.array(poly)*k).astype(int)],1); m=cv2.GaussianBlur(m,(0,0),feather*k/2)
    A=np.float32([[1,0,dx],[0,1,dy]]); O=cv2.warpAffine(o,A,(o.shape[1],o.shape[0]),borderMode=cv2.BORDER_REPLICATE); m=cv2.warpAffine(m,A,(o.shape[1],o.shape[0]))[...,None]
    d=np.abs(O-n).max(2)[m[...,0]>.5]; n=n*(1-m)+O*m; print(name,'moved',round(dx/k,1),round(dy/k,1),'match',round(float(s),3),'difference before',round(float(d.mean()),1))
paste('her face',[(262,478),(300,430),(350,425),(400,448),(422,500),(428,560),(405,612),(350,640),(290,622),(255,565),(246,515)],(240,425,440,640))
paste('his face',[(628,330),(650,285),(720,272),(780,290),(798,340),(795,430),(770,470),(700,490),(640,470),(620,420)],(612,262,805,500))
paste('base',[(60,1310),(965,1310),(965,1520),(60,1520)],(110,1330,920,1480),4)
if NAME=='long':      # "Please remove the full stop": plain base colour over the dot, up to the edge of the G
    y0,y1,x0,x1=[int(v*k) for v in (1366,1400,855.6,880)]; side=cv2.GaussianBlur(n[y0:y1,int(882*k):int(894*k)].mean(1,keepdims=True),(1,31),0); m=np.zeros(o.shape[:2],'f4'); m[y0:y1,x0:x1]=1; m=cv2.GaussianBlur(m,(0,0),.5*k)[...,None]; f=n.copy(); f[y0-9:y1+9,x0-9:x1+9]=side.mean(0); n=n*(1-m)+f*m
cv2.imwrite(J+NAME+'_final.png',n.clip(0,255).astype('u1'))
v=lambda b,a:cv2.resize(a[int(b[1]*k):int(b[3]*k),int(b[0]*k):int(b[2]*k)],(700,700)); S=[]
for b in ((150,300,550,700),(560,160,900,500)): S.append(np.hstack([v(b,o),v(b,n)]))
cv2.imwrite('C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/rc_faces.jpg',np.vstack(S))
