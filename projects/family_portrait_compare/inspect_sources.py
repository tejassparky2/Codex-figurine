from pathlib import Path
import trimesh,numpy as np,json,hashlib
root=Path(__file__).resolve().parent
report={}
for name in ['tripo','meshy']:
    p=root/'input'/f'{name}_original.glb'
    s=trimesh.load(p,process=False);m=s.to_geometry()
    info={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'faces':len(m.faces),'bounds':m.bounds.tolist(),'extents':m.extents.tolist(),'visual':str(m.visual.kind),'geometries':len(s.geometry),'scene_transforms':s.graph.to_flattened()}
    # Coordinate seam welding is diagnostic only; original UV mesh stays unchanged.
    g=trimesh.Trimesh(m.vertices.copy(),m.faces.copy(),process=False)
    g.merge_vertices(digits_vertex=6)
    g.update_faces(g.nondegenerate_faces());g.update_faces(g.unique_faces());g.remove_unreferenced_vertices()
    counts=np.bincount(g.edges_unique_inverse)
    info.update({'welded_vertices':len(g.vertices),'welded_faces':len(g.faces),'boundary_edges':int((counts==1).sum()),'nonmanifold_edges':int((counts>2).sum()),'watertight':bool(g.is_watertight),'winding_consistent':bool(g.is_winding_consistent)})
    report[name]=info;print(name,json.dumps(info),flush=True)
    np.savez_compressed(root/'models'/f'{name}_welded_source.npz',vertices=g.vertices,faces=g.faces)
    del s,m,g,counts
(root/'source_inspection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
