"""thinnest cuts through the two new arms, the walls of the boy's hollow end, and the glue gap under both hands on dad's back"""
import numpy as np, arm_pieces as A
from scipy.spatial import cKDTree
from scipy import ndimage as nd
G=A.G; R=A.O.parent/'ready'
def mod(m,G):  # area, smallest section modulus (mm3) of a cut
    i,j=np.nonzero(m); q=np.c_[i,j]*G; a=len(q)*G*G; c=q-q.mean(0); C=(c.T@c)*G*G; w,U=np.linalg.eigh(C); return a,min((w[k]+a*G*G/12)/(np.abs(c@U[:,k]).max()+G/2) for k in (0,1))
import sys
MF,BF=(sys.argv[1:3]+[None,None])[:2]
z=np.load(MF or R/'w7_mom/mom.npz'); g=A.Grid((-21,14,8,32,64,96)); o=g.inside(z['v'].astype(float),z['f'].astype(int)); print('MOM arm, cuts across x (hand at -20 .. elbow +4)')
for x in range(-18,5,2):
    i=int(round((x+21)/G)); L,n=nd.label(o[i]);
    if not n: continue
    s=nd.sum(o[i],L,range(1,n+1)); yz=[nd.center_of_mass(L==k+1) for k in range(n)]; k=max((k for k in range(n) if yz[k][0]*G+8>12),key=lambda k:s[k],default=None)
    if k is None: continue
    a,W=mod(L==k+1,G); print('  x %3d area %5.1f mm2 modulus %5.1f mm3 -> breaks at %4.0f N on the fingertips (lever %d mm, 40 MPa along the layers)'%(x,a,W,40*W/max(x+19.5,1),x+19.5))
M_=np.load(R/'w7_arm/plate_stand_M.npy'); b=np.load(BF or R/'w7_arm/boyarm.npz'); V=b['v'].astype(float)@M_.T; V-=V.min(0); F=b['f'].astype(int); lo=V.min(0)-1; hi=V.max(0)+1; g2=A.Grid((lo[0],hi[0],lo[1],hi[1],lo[2],hi[2])); p=g2.inside(V,F); print('BOY arm, printed layers (weak direction, 20 MPa), height from the plate')
for h in (1.5,2,3,4,5,6,8,10,12,14,16,18,20,22):
    m=p[:,:,int(round((h-lo[2])/G))]; L,k=nd.label(m); s=nd.sum(m,L,range(1,k+1)); a,W=mod(m,G) if m.any() else (0,0); print('  z %4.1f area %5.1f mm2 in %d piece(s) modulus %5.1f mm3'%(h,a,k,W), 'breaks at %4.0f N (lever %d mm)'%(20*W/max(24.5-h,1),24.5-h))
dt=nd.distance_transform_edt(p)*G*2; sk=(dt>=nd.maximum_filter(dt,3)-1e-6)&p; zz=np.arange(p.shape[2])*G+lo[2]
for h0,h1 in ((1,3),(3,5),(5,7)): q=dt[:,:,(zz>=h0)&(zz<h1)][sk[:,:,(zz>=h0)&(zz<h1)]]; print('  hollow end walls z %d-%d thickness mm p2/p10/p50'%(h0,h1),np.percentile(q,[2,10,50]).round(2))
D=A.PARTS['dad']; r=np.random.default_rng(0); Dv,Df=np.asarray(D[0],float),np.asarray(D[1]); T=Dv[Df]; c=T.mean(1); k=(c[:,1]>8)&(c[:,2]>50)&(c[:,2]<95); t=cKDTree(np.vstack([c[k],T[k].reshape(-1,3)]))
for nme,f,box in (('mom hand',MF or R/'w7_mom/mom.npz',(-21,-6,73,88)),('boy hand',BF or R/'w7_arm/boyarm.npz',(-21,-5,58,74))):
    z=np.load(f); V=z['v'].astype(float);F=z['f']; T=V[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; n/=2*a[:,None]+1e-15; C=T.mean(1); m=(C[:,0]>box[0])&(C[:,0]<box[1])&(C[:,2]>box[2])&(C[:,2]<box[3])&(n[:,1]<-.5)&(C[:,1]>10); d=t.query(C[m],workers=-1)[0]; w=a[m]; o=np.argsort(d); cw=np.cumsum(w[o])/w.sum(); print(nme,'under-side area %.0f mm2, gap to dad p5/p25/p50/p75/p95'%w.sum(),[round(float(d[o][np.searchsorted(cw,q)]),2) for q in (.05,.25,.5,.75,.95)])
