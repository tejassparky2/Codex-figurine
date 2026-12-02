"""Fit the supplied bust as a rigid pair; preserve the forehead-kiss relationship."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parents[2];JOB=ROOT/'projects/meshy_body_join';JOB.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil
from glbread import load_colored

def similarity(src,dst):
    a,b=src.mean(0),dst.mean(0);X,Y=src-a,dst-b
    U,S,Vt=np.linalg.svd(X.T@Y);R=Vt.T@U.T
    if np.linalg.det(R)<0:Vt[-1]*=-1;R=Vt.T@U.T
    scale=np.trace((X@R.T).T@Y)/np.sum(X*X)
    return scale,R,b-scale*(a@R.T)
def fit(v,source_mask,target,init_scale,init_R,init_t,label):
    rng=np.random.default_rng(203);ids=np.flatnonzero(source_mask)
    ids=rng.choice(ids,min(24000,len(ids)),replace=False);source=v[ids]
    target=target[rng.choice(len(target),min(110000,len(target)),replace=False)]
    tree=cKDTree(target);scale,R,trans=init_scale,init_R.copy(),np.array(init_t,float)
    for i in range(55):
        current=scale*(source@R.T)+trans;dist,near=tree.query(current)
        keep=dist<np.quantile(dist,.78)
        # Limit extrapolation: the paired heads should stay near the initial scale.
        ns,nr,nt=similarity(source[keep],target[near[keep]])
        if not(init_scale*.80<ns<init_scale*1.20):break
        change=np.linalg.norm(nt-trans)+abs(ns-scale)*np.ptp(v[:,2])
        scale,R,trans=ns,nr,nt
        if change<.0002:break
    result=scale*(v@R.T)+trans
    d,_=tree.query(result[ids]);report={'scale':float(scale),'rotation':R.tolist(),'translation':trans.tolist(),'trimmed_mean_mm':float(np.mean(np.sort(d)[:int(.78*len(d))])),'median_mm':float(np.median(d)),'iterations':i+1,'bounds':np.array([result.min(0),result.max(0)]).tolist()}
    print(label,json.dumps(report),flush=True);return result,report

body=mesh3mf.read_3mf(ROOT/'projects/traditional_couple_150mm/models/final_refined/traditional_couple_150mm_refined.3mf')
bv,bf,bi=body.mesh.vertices,body.mesh.triangles,body.mesh.face_color_index
meshy=mesh3mf.read_3mf(ROOT/'projects/face_model_comparison/input/meshy_faces.3mf')
mv,mf=meshy.mesh.vertices,meshy.mesh.triangles
R=np.diag([-1.,-1.,1.])
aligned,report=fit(mv,mv[:,2]>50,bv[bv[:,2]>108],55/150,R,[0,0,95],'meshy to original heads')
np.savez_compressed(JOB/'aligned_meshes.npz',meshy_v=aligned,meshy_f=mf,body_v=bv,body_f=bf,body_labels=bi)
# Register the independently generated textured bust to the chosen Meshy shape.
tv,tf,tc=load_colored(ROOT/'projects/face_model_comparison/input/tripo_faces.glb')[:3]
tv=meshutil.to_z_up(np.array(tv),1);tc=np.array(tc);tc=tc*255 if tc.max()<=1.001 else tc
initial_scale=report['scale']*150/np.ptp(tv[:,2])
tripo,treport=fit(tv,tv[:,2]>tv[:,2].min()+np.ptp(tv[:,2])*.32,aligned[aligned[:,2]>108],initial_scale,R,report['translation'],'Tripo colors to Meshy')
np.savez_compressed(JOB/'aligned_texture.npz',vertices=tripo,triangles=tf,colors=tc)
(JOB/'registration.json').write_text(json.dumps({'meshy_to_body':report,'tripo_color_registration':treport,'body_palette':body.colorgroup},indent=2))
