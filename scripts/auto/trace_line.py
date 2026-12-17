"""trace_line.py : move one colour edge onto a line traced on the bare clay.
lift(V,F, centre, cam, pts, elev) : picture pixels of a quick_render shot (square, N px) -> first hit of the exact ray (nearest-vertex picking was 0.2 mm off on a surface seen edge-on).
cut_to_line(V,F,L,arrays,C,a,b) : smooth 3D curve through C, conforming cut, colour a on one side (its side today) and b on the other within `reach` mm.
TRACE AT THE FOOT OF THE WALL: look along the surface from where the customer looks (front), not from the side; from the side a wall of hair hides its own foot (couple bust 2026-12-18: skin-coloured hair wall seen from the front)."""
import math, numpy as np; from scipy.ndimage import gaussian_filter1d; from scipy.spatial import cKDTree; from pipeline.conforming_cut import split
def lift(V,F,centre,cam,pts,elev=12,N=1000):
    y,t,tg=cam; a=math.radians(y); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); e=math.radians(elev); d=np.array([0,math.cos(e),-math.sin(e)]); w=(V-centre)@R.T-(tg-d*1400); o=[]
    for x,q in pts:
        r=d+np.array([1.,0,0])*(x-N/2)/(N/2)*t+np.cross([1.,0,0],d)*(N/2-q)/(N/2)*t; r/=np.linalg.norm(r); q_=np.linalg.norm(w-(w@r)[:,None]*r,axis=1)<.8; f=F[q_[F].any(1)]; a0=w[f[:,0]]; e1=w[f[:,1]]-a0; e2=w[f[:,2]]-a0
        h=np.cross(r,e2); D=(e1*h).sum(1); D[np.abs(D)<1e-15]=np.nan; u=-(a0*h).sum(1)/D; k=np.cross(-a0,e1); v=(k@r)/D; m=(e2*k).sum(1)/D; m[~((u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6))]=np.nan; o.append(centre+(r*np.nanmin(m)+tg-d*1400)@R)
    return np.array(o)
def cut_to_line(V,F,L,arrays,C,a,b,sigma=.3,reach=2.,off_max=1.4,ends=.3):
    print("trace_line: largest gap between points %.2f mm"%np.linalg.norm(np.diff(C,axis=0),axis=1).max())
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; u=np.arange(0,l[-1],.04); K=np.stack([np.interp(u,l,C[:,i]) for i in range(3)],1); K=gaussian_filter1d(K,sigma/.04,axis=0,mode="nearest"); T=np.gradient(K,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; TK=cKDTree(K)
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); G=V[F].mean(1); near=np.flatnonzero(TK.query(G,distance_upper_bound=1.5)[0]<1.5); nn=fn[near]; M=np.array([nn[i].sum(0) for i in cKDTree(G[near]).query_ball_point(K,1.)]); M/=np.linalg.norm(M,axis=1)[:,None]; M=gaussian_filter1d(M,20,axis=0,mode="nearest"); M/=np.linalg.norm(M,axis=1)[:,None]; B=np.cross(M,T); e=int(ends/.04)
    def field(P):
        d,k=TK.query(P,distance_upper_bound=3); s=np.full(len(P),np.nan); m=np.isfinite(d)&(k>e)&(k<len(K)-1-e); w=P[m]-K[k[m]]; o=(w*M[k[m]]).sum(1); x=(w*B[k[m]]).sum(1); x[np.abs(o)>off_max]=np.nan; s[m]=x; return s
    g=field(V[np.unique(F[L==a])]); B*=np.sign(np.nanmedian(g[np.abs(g)<1.5])); s=field(V); s[np.abs(s)>.5]=np.nan; V,F,arr,*_=split(V,F,s,[L]+list(arrays)); L=arr[0]; c=field(V[F].mean(1)); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
    p=(c>0)&(c<reach)&(L==b); q=(c<0)&(c>-reach)&(L==a); print("trace_line: %.2f mm2 -> colour %d, %.2f mm2 -> colour %d"%(ar[p].sum(),a,ar[q].sum(),b)); L=L.copy(); L[p]=a; L[q]=b; return V,F,L,arr[1:],field
