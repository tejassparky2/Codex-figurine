"""relief2.py IN.3mf OUT.3mf : on both copies, the hidden side of the arm goes in up to 0.10 mm where the supports of the lying print touch and the gap to the neighbour is under 0.30 mm; the side that shows does not move"""
import sys,re,zipfile,numpy as np,trimesh; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix
O='projects/family_four_heart/ready/a1_arm2/'; o=np.load(O+'one.npz'); V=o['v'].astype(float); F=o['f'].astype(int); q=np.load(O+'fit.npz'); g=q['g']; vis=q['vis']; hit=np.load(O+'touch2.npz')['hit']; m=trimesh.Trimesh(V,F,process=False); n=np.array(m.vertex_normals); C=V[F].mean(1)
gv=np.full(len(V),9.); np.minimum.at(gv,F.ravel(),np.repeat(g,3)); e=cKDTree(C[hit&~vis]).query(V)[0]; w=np.clip(1.4-e,0,1); w=w*w*(3-2*w); s=cKDTree(C[vis]).query(V)[0]; mv=np.clip(.30-gv,0,.10)*w*np.clip((s-.3)/.6,0,1)
E=m.edges_unique; S=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(V),)*2).tocsr(); S=S.multiply(1/np.maximum(S.sum(1),1)).tocsr()
for _ in range(4): mv=.5*mv+.5*(S@mv)
mv[np.unique(F[vis])]=0; V2=V-n*mv[:,None]; m2=trimesh.Trimesh(V2,F,process=False); print('moved max %.3f mm, watertight %s, volume %.1f -> %.1f mm3, side that shows moved %.3f'%(mv.max(),m2.is_watertight,m.volume,m2.volume,mv[np.unique(F[vis])].max()))
zi=zipfile.ZipFile(sys.argv[1]); nm=[x for x in zi.namelist() if x.startswith('3D/Objects/')][0]; s_=zi.read(nm).decode(); vt=list(re.finditer(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s_)); X=np.array([a.groups() for a in vt],float); Y=X.copy(); D=V2-V
for side in (X[:,0]<0,X[:,0]>=0):
    p=X[side]; c=p-(p.min(0)+p.max(0))/2; b=V-(V.min(0)+V.max(0))/2; d,i=cKDTree(b).query(c); print('copy matches within %.4f mm'%d.max()); assert d.max()<.01; Y[side]=p+D[i]
out=[];k=0
for a,y in zip(vt,Y): out+=[s_[k:a.start()],'<vertex x="%.6f" y="%.6f" z="%.6f"'%tuple(y)]; k=a.end()
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist(): zo.writestr(it,(''.join(out)+s_[k:]).encode() if it.filename==nm else zi.read(it.filename))
