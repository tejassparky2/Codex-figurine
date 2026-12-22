"""glue_strength.py NAME=mesh.npz ... [--out joints.json] : is every glued joint big and close enough to survive shipping?  (owner 2026-12-22)
For every pair: the surface that faces the partner, by glue gap (<= .15 / .3 / .5 / .8 mm), its middle, how wide it spreads, and the area per direction (a joint that faces only one way can peel off).
Strength figure: area with gap <= .5 mm x 3 MPa (cyanoacrylate gel on rough PLA; good prints reach 5-8), against weight x 100 g (parcel dropped 0.8-1 m in a padded box) = safety factor."""
import argparse, json, itertools, numpy as np
from scipy.spatial import cKDTree
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('parts',nargs='+'); p.add_argument('--out'); a=p.parse_args()
def load(f):
    z=np.load(f); V=z['v'].astype(float); F=z['f'].astype(np.int64); T=V[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-15; vol=abs(np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()/6)
    k=np.repeat(np.arange(len(F)),np.maximum(1,np.ceil(ar/2/.03)).astype(int)); r=np.random.default_rng(0); u=r.random((len(k),2)); s=u.sum(1)>1; u[s]=1-u[s]; q=T[k,0]+u[:,:1]*(T[k,1]-T[k,0])+u[:,1:]*(T[k,2]-T[k,0]); w=(ar/2)[k]/np.bincount(k,minlength=len(F))[k]
    return dict(q=q,n=n[k],w=w,t=cKDTree(q),vol=vol)
M={s.split('=')[0]:load(s.split('=')[1]) for s in a.parts}; R={}
for x,y in itertools.combinations(M,2):
    A,B=M[x],M[y]
    if len(A['q'])>len(B['q']): A,B=B,A
    d,i=B['t'].query(A['q'],workers=-1,distance_upper_bound=1.0); ok=np.isfinite(d); j=np.nonzero(ok)[0]; op=(A['n'][j]*B['n'][i[ok]]).sum(1)<-.6; j=j[op]; d=d[j]; w=A['w'][j]; n=A['n'][j]; q=A['q'][j]
    if w[d<.8].sum()<3: continue
    g=d<=.5; ar={str(t):round(float(w[d<=t].sum()),1) for t in (.15,.3,.5,.8)}; c=(q[g]*w[g,None]).sum(0)/w[g].sum() if g.any() else q.mean(0); f=(n[g]**2*w[g,None]).sum(0); m=min(A['vol'],B['vol'])*1.24e-6*.45
    N=3*ar['0.5']; load=m*9.81*100; R[x+'|'+y]=dict(area_by_gap=ar,gap_median=round(float(np.median(d[d<.8])),2),middle=c.round(1).tolist(),spread=np.ptp(q[g],0).round(1).tolist() if g.any() else None,area_facing_xyz=f.round(1).tolist(),holds_N=round(N),lighter_part_g=round(m*1000,1),load_100g_N=round(load,1),safety=round(N/load,1)); print(x+'|'+y,json.dumps(R[x+'|'+y]))
if a.out: json.dump(R,open(a.out,'w'),indent=1)
