"""girl + mom: the men's simple lash (owner 2026-12-18 "Do same men simple eye lashesh for both girls ... cut that extra sculpted clay of lashesh"): spikes flattened to skin, smooth tapering black line"""
from lash import *
def men(M,view,root,low,box,D,rch=1.,nm="",wh=(1,)):
    W=View(M,view); P=np.r_[spl(root,False),np.array(low,float)]; im=union(W,P); side=np.sign(root[-1][0]-root[0][0])
    for it in range(3): w,V=flat(M,W,im,box,rch,D); print(nm,"folded, tiny",bent(V,M.F,w)); M.V=V
    m=np.flatnonzero(np.linalg.norm(M.V-W.c,axis=1)<W.hw*1.6); X=M.V[m]; tt=W.at(im,X); d=W.dep(X); q=W.xy(X); wb=np.zeros(len(M.V),bool); wb[M.F[np.isin(M.L,(2,6))]]=True     # iron the band: no ripple where the spikes stood
    k=m[(tt<.5)&(tt>-1.3)&(d>D[0])&(d<D[1])&(box(q[:,0],q[:,1])|box(q[:,0]+.35*side,q[:,1]))&~wb[m]]; N=len(M.V); e=np.unique(np.sort(np.r_[M.F[:,[0,1]],M.F[:,[1,2]],M.F[:,[2,0]]],1),axis=0); G=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr()[k]; dg=np.asarray(G.sum(1)).ravel()[:,None]
    t0=W.at(im,M.V[k]); lam=.6*np.clip(np.minimum((.5-t0)/.2,(1.3+t0)/.3),0,1)[:,None]; V0=M.V.copy()
    for _ in range(25): M.V[k]+=lam*(G@M.V/dg-M.V[k])
    print(nm,"iron max move",np.linalg.norm(M.V-V0,axis=1).max().round(2)); cutat(M,W,im,D)
    i,t=facs(M,W,im,D); q=W.xy(M.C[i]); A=M.A; b=box(q[:,0],q[:,1])
    o=i[b&(t<0)&(t>-rch-.35)&np.isin(M.L[i],wh)]; M.L[o]=0; n=i[b&(t>0)&(M.L[i]==0)&lashzone(q,root,side)]; M.L[n]=1; print(nm,"black off mm2",A[o].sum().round(2),"on",A[n].sum().round(2))
