import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *
from scipy.spatial import cKDTree
D=parts(['mom','girl']); mv,mf,ml=D['mom']; gv,gf,gl=D['girl']
def sam(v,f,l):
    t=v[f]; P=np.vstack([t.mean(1),(t[:,0]*2+t[:,1]+t[:,2])/4,(t[:,1]*2+t[:,0]+t[:,2])/4,(t[:,2]*2+t[:,1]+t[:,0])/4]); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1)/2; n/=2*a[:,None]+1e-12; return P,np.tile(n,(4,1)),np.tile(a/4,4),np.tile(l,4)
mp,mn,ma,mL=sam(mv,mf,ml); gp,gn,ga,gL=sam(gv,gf,gl); lo=gp.min(0)-3; hi=gp.max(0)+3; k=((mp>lo)&(mp<hi)).all(1); mp,mn,ma,mL=mp[k],mn[k],ma[k],mL[k]; T=cKDTree(mp); print('points',len(mp),len(gp))
NAME={0:'skin',1:'hair',2:'white',5:'red shorts',7:'bag',8:'blue shorts',10:'clogs',11:'black',4:'gold',9:'silver',3:'brown'}
d=np.array([2.71,-3.09,0.])
for s in (0,.1,.25,.5,.75,1.0):
    q=gp+d*s; near=np.where(True)[0] if False else np.arange(len(q)); r,i=T.query(q,distance_upper_bound=1.2,workers=-1); ok=np.isfinite(r); sg=np.full(len(q),9.); sg[ok]=((q[ok]-mp[i[ok]])*mn[i[ok]]).sum(1)
    inside=ok&(sg<-.05)&(r<1.2); close=ok&(sg>=-.05)&(r<.35); print(f'\ngirl {4.1*s:.1f} mm out: inside {ga[inside].sum():.1f} mm2 (deepest {-sg[inside].min() if inside.any() else 0:.2f}), closer than 0.35 mm {ga[close].sum():.0f} mm2')
    for nm,m in(('hit',inside),('close',close)):
        if m.sum()<5: continue
        c=(q[m]/np.array([6,6,8])).round().astype(int); u,inv=np.unique(c,axis=0,return_inverse=True); inv=inv.ravel(); A=np.bincount(inv,ga[m]); 
        for j in np.argsort(-A)[:7]:
            w=np.where(m)[0][inv==j]; print('  ',nm,'z',round(float(q[w,2].mean())-14,0),'x',round(float(q[w,0].mean()),0),'y',round(float(q[w,1].mean()),0),round(A[j],1),'mm2 girl',NAME.get(int(np.bincount(gL[w].astype(int)).argmax())),'mom',NAME.get(int(np.bincount(mL[i[w]].astype(int)).argmax())))
