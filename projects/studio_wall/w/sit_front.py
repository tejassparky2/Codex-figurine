"""Straight front view of the wall with the sitting figures (owner 2026-12-27: "Show from front view") -> Wall-sitting-front-view.jpg (local)."""
import json,sys,numpy as np,cv2; sys.path.insert(0,'projects/studio_wall/w'); import front6cam as C
s=2.4; X0,X1,Y0,Y1=8.,1409.,14.,1108.; W,H=int((X1-X0)*s),int((Y1-Y0)*s); a=cv2.imread('projects/studio_wall/w/s/p6x4.png'); k=a.shape[1]/1160.
c=np.array([[X0,Y0],[X1,Y0],[X1,Y1],[X0,Y1]]); src=((C.pr(C.q,c[:,0],c[:,1])-[0,220])*k).astype(np.float32); T=cv2.getPerspectiveTransform(src,np.float32([[0,0],[W,0],[W,H],[0,H]])); im=cv2.warpPerspective(a,T,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/255
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); enc=lambda o:np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); L=lin(im); P=lambda x,y:((np.asarray(x,float)-X0)*s,(np.asarray(y,float)-Y0)*s)
A=cv2.imread('projects/studio_wall/sitters/art_v1.png').astype(np.float32)/255; g=A[...,1]-np.maximum(A[...,0],A[...,2]); al=1-np.clip((g-.06)/.22,0,1); al=cv2.erode(al,np.ones((3,3))); al=cv2.GaussianBlur(al,(0,0),.8); A[...,1]=np.minimum(A[...,1],np.maximum(A[...,0],A[...,2])+.02)
n,lb,st,_=cv2.connectedComponentsWithStats((al>.5).astype(np.uint8)); big=sorted([i for i in range(1,n) if st[i,4]>15000],key=lambda i:st[i,0])
S=[dict(g=0,x=C.q[7]-98,seat=C.q[8]-157,h=180,ledge=0),dict(g=1,x=760,seat=985,h=180,ledge=180),dict(g=2,x=1190,seat=330,h=150,ledge=105)]
def shade(L,m,dx,dy,b,k): m=cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,dx*s],[0,1,dy*s]]),(W,H)),(0,0),b*s); return L*(1-k*m)[...,None]
def rect(x0,x1,y0,y1): m=np.zeros((H,W),np.float32); (a,b),(c,d)=P(x0,y0),P(x1,y1); m[int(b):int(d),int(a):int(c)]=1; return m
col=lambda h:lin(np.array([int(h[i:i+2],16) for i in(5,3,1)])/255.)
for q in S:
    if q['ledge']: m=rect(q['x']-q['ledge']/2,q['x']+q['ledge']/2,q['seat'],q['seat']+12); L=shade(L,m,12,20,9,.75); L=L*(1-m[...,None])+col('#DDAE27')*m[...,None]; m=rect(q['x']-q['ledge']/2,q['x']+q['ledge']/2,q['seat'],q['seat']+2.2); L=L*(1-m[...,None])+col('#F2CD58')*m[...,None]
for q in S:
    i=big[q['g']]; x,y,w,h=st[i,:4]; pad=10; y0,x0=max(0,y-pad),max(0,x-pad); c=A[y0:y+h+pad,x0:x+w+pad]; m=(al*np.isin(lb,[i,0]))[y0:y+h+pad,x0:x+w+pad]; k=q['h']/h*s; sz=(int(m.shape[1]*k),int(m.shape[0]*k)); f=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC; cm=cv2.resize(lin(c)*m[...,None],sz,interpolation=f); m=cv2.resize(m,sz,interpolation=f)
    a,b=P(q['x'],q['seat']); a=int(a-(w/2+x-x0)*k); b=int(b-(.655*h+y-y0)*k); mm=np.zeros((H,W),np.float32); cc=np.zeros((H,W,3),np.float32); mm[b:b+sz[1],a:a+sz[0]]=m; cc[b:b+sz[1],a:a+sz[0]]=cm; L=shade(L,mm,13,11,8,.55); L=L*(1-mm[...,None])+cc*.9
cv2.imwrite('projects/studio_wall/Wall-sitting-front-view.jpg',(enc(L).clip(0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,91]); print(W,H)
