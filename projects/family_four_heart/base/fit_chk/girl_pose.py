import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *
import cv2,time; from scipy.optimize import minimize; from scipy.ndimage import distance_transform_edt as edt
who=sys.argv[1]; Q=4; W,Hh=1500//Q,2000//Q
im=np.asarray(Image.open('docs/owner_photos_local_family4_feet_a_2026-12-23.jpg').convert('RGB').resize((1500,2000))); sm=cv2.resize(im,(W,Hh),interpolation=cv2.INTER_AREA); h=cv2.cvtColor(sm,cv2.COLOR_RGB2HSV).astype(int); H_,S_,V_=h[...,0],h[...,1],h[...,2]
yy,xx=np.mgrid[0:Hh,0:W]; X=xx*Q; Y=yy*Q
if who=='girl':
    M={'10':(H_>165)&(H_<180)&(S_>55)&(V_>90)&(Y>880)&(X>700),'8':(H_>95)&(H_<115)&(S_>70)&(V_>60)&(Y>600)&(Y<930)&(X>620)&(X<1040)}
    roi={'10':(Y>860)&(X>700)&(X<1100)&(Y<1300),'8':(Y>690)&(Y<930)&(X>640)&(X<1040)}; col={'10':[10],'8':[8,11]}      # pink clogs, blue shorts
else:
    M={'5':((H_<7)|(H_>172))&(S_>150)&(V_>70)&(Y>500)&(Y<930)&(X<620),'2':(S_<60)&(V_>150)&(Y>880)&(X>340)&(X<700)}; roi={'5':(Y>560)&(Y<930)&(X<600),'2':(Y>880)&(Y<1260)&(X>500)&(X<720)}; col={'5':[5],'2':[2]}
for k in M: M[k]=cv2.morphologyEx(cv2.morphologyEx((M[k]&roi[k]).astype('uint8'),cv2.MORPH_OPEN,np.ones((2,2))),cv2.MORPH_CLOSE,np.ones((5,5)))>0; print(k,'px',M[k].sum())
Image.fromarray(np.vstack([np.hstack([sm,np.repeat((M[k][...,None]*255).astype('uint8'),3,2)]) for k in M])).save(f'projects/family_four_heart/base/fit_chk/mask_{who}.png')
DT={k:np.clip(edt(~M[k])-edt(M[k]),-40,40) for k in M}
x=np.load('projects/family_four_heart/base/fit_chk/base_pose2.npy'); R_,_=cv2.Rodrigues(x[:3]); K=np.array([[x[6]/Q,0,W/2],[0,x[6]/Q,Hh/2],[0,0,1.]])
import cam; cam.PAL=np.eye(12)[:, :3]*0
D=parts([who]); v,f,c=D[who]; lab=np.unique(c)
cam.PAL=np.array([[(i+1)/16,(i+1)/16,(i+1)/16] for i in range(12)]); Vw=View(D,W,Hh); piv=np.array([37,-7,14.]) if who=='girl' else np.array([17,2,14.])
Vw.p2=None
def pose(p):
    A,_=cv2.Rodrigues(np.radians(np.array(p[3:6],float))); E=np.eye(4); E[:3,:3]=A; E[:3,3]=piv+np.array(p[:3])-A@piv; return E
def cost(p,show=False):
    # label image: read the shading back through the position buffer would be slow; draw each colour as its own pass instead
    e=0; _,b=Vw.draw(K,R_,x[3:6],{who:pose(p)}); return b
fc=c; Dk={}
allk=sorted(set(sum(col.values(),[])))
D2={'rest':(v,f[~np.isin(c,allk)],np.zeros((~np.isin(c,allk)).sum(),int)),**{k:(v,f[np.isin(c,cc)],np.zeros(np.isin(c,cc).sum(),int)) for k,cc in col.items()}}; V2=View(D2,W,Hh); ids={k:i for i,k in enumerate(D2,1)}
def L(p):
    E=pose(p); _,b=V2.draw(K,R_,x[3:6],{n:E for n in D2}); return b[...,3]
def C(p):
    i=L(p); e=0
    for k in col: r=(i==ids[k])&roi[k]; w=roi[k]; d=r^M[k]&w; e+=(np.abs(DT[k])*d).sum()/M[k].sum()+.3*d.sum()/M[k].sum()*4
    return e+.002*sum(q*q for q in p[3:6])
print('design pose cost',round(C([0]*6),3)); t0=time.time(); best=None
for s in([0,0,0,0,0,0],[4,0,0,0,0,0],[3,-2,2,0,0,8],[3,0,2,0,0,-8],[2,2,3,5,5,0],[4,-2,0,-5,-5,0]) :
    r=minimize(C,s,method='Nelder-Mead',options=dict(initial_simplex=np.vstack([s]+[np.array(s)+d for d in np.diag([2,2,2,6,6,6.])]),maxiter=260,xatol=.05,fatol=.002)); print(np.round(r.x,2),round(r.fun,3),round(time.time()-t0,1))
    if best is None or r.fun<best.fun: best=r
np.save(f'projects/family_four_heart/base/fit_chk/pose_{who}.npy',best.x); E=pose(best.x)
i=cv2.resize(L(best.x),(1500,2000),interpolation=cv2.INTER_NEAREST); o=np.clip(im.astype(float)*1.8,0,255).astype('uint8')
for k,cc in ids.items():
    if k=='rest': continue
    g=(i==cc).astype('uint8'); g=cv2.morphologyEx(g,cv2.MORPH_GRADIENT,np.ones((3,3))); o[g>0]=[0,255,0]
i=cv2.resize(L([0]*6),(1500,2000),interpolation=cv2.INTER_NEAREST)
for k,cc in ids.items():
    if k=='rest': continue
    g=(i==cc).astype('uint8'); g=cv2.morphologyEx(g,cv2.MORPH_GRADIENT,np.ones((3,3))); o[g>0]=[255,255,0]
Image.fromarray(o[450:1300]).save(f'projects/family_four_heart/base/fit_chk/pose_{who}.jpg')
