"""winding number on a grid (signed crossings along z): wind.py PART.npz x0 x1 y0 y1 z0 z1"""
import sys, numpy as np
def wind(v,f,xs,ys,zs):
    t=v[f]; A,B,C=t[:,0],t[:,1],t[:,2]; m=(t[:,:,0].min(1)<=xs[-1])&(t[:,:,0].max(1)>=xs[0])&(t[:,:,1].min(1)<=ys[-1])&(t[:,:,1].max(1)>=ys[0]); A,B,C=A[m],B[m],C[m]
    n=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(B[:,1]-A[:,1])*(C[:,0]-A[:,0]); W=np.zeros((len(xs),len(ys),len(zs)),int)
    for i,x in enumerate(xs):
        for j,y in enumerate(ys):
            d=lambda P,Q:(Q[:,0]-P[:,0])*(y-P[:,1])-(Q[:,1]-P[:,1])*(x-P[:,0]); a,b,c=d(B,C),d(C,A),d(A,B); k=((a>0)&(b>0)&(c>0))|((a<0)&(b<0)&(c<0))
            if k.any(): z=(a[k]*A[k,2]+b[k]*B[k,2]+c[k]*C[k,2])/n[k]; s=np.sign(n[k]); W[i,j]=(s[:,None]*(z[:,None]>zs[None])).sum(0)
    return W
if __name__=="__main__":
    b=list(map(float,sys.argv[2:8])); g=[np.arange(b[2*i],b[2*i+1],.35)+.0137 for i in range(3)]
    for p in sys.argv[1].split(","):
        z=np.load(p); print(p.split("/")[-2:],dict(zip(*np.unique(wind(z["v"].astype(float),z["f"],*g),return_counts=True))))
