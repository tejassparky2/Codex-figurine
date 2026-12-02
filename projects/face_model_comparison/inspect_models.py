from pathlib import Path
import sys,json,hashlib
import numpy as np,trimesh
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil
report={}
for name in ['meshy','tripo']:
    path=JOB/'input'/('meshy_faces.3mf' if name=='meshy' else 'tripo_faces.glb')
    if name=='meshy':
        data=mesh3mf.read_3mf(path);v,f=data.mesh.vertices,data.mesh.triangles
        material={'palette':data.filament_colour,'painted_faces':data.mesh.paint_codes is not None,'embedded_image_textures':False}
        if not (JOB/'input/meshy_mesh.npz').exists():np.savez_compressed(JOB/'input/meshy_mesh.npz',vertices=v,triangles=f)
    else:
        scene=trimesh.load(path,process=False)
        mesh=scene.to_geometry() if isinstance(scene,trimesh.Scene) else scene
        v,f=mesh.vertices,mesh.faces
        material={'embedded_image_textures':True,'geometry_count':len(scene.geometry) if isinstance(scene,trimesh.Scene) else 1}
    topology=meshutil.topology_report(v,f)
    report[name]={'source':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'vertices':len(v),'triangles':len(f),'bounds':np.array([v.min(0),v.max(0)]).tolist(),'extents_native':np.ptp(v,axis=0).tolist(),'material':material,'topology':topology}
    print(name,json.dumps(report[name]),flush=True)
(JOB/'comparison_inventory.json').write_text(json.dumps(report,indent=2))
