"""dad, round 5: the back of his picture-right brow was left skin behind the black (seen from the side only): black up to the clay fold.
dad_brow.py IN OUT"""
from lash import *; import bare_edge as BE
M=Mesh(sys.argv[1]); W=View(M,(-2.5,-13,126,-90))
P=spl([(-3.7,3.95),(-3.2,3.68),(-2.6,3.36),(-2.1,3.0),(-1.6,2.45),(-1.1,1.72),(-.65,.98),(-.2,.22),(.2,-.5),(.6,-1.25),(.95,-1.95)],False)
up=ndi.gaussian_filter(W.sd(np.r_[P,[(-3,-3),(-6,1)]]),1.5)
def zone(X): q=W.xy(X); d=W.dep(X); return (q[:,0]>-3.8)&(q[:,0]<1.1)&(q[:,1]>-2.1)&(q[:,1]<4.1)&(np.abs(d)<5)
m=zone(M.V); sv=np.full(len(M.V),np.nan); t=W.at(up,M.V[m]); t[np.abs(t)>1.1]=np.nan; sv[m]=t; M.cut(sv); C=M.C; i=np.flatnonzero(zone(C)&np.isin(M.L,(0,1))); t=W.at(up,C[i]); q=W.xy(C[i]); old=M.L[i].copy(); L=old.copy(); L[(t>0)&(t<1.0)&(q[:,1]>-.9)]=1; L[(t<=0)&(t>-.7)]=0; M.L[i]=L; A=M.A[i]; print("to black mm2",A[(old==0)&(L==1)].sum().round(2),"to skin",A[(old==1)&(L==0)].sum().round(2))
M.specks(.1,zone=zone); M.save(sys.argv[2])
