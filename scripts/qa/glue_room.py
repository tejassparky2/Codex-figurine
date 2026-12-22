"""glue_room.py NAME=mesh.npz[:hit.npy] ... [--gel .25] [--scar .15] : is there room for the glue on every glue face, and is it thin enough for super glue gel?
hit.npy = faces the print supports touched (support_touch.py --save).  Per joint: area by gap band, the area where a support mark lies on one of the faces, and the room left there after --scar mm of roughness."""
import argparse,itertools,numpy as np
from scipy.spatial import cKDTree
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('parts',nargs='+'); p.add_argument('--gel',type=float,default=.25); p.add_argument('--scar',type=float,default=.15); a=p.parse_args()
def load(t):
    f,_,h=t.partition(':'); z=np.load(f); V=z['v'].astype(float); F=z['f'].astype(np.int64); T=V[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-15; H=np.zeros(len(F),bool)
    if h: H[np.load(h)]=True
    k=np.repeat(np.arange(len(F)),np.maximum(1,np.ceil(ar/2/.03)).astype(int)); r=np.random.default_rng(0); u=r.random((len(k),2)); s=u.sum(1)>1; u[s]=1-u[s]; return dict(q=T[k,0]+u[:,:1]*(T[k,1]-T[k,0])+u[:,1:]*(T[k,2]-T[k,0]),n=n[k],w=(ar/2)[k]/np.bincount(k,minlength=len(F))[k],h=H[k])
M={s.split('=',1)[0]:load(s.split('=',1)[1]) for s in a.parts}
for x,y in itertools.combinations(M,2):
    A,B=M[x],M[y]; d,i=cKDTree(B['q']).query(A['q'],workers=-1,distance_upper_bound=1.2); j=np.nonzero(np.isfinite(d))[0]; j=j[(A['n'][j]*B['n'][i[j]]).sum(1)<-.6]; d=d[j]; i=i[j]; w=A['w'][j]
    if w.sum()<3: continue
    ha,hb=A['h'][j],B['h'][i]; hit=ha|hb; left=d-a.scar*(ha.astype(int)+hb)
    print('%-12s area by gap mm: <.12 %5.1f | .12-.25 %6.1f | .25-.35 %6.1f | .35-.5 %6.1f | .5-.8 %5.1f | .8-1.2 %5.1f'%((x+'|'+y,)+tuple(w[(d>=l)&(d<u)].sum() for l,u in ((0,.12),(.12,.25),(.25,.35),(.35,.5),(.5,.8),(.8,1.2)))))
    o=np.argsort(d); c=np.cumsum(w[o]); q=[round(float(d[o][np.searchsorted(c,c[-1]*t)]),2) for t in (.1,.25,.5,.75)]; print('%-12s glue area %.0f mm2, gap p10 / p25 / middle gap / p75 %s'%('',w.sum(),q))
    print('%-12s support marks: on %s %.1f, on %s %.1f mm2; tight there (< .05 mm left) %.1f mm2'%('',x,w[ha].sum(),y,w[hb].sum(),w[hit&(left<.05)].sum()), 'middle', (A['q'][j][hit&(left<.05)].mean(0).round(0) if (hit&(left<.05)).any() else '-'))
