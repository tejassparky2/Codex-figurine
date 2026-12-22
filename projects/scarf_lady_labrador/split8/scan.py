import sys; sys.path.insert(0,'scripts')
import numpy as np, pause_plan as pp
from concurrent.futures import ProcessPoolExecutor
z=np.load(sys.argv[1]); F=z['f'].astype(np.int64); L=z['l'].astype(np.int64)+1; V0=np.asarray(z['v'],float); N=['','skin','black','white','blue','yellow','grey','cream','pink']
def one(q):
    y,t=q; c,s=np.cos(np.radians(y)),np.sin(np.radians(y)); V=pp.tilt(V0@np.array([[c,s,0],[-s,c,0],[0,0,1]]),t); r,_,_=pp.slot_ranges(V,F,L); pl=pp.assign_heads_min_pauses(r,4,.3,node_cap=20000); return y,t,None if pl is None else pp.count_stops(pl)
if __name__=='__main__':
    Q=[(y,t) for t in [0]+list(range(-60,0,5))+[5,10] for y in (range(-90,100,15) if t else [0])]
    R=[one(q) for q in Q] if len(Q)<4 else list(ProcessPoolExecutor(5).map(one,Q,chunksize=4))
    ok=sorted([(r[2][0],r[1],r[0],[(round(a,1),round(b,1),len(i)) for a,b,i in r[2][1]]) for r in R if r[2]],key=lambda x:x[0]); print(len(ok),'of',len(R),'work'); [print(o) for o in ok[:14]]
    r,_,_=pp.slot_ranges(pp.tilt(V0,0),F,L); print({N[k]:(np.round(x['z'],2).tolist(),[np.round(g,1).tolist() for g in x.get('gaps',[]) if g[1]-g[0]>1]) for k,x in r.items()})
