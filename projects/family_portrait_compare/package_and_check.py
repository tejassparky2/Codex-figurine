from pathlib import Path
import sys,json,zipfile,numpy as np,trimesh,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
import mesh3mf
PROFILES=Path(r'C:\Program Files\Snapmaker_Orca\resources\profiles\Snapmaker')
chains={}
def resolve(kind,name,seen=None):
    seen=list(seen or [])
    if name in seen:raise ValueError('profile cycle')
    candidates=list((PROFILES/kind).rglob(name+'.json'))
    if len(candidates)!=1:raise ValueError((kind,name,candidates))
    data=json.loads(candidates[0].read_text(encoding='utf-8-sig'))
    chains.setdefault(kind,[]).append(str(candidates[0]))
    result=resolve(kind,data['inherits'],seen+[name]) if data.get('inherits') else {}
    result.update(data)
    return result
machine=resolve('machine','Snapmaker U1 (0.4 nozzle)')
process=resolve('process','0.12mm Standard @Snapmaker U1 (0.4 nozzle)')
filament=resolve('filament','Generic PLA')
base={}
for src in [machine,process]:
    base.update({k:v for k,v in src.items() if k not in ['name','type','inherits','from','instantiation','setting_id','compatible_printers','description','renamed_from']})
for k,v in filament.items():
    if k in ['name','type','inherits','from','instantiation','setting_id','compatible_printers','description','renamed_from','filament_id']:continue
    base[k]=([v[0]]*4 if isinstance(v,list) and v else v)
base.update({'printer_model':'Snapmaker U1','printer_variant':'0.4','printer_settings_id':'Snapmaker U1 (0.4 nozzle)','print_settings_id':'0.12mm Standard @Snapmaker U1 (0.4 nozzle)','nozzle_diameter':['0.4']*4,'filament_colour':['#FFFFFF','#17254F','#DEA16D','#202024'],'filament_type':['PLA']*4,'filament_settings_id':['Generic PLA']*4,'default_filament_profile':['Generic PLA']*4,'extruder_colour':['#FFFFFF','#17254F','#DEA16D','#202024'],'enable_support':'1','support_type':'tree(auto)','support_on_build_plate_only':'0','support_threshold_angle':'30','sparse_infill_density':'12%','wall_loops':'3','version':'2.4.1.0','from':'project'})
(ROOT/'U1_profile_sources.json').write_text(json.dumps({'chains':chains,'settings':{k:base.get(k) for k in ['printer_model','printer_settings_id','print_settings_id','nozzle_diameter','filament_colour','layer_height','enable_support','support_type','printable_area','printable_height']}},indent=2))
reports={}
for name in ['meshy','tripo']:
    p=ROOT/'output'/f'{name}_family_150mm_U1_4color.3mf'
    with zipfile.ZipFile(p) as z:entries={n:z.read(n) for n in z.namelist()}
    entries['Metadata/project_settings.config']=json.dumps(base,indent=2).encode()
    tmp=p.with_suffix('.tmp.3mf')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,b in entries.items():z.writestr(n,b)
    tmp.replace(p)
    del entries
    reports[name]={}
    for label,filename in [('6color',f'{name}_family_150mm_6color.3mf'),('4color',p.name)]:
        fpath=ROOT/'output'/filename;tm=mesh3mf.read_3mf(fpath);m=tm.mesh
        palette=[x[:7] for x in (tm.colorgroup or tm.filament_colour)]
        if m.face_color_index is not None:indices=m.face_color_index
        else:
            mapping={c:i for i,c in enumerate(mesh3mf.PAINT_CODES)}
            indices=np.array([mapping.get(c.upper(),0) for c in m.paint_codes],dtype=np.int16)
        mesh=trimesh.Trimesh(m.vertices,m.triangles,process=False)
        assert mesh.is_watertight and mesh.is_winding_consistent
        assert abs(mesh.extents[2]-150)<1e-4
        assert int(indices.max())<len(palette)
        np.savez_compressed(ROOT/'models'/f'{name}_{label}_verified.npz',V=m.vertices,F=m.triangles,labels=indices,palette=np.array(palette))
        info={'path':str(fpath.relative_to(ROOT)),'sha256':hashlib.sha256(fpath.read_bytes()).hexdigest(),'faces':len(m.triangles),'vertices':len(m.vertices),'height_mm':float(mesh.extents[2]),'extents_mm':mesh.extents.tolist(),'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'connected_bodies':int(mesh.body_count),'palette':palette,'painted_project':tm.is_project,'build_items':len(tm.build_items)}
        if label=='6color':
            dz=.12;n=int(np.ceil(150/dz))+1;changes=np.zeros((len(palette),n+1),int)
            zs=m.vertices[m.triangles,2];low=np.clip(np.floor(zs.min(1)/dz).astype(int),0,n-1);high=np.clip(np.floor(zs.max(1)/dz).astype(int),0,n-1)
            for c in range(len(palette)):
                a=indices==c;np.add.at(changes[c],low[a],1);np.add.at(changes[c],high[a]+1,-1)
            present=np.cumsum(changes,axis=1)[:,:n]>0;counts=present.sum(0);bad=np.flatnonzero(counts>4)
            info['surface_layer_estimate']={'layer_height_mm':dz,'maximum_simultaneous_colors':int(counts.max()),'layers_exceeding_four':int(len(bad)),'first_exceeding_four_z_mm':float(bad[0]*dz) if len(bad) else None,'last_exceeding_four_z_mm':float(bad[-1]*dz) if len(bad) else None,'note':'Conservative geometric surface estimate, not a sliced toolpath; two simple height swaps cannot solve overlapping colors.'}
        reports[name][label]=info
        print(name,label,json.dumps(info),flush=True)
        del tm,m,mesh,indices
(ROOT/'output_verification.json').write_text(json.dumps(reports,indent=2))
