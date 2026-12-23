"""small_pieces.py IN OUT --pal .. colour:mm2 ... : a piece of `colour` smaller than mm2 takes the colour it shares the longest border with; `protect`ed pieces (the white light dot in an eye) stay"""
import sys, numpy as np; from pathlib import Path; R=Path(__file__).resolve().parents[4]; sys.path[:0]=[str(R/'scripts'),str(R/'scripts/qa')]
import npz_store, review_crops as RC; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
z=dict(np.load(sys.argv[1])); N,_=RC.hexes(sys.argv[4]); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; C=V[F].mean(1)
E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); k=E[:,0]*len(V)+E[:,1]; o=np.argsort(k,kind='stable'); m=k[o][1:]==k[o][:-1]; t=np.tile(np.arange(len(F)),3)[o]; a,b=t[:-1][m],t[1:][m]; ln=np.linalg.norm(V[E[o][:-1][m][:,0]]-V[E[o][:-1][m][:,1]],axis=1)
for spec in sys.argv[5:]:
    c,mm=spec.split(':'); s=L[a]==L[b]; n,g=cc(sparse.coo_matrix((np.ones(s.sum()),(a[s],b[s])),shape=(len(F),)*2),directed=False); ar=np.bincount(g,A,n); lab=np.zeros(n,int); lab[g]=L
    for i in np.flatnonzero((ar<float(mm))&((np.bincount(g,A*z['protect'].astype(bool),n)<.5*ar if 'protect' in z else True)|(ar<.2))&((lab==N.index(c)) if c!='any' else True)):
        e=(~s)&((g[a]==i)|(g[b]==i)); q=np.where(g[a[e]]==i,L[b[e]],L[a[e]]); w=np.bincount(q,ln[e],len(N)); f=g==i
        if w.sum()>0:
            L[f]=w.argmax()
            if ar[i]>.3: print(f'{N[lab[i]]} {ar[i]:.2f} mm2 at {np.round(C[f].mean(0),1)} -> {N[w.argmax()]}')
z['l']=L.astype(np.int16); np.savez(sys.argv[2],**z)
