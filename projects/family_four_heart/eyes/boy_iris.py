"""boy: round irises (owner "Boy iris not looks round"): one true circle in the front view; what stuck out beside it goes back to skin"""
from lash import *
def round_iris(M,view,circ,catch,zt,xs,D,nm):
    W=View(M,view); n=W.ids.shape[0]; X,Z=np.meshgrid(np.arange(n)/W.ppm-W.hw,W.hw-np.arange(n)/W.ppm); lab=np.where(W.ids>=0,M.L[np.clip(W.ids,0,None)],-1)
    ci=disk(W,circ[:2],circ[2])[0]; ca=disk(W,catch[:2],catch[2])[0]; wh=((lab==2)|((lab==1)&(ci>-.22)&((X-circ[0])*xs[1]<-.4*circ[2])&(Z<zt)))&(ci<0)&(np.hypot(X-circ[0],Z-circ[1])<circ[2]+2.2); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(.1*W.ppm)+1,)*2); wh=cv2.morphologyEx(wh.astype("u1"),cv2.MORPH_OPEN,k)>0; lb,m=ndi.label(wh); wh=lb==np.bincount(lb[wh]).argmax()
    ws=ndi.gaussian_filter((ndi.distance_transform_edt(wh)-ndi.distance_transform_edt(~wh))/W.ppm,1.5)
    j0,_=facs(M,W,ci,D); j0=j0[np.isin(M.L[j0],(1,2))]; eye0=cKDTree(M.V[M.F[j0]].reshape(-1,3))      # black only where the eye already was (not on the socket wall behind it)
    for g in np.arange(-4.033,4.01,.137):
        for im in (X-g,Z-g):
            sv=np.full(len(M.V),np.nan); m=np.linalg.norm(M.V-W.c,axis=1)<8; Y=M.V[m]; h=W.at(im,Y); d=W.dep(Y); h[(d<D[0])|(d>D[1])|(np.abs(h)>.45)|((W.at(ci,Y)<-.15)&(W.at(ws,Y)<-.1))]=np.nan; sv[m]=h; M.cut(sv)
    for s in (ci,ws,ca): cutat(M,W,s,D)
    i,c=facs(M,W,ci,D); q=W.xy(M.C[i]); w=W.at(ws,M.C[i]); a=W.at(ca,M.C[i]); L=M.L[i]; old=L.copy(); ok=np.isin(L,(0,1,2))&(c>-2.3); A=M.A[i]
    out=ok&(c<=0)&(w<=0); side=(q[:,0]*xs[1]>xs[0]*xs[1])
    L[out&(c>-.6)&(old==2)&(w>-.5)]=np.where(q[:,1]>0,1,0)[out&(c>-.6)&(old==2)&(w>-.5)]; L[out&(c>-.7)&(old==1)&side&(q[:,1]<zt)]=0
    L[ok&(w>0)&(c<=0)]=2; L[ok&(c>0)&((old!=0)|(eye0.query(M.C[i])[0]<.14))]=1; L[ok&(a>0)]=2; M.L[i]=L; print(nm,"changed mm2",{(int(x),int(y)):round(float(A[(old==x)&(L==y)].sum()),2) for x in (0,1,2) for y in (0,1,2) if x!=y})
M=Mesh("eyes/boy_a.npz")
round_iris(M,(-42,-16,90.5,0),(1.05,0,2.33),(1.75,.7,.66),.9,(-1.2,1),(-1.2,4.),"L")
round_iris(M,(-30,-15,88,0),(-1.57,.12,2.15),(-1.0,1.15,.66),1.2,(.9,-1),(-1.,5.),"R")
M.specks(.08,zone=lambda C:(C[:,1]<-10)&(C[:,2]>84)&(C[:,2]<95)); M.save("eyes/boy_b.npz")
