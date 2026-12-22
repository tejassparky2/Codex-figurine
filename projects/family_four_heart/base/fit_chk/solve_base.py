import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *
import cv2; from scipy.optimize import least_squares; from scipy.spatial import cKDTree
im=np.asarray(Image.open('docs/owner_photos_local_family4_feet_a_2026-12-23.jpg').convert('RGB').resize((1500,2000)))
hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV); m=(((hsv[...,0]<8)|(hsv[...,0]>170))&(hsv[...,1]>140)&(hsv[...,2]>90)).astype('uint8'); m[:1650]=0; m[1900:]=0; m[:,:520]=0; m[:,740:]=0
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5))); cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c=max(cs,key=cv2.contourArea)[:,0].astype(float); print('heart px',len(c),c.min(0),c.max(0))
D=parts(['base','plaque']); v,f,l=D['plaque']; F=f[l==5]; n=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]; nm=np.array([0,-.81,.5]); 
top=v[F[(n@(np.array([0,-1,.7])/np.linalg.norm([0,-1,.7])))>.8]]; from collections import Counter
E=Counter(); 
for t in top.round(4):
    p=[tuple(x) for x in t]
    for a,b in((0,1),(1,2),(2,0)): E[tuple(sorted((p[a],p[b])))]+=1
H=np.array([ (1-s)*np.array(a)+s*np.array(b) for (a,b),k in E.items() if k==1 for s in np.linspace(0,1,6)[:-1]]); print('heart outline',len(H),H.min(0),H.max(0))
pts=[((0,-32.17,9.91),(613,1770)),((0,-34.94,4.23),(677,1832)),((49.4,-28.6,13.5),(1134,1122)),((31.1,-3.1,15),(671,1064))]
P3=np.array([p[0] for p in pts],float); P2=np.array([p[1] for p in pts],float)
lines=[(((0,-28.4,13.7),(49,-28.4,13.7)),[(985,1282),(1040,1220),(1090,1160)]),(((49.6,-29,13.3),(49.6,-37.3,1)),[(1160,1170),(1195,1240)])]
def proj(x,X):
    R_,_=cv2.Rodrigues(x[:3]); q=X@R_.T+x[3:6]; return q[:,:2]/q[:,2:]*x[6]+[750,1000]
def res(x,w=1):
    r=[((proj(x,P3)-P2)*[[1,1],[1,1],[1.,1.],[1.,1.]]).ravel()]; h=proj(x,H); d,i=cKDTree(c).query(h); r.append(d*.5)
    for (a,b),q in lines:
        A,B=proj(x,np.array([a,b],float)); u=(B-A)/np.linalg.norm(B-A); r.append([(p[0]-A[0])*u[1]-(p[1]-A[1])*u[0] for p in q])
    return np.concatenate(r)
best=None
for f0 in(1300,1800,2600,3600):
    for eye in((-40,-110,190),(0,-120,150),(-30,-60,200),(30,-120,150)):
        for roll in (35,60):
            K,Rm,t=lookat(np.array(eye)*f0/1500*.8,(28,-15,15),roll,f0); x0=np.r_[cv2.Rodrigues(Rm)[0].ravel(),t,f0]
            for sg in(1,):
                try: s=least_squares(res,x0,x_scale=np.r_[.1,.1,.1,10,10,20,200],loss='soft_l1',max_nfev=200)
                except Exception as e: continue
                if s.x[5]>0 and s.x[6]>500 and (best is None or s.cost<best.cost): best=s; print(f0,eye,roll,round(s.cost,1),s.x.round(3))
x=best.x; np.save('projects/family_four_heart/base/fit_chk/base_pose.npy',x); print('pts err',(proj(x,P3)-P2).round(1).tolist()); 
V=View(D,1500,2000); R_,_=cv2.Rodrigues(x[:3]); r,b=V.draw(np.array([[x[6],0,750],[0,x[6],1000],[0,0,1.]]),R_,x[3:6]); r=np.asarray(r).astype(float); g=cv2.Canny(cv2.cvtColor(r.astype('uint8'),cv2.COLOR_RGB2GRAY),12,30); o=np.clip(im.astype(float)*2.2,0,255).astype('uint8'); o[cv2.dilate(g,np.ones((2,2)))>0]=[0,255,0]; Image.fromarray(o[800:2000]).save('projects/family_four_heart/base/fit_chk/base_ov.jpg')
