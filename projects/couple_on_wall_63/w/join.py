"""join.py : him + her + our own plain wall block (Tripo's wall size) in one mesh for pictures; prints face marks for art_face.py"""
import numpy as np,sys; sys.path[:0]=['projects/family_four_bust/parts']; from who import edges; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
S='projects/couple_on_wall_63/color_r1/work/'; V=[];F=[];L=[];n=0
for p in ('him','her'):
    z=np.load(S+p+'_f2.npz'); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); V.append(v);F.append(f+n);L.append(l);n+=len(v)
    a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; c=v[f].mean(1); A,B,_=edges(f,len(v)); ok=l[A]==l[B]; q=cc(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(len(f),)*2),False)[1]; ar=np.bincount(q,a)
    for k in np.unique(q[l==2]):
        m=q==k
        if ar[k]>.05: w=v[f[m]].reshape(-1,3); print(p,'white %.2f mm2'%ar[k],'centre',np.average(c[m],0,a[m]).round(2),'x %.2f..%.2f'%(w[:,0].min(),w[:,0].max()),'left z %.2f right z %.2f'%(w[w[:,0].argmin(),2],w[w[:,0].argmax(),2]))
x0,x1,y0,y1,z1=-58.85,58.86,-8.12,24.67,57.56; N=24
b=np.array([[x,y,z] for z in (0,z1) for y in (y0,y1) for x in (x0,x1)],float); g=np.array([[0,2,1],[1,2,3],[4,5,6],[5,7,6],[0,1,4],[1,5,4],[2,6,3],[3,6,7],[0,4,2],[2,4,6],[1,3,5],[3,7,5]])
V.append(b);F.append(g+n);L.append(np.full(12,5)); np.savez(S+'final.npz',v=np.concatenate(V),f=np.concatenate(F),l=np.concatenate(L)); print('final',sum(map(len,F)))
