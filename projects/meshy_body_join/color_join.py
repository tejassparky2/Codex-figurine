"""Preserve original body painting and transfer the supplied textured bust onto Meshy heads."""
from pathlib import Path
import sys,json,argparse
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import maxflow,trimesh
ap=argparse.ArgumentParser();ap.add_argument('--raw',action='store_true');args=ap.parse_args()
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent;OUT=JOB/('preview_output' if args.raw else 'output');OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil,colorspace
a=np.load(JOB/('joined_raw.npz' if args.raw else 'joined_repaired.npz'));v,f=a['vertices'],a['triangles'];c=v[f].mean(1)
b=np.load(JOB/'aligned_meshes.npz');bc=b['body_v'][b['body_f']].mean(1)
dist,near=cKDTree(bc).query(c);prior=b['body_labels'][near]
body=c[:,2]+.35*c[:,0]<110
palette=['#C82020','#123C9C','#D8A13B','#FFFFFF','#E9AC70','#211913']
hx=lambda hs:np.array([[int(h[j:j+2],16) for j in (1,3,5)] for h in hs],float)
texture=np.load(JOB/'aligned_texture.npz');sv,sc=texture['vertices'],texture['colors']
dd,nn=cKDTree(sv).query(c,k=3);w=1/np.maximum(dd,.035)**2
rgb=(sc[nn]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
tones=['#580B0A','#C52620','#EED7AD','#F5DFBD','#0F2064','#DDAD58','#CB9649','#E5C17C','#C58956','#E8B275','#A76F43','#2C1E1A','#593B25']
route=np.array([0,0,3,3,1,2,2,2,4,4,4,5,5])
features=colorspace.srgb_to_lab(rgb)*[.5,1,1]
seed=colorspace.srgb_to_lab(hx(tones))*[.5,1,1]
cost=np.stack([np.linalg.norm(features[:,None]-seed[route==i][None],axis=2).min(1) for i in range(6)],1)
# A weak registered full-body color prior helps distinguish skin, gold and white.
confidence=np.exp(-(dist/1.3)**2)*10
cost+=confidence[:,None]*(np.arange(6)[None]!=prior[:,None])
cost[body]=1e7;cost[np.flatnonzero(body),prior[body]]=0
area=meshutil.face_areas(v,f);U=cost*area[:,None]
mesh=trimesh.Trimesh(v,f,process=False)
adj=mesh.face_adjacency;ei,ej=adj.T
edges=mesh.face_adjacency_edges;length=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
angle=np.degrees(mesh.face_adjacency_angles)
weight=2.2*length*np.exp(-(angle/35)**2)
lab=cost.argmin(1);n=len(f)
for it in range(2):
    changed=0
    for alpha in range(6):
        li,lj=lab[ei],lab[ej]
        e00=weight*(li!=lj);e01=weight*(li!=alpha);e10=weight*(lj!=alpha)
        edge=(e01+e10-e00)/2
        linear=U[:,alpha]-U[np.arange(n),lab]
        np.add.at(linear,ei,e10-e00-edge);np.add.at(linear,ej,e01-e00-edge)
        graph=maxflow.Graph[float](n,len(ei));graph.add_nodes(n)
        graph.add_edges(ei,ej,edge,edge)
        graph.add_grid_tedges(np.arange(n),np.maximum(linear,0),np.maximum(-linear,0))
        graph.maxflow();new=np.where(graph.get_grid_segments(np.arange(n)),alpha,lab)
        new[body]=prior[body];changed+=int((new!=lab).sum());lab=new
    print('color pass',it+1,'changed',changed,flush=True)
    if changed==0:break
assert np.array_equal(lab[body],prior[body]),'Body paint changed'
scale=150/np.ptp(v[:,2]);v=v*scale;v[:,2]-=v[:,2].min();v[:,:2]-=(v[:,:2].min(0)+v[:,:2].max(0))/2
dest=OUT/'couple_meshy_heads_joined_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dest,v,f,lab,palette,name='Meshy heads joined to original bodies 150mm')
mesh3mf.write_obj_mtl(OUT/'couple_meshy_heads_joined_150mm.obj',v,f,lab,palette)
np.savez_compressed(JOB/'joined_colored.npz',vertices=v,triangles=f,labels=lab,unscaled_vertices=a['vertices'])
np.savez_compressed(JOB/'precolor_field.npz',centers=c,labels=lab)
(JOB/'color_transfer.json').write_text(json.dumps({'palette':palette,'body_faces_preserved':int(body.sum()),'head_transfer_distance_median_mm':float(np.median(dd[~body,0])),'final_scale':float(scale),'dimensions_mm':np.ptp(v,axis=0).tolist(),'note':'Meshy file has no texture. Head colors transferred from independently registered Tripo bust and regularized; approximate boundaries need visual review.'},indent=2))
print('saved',dest,flush=True)
