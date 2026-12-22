"""arm_block.py IN.3mf OUT.3mf : support blocker painted on the inside of the hollow end (both copies), so no support gets trapped there"""
import sys,re,zipfile,numpy as np, arm_pieces as A
from scipy.spatial import cKDTree
z=np.load(A.O.parent/'ready/w7_arm/boyarm.npz'); V=z['v'].astype(float); F=z['f'].astype(int); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(n,axis=1); n/=a[:,None]+1e-15; C=V[F].mean(1)
S,SF=[np.asarray(q) for q in A.PARTS['boy'][:2]]; sn=np.cross(S[SF[:,1]]-S[SF[:,0]],S[SF[:,2]]-S[SF[:,0]]).astype(float); sn/=np.linalg.norm(sn,axis=1)[:,None]+1e-15; d,i=cKDTree(S[SF].mean(1)).query(C,workers=-1); b=(d<.75)&((n*sn[i]).sum(1)<-.3); print('blocked faces',b.sum(),'area %.1f mm2'%(a[b].sum()/2))
b=np.r_[b,b]; zi=zipfile.ZipFile(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        t=zi.read(it.filename)
        if it.filename.startswith('3D/Objects/'):
            q=t.decode().split('<triangle '); assert len(q)-1==len(b),(len(q),len(b))
            for k in np.nonzero(b)[0]: q[k+1]='paint_supports="8" '+re.sub(r' ?paint_supports="[^"]*"','',q[k+1])
            t='<triangle '.join(q).encode()
        zo.writestr(it,t)
