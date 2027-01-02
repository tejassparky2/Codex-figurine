"""mouth_skin.py : no black in a mouth (RULES 4.3, owner 24 Dec 2026 + 2 Jan 2027 "how many time I have said no black in mouth"): every black patch that is closed in by lips and teeth becomes skin (not white: 8 Dec "why inside has white"); teeth stay white"""
import numpy as np,sys; sys.path[:0]=['projects/family_four_bust/parts']; from who import edges; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
S='projects/couple_on_wall_63/color_r1/work/'
for p,lo,hi in (('him',(-18,-16,100),(-1,2,111)),('her',(8,-8,98),(26,10,112))):
    z=dict(np.load(S+p+'_f2.npz')); v,f,l=z['v'],z['f'].astype(np.int64),z['l'].astype(int); c=v[f].mean(1); a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; A,B,_=edges(f,len(v)); ok=l[A]==l[B]; q=cc(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(len(f),)*2),False)[1]; ar=np.bincount(q,a)
    box=((c>lo)&(c<hi)).all(1)
    for k in np.unique(q[(l==1)&box]):
        m=q==k
        if box[m].all(): l[m]=0; print(p,'black patch %.2f mm2 at'%ar[k],c[m].mean(0).round(1),'-> skin')
        else: print(p,'kept: black %.0f mm2 reaches out of the mouth'%ar[k])
    z['l']=l; np.savez(S+p+'_f3.npz',**z)
