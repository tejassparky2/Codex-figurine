"""tile2.py : the square skin piece beside her neck (owner circle 31 Dec 02:26 "in women that piece looks odd"): skin paint on the collar wall inside the hair, left from the first head cut -> hair colour.  Works on heads/w/w_head_u1.npz (source of wob2.py) -> heads/w/w_head_u1.npz stays, writes wob2/w/w_src.npz"""
import numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
z=np.load('projects/couple_remote_bag/heads/w/w_head_u1.npz'); v,f,l=z['v'],z['f'],z['l'].copy(); c=v[f].mean(1); A=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); n=np.tile(np.arange(len(f)),3); k=e[:,0].astype(np.int64)*len(v)+e[:,1]; o=np.argsort(k,kind='stable'); ks,ns=k[o],n[o]; m=ks[1:]==ks[:-1]; a,b=ns[:-1][m],ns[1:][m]; s=l[a]==l[b]; N,L=connected_components(coo_matrix((np.ones(s.sum()),(a[s],b[s])),(len(f),)*2),False)
R=np.hypot(c[:,0]+21,c[:,1]-1.2); done=0
for i in np.unique(L[(l==0)&(R<10.8)&(c[:,2]<84)]):
    q=L==i; ar=A[q].sum(); lo,hi=v[f[q]].reshape(-1,3).min(0),v[f[q]].reshape(-1,3).max(0); print('skin patch %.1f mm2'%ar,'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]))
    if ar<140: l[q]=1; done+=ar
N3=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); N3/=np.maximum(np.linalg.norm(N3,axis=1),1e-12)[:,None]; rad=np.c_[c[:,0]+21,c[:,1]-1.2]/np.maximum(R,1e-6)[:,None]; dot=(N3[:,:2]*rad).sum(1)
w=(l==0)&(np.abs(R-9.6)<.14)&(np.abs(dot)>.97)&(c[:,2]<84)|(l==0)&(R<10.6)&(np.abs(N3[:,2])>.97)&(c[:,2]<80.5)&(np.abs(c[:,2]-np.round(c[w0,2].min() if (w0:=(l==0)&(np.abs(R-9.6)<.14)&(np.abs(dot)>.97)&(c[:,2]<84)).any() else 0,1))<.35)      # the round wall itself (radius 9.6) and its flat lower rim, never the jaw
Rv=np.hypot(v[:,0]+21,v[:,1]-1.2); w|=(l==0)&(np.abs(Rv[f]-9.6)<.16).all(1)&(v[f][:,:,2].max(1)<84.3)      # long thin triangles of the wall: judged by their corners
V9=np.zeros(len(v),bool); V9[f[w].ravel()]=True
for _ in range(3):                                      # slivers between the wall and the hair that stay skin
    g=(l==0)&~w&(V9[f].sum(1)>=2)&(R>8.)&(R<11.2)&(c[:,2]<83.5)&(c[:,1]>-8.5)&(A<.4)&(np.abs(dot)>.75); w|=g; V9[f[g].ravel()]=True
w|=(l==0)&(R<10.05)&(R>8.6)&(c[:,2]>78.8)&(c[:,2]<84.4)&(c[:,1]>-8.8)&(c[:,1]<-1.8)&(c[:,0]>-14.5)      # the thin end faces of the wall beside her left jaw
print('round wall in skin: %.1f mm2'%A[w].sum(),c[w].min(0).round(1),c[w].max(0).round(1)); l[w]=1; np.savez('projects/couple_remote_bag/wob2/w/w_src.npz',v=v,f=f,l=l,new=z['new']); print('to hair colour %.1f mm2'%(done+A[w].sum()))
