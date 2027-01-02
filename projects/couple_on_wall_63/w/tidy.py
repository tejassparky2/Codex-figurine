"""tidy.py : glue faces get one colour per piece, no black inside her dress; lists small skin islands inside his beard"""
import numpy as np,sys; sys.path[:0]=['projects/family_four_bust/parts']; from who import edges; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
S='projects/couple_on_wall_63/color_r1/work/'
for n in ('him','her'):
    z=dict(np.load(S+n+'0.npz')); v,f,l,cap=z['v'],z['f'].astype(np.int64),z['l'].astype(int),z['cap']; c=v[f].mean(1); a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; A,B,_=edges(f,len(v)); N=len(f)
    if n=='her':
        m=(l==1)&(c[:,2]<60); print('black inside the dress %.1f mm2 -> orange'%a[m].sum()); l[m]=3
    ok=cap[A]&cap[B]&(np.abs(c[A][:,2]-c[B][:,2])<60); flat=np.where(np.abs(c[:,2]-57.64)<.003,1,2); ok&=flat[A]==flat[B]; q=cc(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(N,N)),False)[1]
    for k in np.unique(q[cap]):
        m=(q==k)&cap; e=(m[A]&~cap[B]); g=(m[B]&~cap[A]); lab=np.r_[l[B[e]],l[A[g]]]; L=np.r_[np.linalg.norm(v[f[A[e]]].mean(1)-v[f[B[e]]].mean(1),axis=1),np.linalg.norm(v[f[A[g]]].mean(1)-v[f[B[g]]].mean(1),axis=1)]
        if len(lab): w=np.bincount(lab,minlength=7); new=int(w.argmax()); l[m]=new; print(n,'glue face %.0f mm2'%a[m].sum(),'at',c[m].mean(0).round(0),'-> colour',new,w.tolist())
    ok=l[A]==l[B]; q=cc(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(N,N)),False)[1]; ar=np.bincount(q,a)
    for k in np.flatnonzero((ar<14)&(ar>.02)): m=q==k; print('   island colour',l[m][0],'%.2f mm2'%ar[k],'at',c[m].mean(0).round(1)) if not z['protect'][m].all() else None
    z['l']=l; np.savez(S+n+'1.npz',**z)
