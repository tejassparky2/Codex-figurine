"""round 4 (owner circled the blunt, notched ends of the eye whites): one true-circle iris, and the white is a clean crescent: it ends in one sharp tip where the lash curve meets the circle.
crescent(M, view, circ, catch, lash curve (tip -> outer corner), side of the white (+1 right / -1 left), D, name)"""
from lash import *
def crescent(M,view,circ,catch,lash,sg,D,nm):
    W=View(M,view); n=W.ids.shape[0]; X,Z=np.meshgrid(np.arange(n)/W.ppm-W.hw,W.hw-np.arange(n)/W.ppm); lab=np.where(W.ids>=0,M.L[np.clip(W.ids,0,None)],-1)
    ci=disk(W,circ[:2],circ[2])[0]; ca=disk(W,catch[:2],catch[2])[0]; P=spl(lash,False)
    lo=ndi.gaussian_filter(W.sd(np.r_[P,[(P[-1,0]+sg*.6,P[-1,1]-.3),(P[-1,0]+sg*.6,-5),(circ[0],-5),(circ[0],P[0,1]-.5)]]),1)          # below the lash curve
    ball=(lab==2)|((lab==1)&(ci>-.45)&((X-circ[0])*sg>.4*circ[2])); wh=ball&(ci<0)&((X-circ[0])*sg>-.6*circ[2])&(np.hypot(X-circ[0],Z-circ[1])<circ[2]+2.6)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(.1*W.ppm)+1,)*2); wh=cv2.morphologyEx(wh.astype("u1"),cv2.MORPH_CLOSE,k); wh=(cv2.morphologyEx(wh,cv2.MORPH_OPEN,k)>0); fill=(np.abs(ci)<.5)&(lo>-.05)&((X-circ[0])*sg>0)&(Z>circ[1])&(ci<0); wh|=fill; wh&=lo>0; lb,_=ndi.label(wh); wh=lb==np.bincount(lb[wh]).argmax()
    ws=ndi.gaussian_filter((ndi.distance_transform_edt(wh)-ndi.distance_transform_edt(~wh))/W.ppm,1)
    j0,_=facs(M,W,ci,D); j0=j0[np.isin(M.L[j0],(1,2))]; eye0=cKDTree(M.V[M.F[j0]].reshape(-1,3))
    for g in np.arange(-5.033,5.01,.137):
        for im in (X-g,Z-g):
            sv=np.full(len(M.V),np.nan); m=np.linalg.norm(M.V-W.c,axis=1)<8; Y=M.V[m]; h=W.at(im,Y); d=W.dep(Y); h[(d<D[0])|(d>D[1])|(np.abs(h)>.45)|((W.at(ci,Y)<-.15)&(W.at(ws,Y)<-.15))]=np.nan; sv[m]=h; M.cut(sv)
    for s in (ci,ws,ca): cutat(M,W,s,D)
    i,c=facs(M,W,ci,D); q=W.xy(M.C[i]); w=W.at(ws,M.C[i]); a=W.at(ca,M.C[i]); lw=W.at(lo,M.C[i]); L=M.L[i]; old=L.copy(); ok=np.isin(L,(0,1,2))&(c>-2.7); A=M.A[i]; near=eye0.query(M.C[i])[0]<.14
    s=(q[:,0]-circ[0])*sg; out=ok&(c<=0)&(w<=0); top=(lw<=0)&(q[:,1]>circ[1])
    L[out&(old==2)&top]=1; L[out&(old==2)&~top]=0
    L[out&(old==1)&~top&(q[:,1]<lash[-1][1])&(c>-.8)&(s>-.3*circ[2])]=0; L[out&(old==1)&(s<0)&(c>-.9)&(q[:,1]<circ[1]+.15*circ[2])]=0
    L[ok&(w>0)&(c<=0)]=2; L[ok&(c>0)&((old!=0)|near)]=1; L[ok&(a>0)]=2; M.L[i]=L
    print(nm,"changed mm2",{(int(x),int(y)):round(float(A[(old==x)&(L==y)].sum()),2) for x in (0,1,2) for y in (0,1,2) if x!=y})
if __name__=="__main__":
    M=Mesh("eyes/mom_c.npz")
    crescent(M,(8.5,-13,113,0),(1.0,-.47,2.58),(1.95,.48,.67),[(-.85,1.3),(-1.3,1.15),(-1.75,.85),(-2.2,.35),(-2.55,-.12),(-2.75,-.4)],-1,(-3,4),"mom L")
    crescent(M,(22,-15,112,0),(-1.9,-.42,2.42),(-1.0,.5,.67),[(-.5,1.57),(0,1.6),(.5,1.47),(1.05,1.07),(1.65,.45),(2.1,-.02),(2.5,-.5)],1,(-3,4),"mom R")
    M.specks(.08,zone=lambda C:(C[:,1]<-8)&(C[:,2]>108)&(C[:,2]<117)); M.save("eyes/mom_d.npz")
    M=Mesh("eyes/boy_b.npz")
    crescent(M,(-42,-16,90.5,0),(1.05,0,2.33),(1.75,.7,.66),[(-.9,1.22),(-1.25,1.08),(-1.6,.75),(-1.95,.32),(-2.2,.02)],-1,(-1.2,4),"boy L")
    crescent(M,(-30,-15,88,0),(-1.57,.12,2.15),(-1.0,1.15,.66),[(-.02,1.56),(.35,1.5),(.75,1.2),(1.15,.72),(1.48,.27),(1.78,-.12)],1,(-1,5),"boy R")
    M.specks(.08,zone=lambda C:(C[:,1]<-10)&(C[:,2]>84)&(C[:,2]<95)); M.save("eyes/boy_c.npz")
