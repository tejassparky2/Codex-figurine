from pathlib import Path
import trimesh, numpy as np, json, hashlib
root=Path(__file__).resolve().parent
report={}
for person in ['bride','groom']:
    p=root/'models'/f'{person}_textured.glb'
    scene=trimesh.load(p,process=False)
    m=scene.to_geometry()
    counts=np.bincount(m.edges_unique_inverse)
    report[person]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'vertices':len(m.vertices),'triangles':len(m.faces),'native_extents':m.extents.tolist(),'indexed_boundary_edges':int((counts==1).sum()),'indexed_nonmanifold_edges':int((counts>2).sum()),'watertight_indexed':bool(m.is_watertight),'texture':str(m.visual.kind),'status':'downloaded; raw textured model, not yet slicer-validated or assembled'}
    print(person,report[person],flush=True)
(root/'download_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
p=root/'tripo_jobs.json';data=json.loads(p.read_text())
for person in report:
    data['jobs'][person]['status']='generated and textured GLB downloaded'
    data['jobs'][person]['download']='models/'+person+'_textured.glb'
    data['jobs'][person]['3mf_export']='Conversion submitted, download blocked by Chrome ERR_BLOCKED_BY_CLIENT; no bypass attempted'
data['export_credits_after']=305
p.write_text(json.dumps(data,indent=2),encoding='utf-8')
p=root/'manifest.json';data=json.loads(p.read_text());data['status']='Eight views submitted to two Tripo multiview tasks; see tripo_jobs.json';p.write_text(json.dumps(data,indent=2),encoding='utf-8')
