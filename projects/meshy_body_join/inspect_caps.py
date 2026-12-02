from pathlib import Path
import bpy,numpy as np,json
JOB=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(JOB/'fitted_before_union.blend'))
report={}
for obj in [o for o in bpy.context.scene.objects if o.type=='MESH']:
    z=113 if 'Meshy' in obj.name else 115
    v=np.array([x.co[:] for x in obj.data.vertices]);f=np.array([p.vertices[:] for p in obj.data.polygons])
    plane=v[:,2]+.35*v[:,0];cap=np.all(abs(plane[f]-z)<.002,axis=1);cf=f[cap]
    parent={int(i):int(i) for i in np.unique(cf)}
    def root(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for a,b,c in cf:
        parent[root(int(b))]=root(int(a));parent[root(int(c))]=root(int(a))
    comps={}
    for tri in cf:comps.setdefault(root(int(tri[0])),[]).append(tri)
    rr=[]
    for fs in comps.values():
        p=v[np.array(fs)];areas=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
        if areas.sum()<.05:continue
        rr.append({'area':float(areas.sum()),'center':np.average(p.mean(1),axis=0,weights=areas).tolist(),'bounds':[p.reshape(-1,3).min(0).tolist(),p.reshape(-1,3).max(0).tolist()]})
    report[obj.name]=rr
print(json.dumps(report,indent=2));(JOB/'cap_components.json').write_text(json.dumps(report,indent=2))
