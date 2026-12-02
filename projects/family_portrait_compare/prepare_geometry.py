from pathlib import Path
import sys,json,numpy as np,trimesh
from scipy.spatial import cKDTree
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
import mesh3mf
reports={}
for name in ['meshy','tripo']:
    a=np.load(ROOT/'models'/f'{name}_welded_source.npz');v=a['vertices'].copy();f=a['faces'].copy()
    v=v[:,[0,2,1]];v[:,1]*=-1;v*=150/np.ptp(v[:,2]);v-=np.array([(v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2,v[:,2].min()])
    original=v.copy();m=trimesh.Trimesh(v,f,process=False)
    before={'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'faces':len(f),'vertices':len(v)}
    if not m.is_watertight or not m.is_winding_consistent:
        import pymeshfix
        repair=pymeshfix.MeshFix(v,f);repair.repair(joincomp=False,remove_smallest_components=False)
        v=np.asarray(repair.points);f=np.asarray(repair.faces)
        m=trimesh.Trimesh(v,f,process=False)
        if not m.is_winding_consistent:trimesh.repair.fix_normals(m,multibody=True)
        v=m.vertices;f=m.faces
    counts=np.bincount(m.edges_unique_inverse)
    d=cKDTree(original).query(v)[0]
    r={'before':before,'after':{'vertices':len(v),'faces':len(f),'boundary_edges':int((counts==1).sum()),'nonmanifold_edges':int((counts>2).sum()),'watertight':bool(m.is_watertight),'winding_consistent':bool(m.is_winding_consistent),'connected_bodies':int(m.body_count),'extents_mm':m.extents.tolist(),'repair_nearest_vertex_max_mm':float(d.max()),'repair_nearest_vertex_mean_mm':float(d.mean())},'source_preserved':True}
    reports[name]=r;print(name,json.dumps(r),flush=True)
    if not m.is_watertight:raise RuntimeError(name+' repair is not closed')
    np.savez_compressed(ROOT/'models'/f'{name}_geometry.npz',V=v,F=f)
    mesh3mf.write_colorgroup_3mf(ROOT/'models'/f'{name}_geometry.3mf',v,f,None,[],name=name+' family repaired geometry')
    m.export(ROOT/'models'/f'{name}_geometry.stl')
    del a,m,v,f,counts,d
(ROOT/'geometry_repairs.json').write_text(json.dumps(reports,indent=2),encoding='utf-8')
