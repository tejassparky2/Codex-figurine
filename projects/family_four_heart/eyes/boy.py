from lash import *
M=Mesh("ready/parts4/boy.npz"); n0=len(M.F)
for nm,view,ball,top,box in (
 ("L",(-42,-16,90.5,0),None,[(.9,1.2),(.9,2.62),(.2,2.66),(-.55,2.6),(-1.25,2.33),(-1.8,1.85),(-2.15,1.35),(-2.36,.85),(-2.4,.5),(-2.22,.12),(-2.0,-1.0),(1.2,-2.6),(3.2,-.5)],lambda x,z:(x<-.35)&(z>.0)&(z<3.1)),
 ("R",(-30,-15,88,0),None,[(-1.6,1.5),(-1.6,2.88),(-1,2.95),(-.4,2.93),(.3,2.75),(1.0,2.3),(1.47,1.75),(1.77,1.2),(1.93,.7),(1.98,.2),(1.93,-.25),(1.72,-.75),(1.4,-1.6),(-.6,-2.6),(-3.6,-.5)],lambda x,z:(x>-.1)&(x<2.75)&(z>-.85)&(z<3.3))):
    D={'L':(-1.2,4.),'R':(-1.,5.)}[nm]; W=View(M,view); P=np.r_[spl(top[1:-3],False),np.array(top[-3:]+top[:1])]; im=ndi.gaussian_filter(W.sd(P),2)
    for it in range(3): w,V=flat(M,W,im,box,.9,D); print(nm,"folded, tiny",bent(V,M.F,w)); M.V=V
    i,t=facs(M,W,im,D); q=W.xy(M.C[i]); b=((q[:,0]<.75)&(q[:,1]>-.1)&(q[:,1]<3.2) if nm=="L" else (q[:,0]>-1.4)&(q[:,1]>-.85)&(q[:,1]<3.3)); A=M.A
    out=i[b&(t<0)&(t>-1.2)&(M.L[i]==1)&(q[:,0]<2.8)&(q[:,0]>-3.2)]; M.L[out]=0; print(nm,"spike paint off mm2",A[out].sum().round(2))
    inn=i[b&(t>0)&(M.L[i]==0)]; M.L[inn]=1; print(nm,"lash on mm2",A[inn].sum().round(2))
M.save("eyes/boy_a.npz"); print(n0)
