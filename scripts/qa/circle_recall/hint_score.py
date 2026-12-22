"""hint_score.py CACHE_DIR ["[(grow,keep,pin,floor),...]"] : the reviewer names the right colour at 1, 2, 3 points (taken here from the mesh the owner accepted later, so a
perfect reviewer); how much of the wrong paint inside his circles does scripts/auto/fix_spot.py then repair?  First run cuts the 109 circled spots out of the
old meshes into CACHE_DIR (25 s, about 2 GB: use a temp folder), then about 15 s a setting.  2026-12-22: 147 -> 105 / 75 / 62 mm2 with 1 / 2 / 3 points."""
import os,sys,pickle,time,glob,numpy as np
from collections import defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from scipy import sparse
from scipy.sparse.csgraph import connected_components
R=str(Path(__file__).resolve().parents[3]).replace('\\','/')+'/'; sys.path[:0]=[R+'scripts/qa/circle_recall',R+'scripts',R+'scripts/auto',R+'scripts/qa',R]; S=sys.argv[1]
def crop(X,at,r):
    b=np.flatnonzero((np.abs(X.cen-at)<=r).all(1)); v,i=np.unique(X.F[b].ravel(),return_inverse=True); return X.V[v],i.reshape(-1,3),X.L[b]
def cut(j):
    import npz_store
    from judge_sheets import absn
    from fix_spot import Fixer
    (b,a),C,S,k0=j; B,A=[np.load(absn(p)) for p in (b,a)]; fb,fa=Fixer(B['v'],B['f'],B['l']),Fixer(A['v'],A['f'],A['l']); out=[]
    for k,c in enumerate(C):
        at=np.array(c['at'],float); r=float(np.clip(c['radius'] or 1.,1.,2.5)); small=lambda q:tuple(np.asarray(x,'f4' if x.dtype.kind=='f' else 'i4') for x in q); pickle.dump((c,r,small(crop(fb,at,4*r+3.5)),small(crop(fa,at,4*r+3.5))),open(f'{S}/q/{k0+k:03d}.pkl','wb'),4)
    return len(C)
def build(S):
    from meshes import registry; from judge_sheets import exists
    _,C=registry(); by=defaultdict(list); os.makedirs(S+'/q',exist_ok=True)
    for c in C:
        if c['before'] and c['after'] and c['before']!=c['after'] and exists(c['before']) and exists(c['after']): by[(c['before'],c['after'])].append(c)
    J=[]; n=0
    for k,v in sorted(by.items(),key=lambda x:-len(x[1])): J.append((k,v,S,n)); n+=len(v)
    with ProcessPoolExecutor(5) as ex: print(sum(ex.map(cut,J)),'spots cut out')
def one(a):
    f,G=a; from fix_spot import Fixer; from scipy.spatial import cKDTree
    c,r,B,A=pickle.load(open(f,'rb'))
    if len(B[1])+len(A[1])>1500000: return []
    at=np.array(c['at'],float); fb,fa=Fixer(*B),Fixer(*A); o0=fb.patch; C={}
    fb.patch=lambda q,R_:C.setdefault(round(R_,3),None) or C.__setitem__(round(R_,3),o0(q,R_)) or C[round(R_,3)]
    i=np.array(fb.tree.query_ball_point(at,r),int)
    if len(i)<10: return []
    d,j=fa.tree.query(fb.cen[i]); ok=(d<.25)&((fb.n[i]*fa.n[j]).sum(1)>.3); i=i[ok]; w=fb.area[i]
    if w.sum()<.2: return []
    want=fa.L[j[ok]]; L0=fb.L.copy(); out=[]; e=fb.F[i]; loc={}
    ed=np.sort(np.r_[e[:,[0,1]],e[:,[1,2]],e[:,[2,0]]],1); k=ed[:,0].astype('i8')*len(fb.V)+ed[:,1]; o=np.argsort(k,kind='stable'); ff=np.tile(np.arange(len(i)),3)[o]; k=k[o]; m=np.flatnonzero(k[1:]==k[:-1]); x,y=ff[m],ff[m+1]
    for gi,g in enumerate(G):
        fb.L=L0.copy(); H=[]; res=[float((w*(fb.L[i]!=want)).sum())]
        for step in range(3):
            bad=fb.L[i]!=want
            if (w*bad).sum()<.05: res.append(res[-1]); continue
            q=bad[x]&bad[y]&(want[x]==want[y]); n,cp=connected_components(sparse.coo_matrix((np.ones(q.sum()),(x[q],y[q])),shape=(len(i),)*2),directed=False); ar=np.bincount(cp,w*bad,n); t=np.flatnonzero((cp==ar.argmax())&bad)
            good=fb.cen[i[~np.isin(np.arange(len(i)),t)]]; dd=cKDTree(good).query(fb.cen[i[t]])[0] if len(good) else np.ones(len(t)); s=t[dd.argmax()]; H.append((fb.cen[i[s]],int(want[s]))); T=fb.L; fb.L=L0.copy(); fb.solve(at,r,hints=H,**g); res.append(float((w*(fb.L[i]!=want)).sum()))
        out.append((gi,f[-7:-4],c['feature'],c['defect'],float(w.sum()),res))
    return out
if __name__=='__main__':
    t=time.time()
    if not glob.glob(S+'/q/*.pkl'): build(S)
    import ast; G=[dict(zip(('grow','keep','pin','floor'),v)) for v in ast.literal_eval(sys.argv[2] if len(sys.argv)>2 else '[(2.5,.5,.2,.03)]')]; F=sorted(glob.glob(S+'/q/*.pkl')); Q=[]
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(one,[(f,G) for f in F],chunksize=1): Q+=r
    for gi,g in enumerate(G):
        X=[x for x in Q if x[0]==gi and x[5][0]>.02*x[4]]; print(g,len(X),'spots | wrong mm2 with 0,1,2,3 hints',[round(sum(x[5][k] for x in X),1) for k in range(4)],'| worse than before',[sum(x[5][k]>x[5][0]+.01*x[4] for x in X) for k in range(1,4)],'| >= 97 % right',[sum(x[5][k]<.03*x[4] for x in X) for k in range(4)])
    print(round(time.time()-t),'s')
