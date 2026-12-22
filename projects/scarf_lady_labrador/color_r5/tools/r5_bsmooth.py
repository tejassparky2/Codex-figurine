"""r5_bsmooth.py IN OUT [--sig .3] : smooth the outline of both brows once more after the tail retouch (cgs csmooth.smooth_line, the tool r5_brows uses).
Only the skin|black line within 0.9 mm of the brow pads moves; eye features stay fixed."""
from c5 import *
import r6, csmooth
from scipy.spatial import cKDTree
import scipy.sparse as sp, scipy.sparse.csgraph as cg
SIG=float(sys.argv[sys.argv.index("--sig")+1]) if "--sig" in sys.argv else .3
D=load(sys.argv[1]); V,F,L=D["v"],D["f"],D["l"]; n0=len(F); cen=V[F].mean(1)
a,b=adj(F); k=(L[a]==BLACK)&(L[b]==BLACK); nc,comp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n0,n0)),directed=False)
d=dict(v=V,f=F,l=L,protect=D["protect"].copy(),cap=np.zeros(n0,bool),src=np.arange(n0))
for s,c,r in (("L",(-36.4,-41.0,123.1),5.5),("R",(-25.5,-38.6,126.8),5.5)):
    V,F,L=d["v"],d["f"],d["l"]; cen=V[F].mean(1); c=np.array(c)
    if s=="L": cc=comp
    i=np.flatnonzero((np.linalg.norm(cen[:n0]-c,axis=1)<1.2)&(D["l"]==BLACK)); pad0=np.flatnonzero(comp==np.bincount(comp[i]).argmax())   # the pad = black piece at the centre (old face ids)
    padc=D["v"][D["f"][pad0]].mean(1); dd,_=cKDTree(padc).query(cen); nearpad=dd<.9
    other=d["protect"]&~((L==BLACK)&(dd<.05))&~((L==SKIN)&nearpad)                 # eye white / iris / lash / hair stay fixed
    pr=d["protect"].copy(); d["protect"]=other; fixed=r6.design_fixed(V,F,other,.4,cen)
    may=nearpad&~fixed&np.isin(L,[SKIN,BLACK])
    d,ci=csmooth.smooth_line(d,may,SKIN,BLACK,sigma=SIG,band=.45,min_len=1.0,select=csmooth.near_anchors([c],tol=r+.5,min_len=1.0),fixed=fixed|d["cap"],name="her_"+s,artefact=.05)
    print(s,{k:v for k,v in ci.items() if k!="chains"})
par=d["src"]; out={k:(v[par] if k not in("v","f","l","protect") and len(v)==n0 else v) for k,v in D.items()}
out.update(v=d["v"],f=d["f"],l=d["l"],protect=D["protect"][par])
if "parent" in D: out["parent"]=D["parent"][par]
save(sys.argv[2],out); print("faces",n0,"->",len(d["f"]),"open/nonmanifold",edges(d["f"]))
