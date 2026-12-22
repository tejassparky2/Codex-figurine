"""lie.py IN.3mf OUT.3mf [sink] : both arms laid on their hidden (glue) side: the convex-hull facet that looks most like the glue side goes on the plate, sunk a little for real contact.  Paint of the supports stays with its triangle."""
import sys,re,zipfile,numpy as np; from scipy.spatial import ConvexHull
sink=float(sys.argv[3]) if len(sys.argv)>3 else .3
zi=zipfile.ZipFile(sys.argv[1]); nm=[n for n in zi.namelist() if n.startswith('3D/Objects/')][0]; s=zi.read(nm).decode(); vt=list(re.finditer(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s)); V=np.array([m.groups() for m in vt],float); W=V.copy()
for side in (V[:,0]<0,V[:,0]>=0):
    P=V[side]; h=ConvexHull(P); E=h.equations; tri=P[h.simplices]; a=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2; key=np.round(E[:,:3],2); best=None
    for n0 in np.unique(key,axis=0):
        k=(key==n0).all(1); n=E[k][0,:3]
        if n@np.array([0,-1,0])<.75: continue
        q=P@n; near=(q>q.max()-1.2).sum()/len(P); sc=a[k].sum()*(n@np.array([0,-1,0])); best=max(best or (0,),(sc,a[k].sum(),*n)); 
    n=np.array(best[2:5]); print('resting facet',round(best[1],1),'mm2, looks',n.round(2)); z=-n; x=np.cross([0,0,1.],z); x/=np.linalg.norm(x); y=np.cross(z,x); R=np.stack([x,y,z],1); Q=P@R; Q-=[(Q[:,0].min()+Q[:,0].max())/2,(Q[:,1].min()+Q[:,1].max())/2,Q[:,2].min()+sink]; W[side]=Q
    print('size',np.ptp(Q,0).round(1))
wL=np.ptp(W[V[:,0]<0],0)[0]; W[V[:,0]<0,0]-=wL/2+5; W[V[:,0]>=0,0]+=np.ptp(W[V[:,0]>=0],0)[0]/2+5; W[:,2]-=12.2999506
out=[];p=0
for m,w in zip(vt,W): out+=[s[p:m.start()],f'<vertex x="{w[0]:.6f}" y="{w[1]:.6f}" z="{w[2]:.6f}"']; p=m.end()
s=''.join(out)+s[p:]; print('support paint',{k:s.count(f'paint_supports="{k}"') for k in ('4','8')})
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist(): zo.writestr(it,s.encode() if it.filename==nm else zi.read(it.filename))
