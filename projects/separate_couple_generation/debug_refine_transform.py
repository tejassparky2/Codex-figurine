import bpy,numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'bride_inspection.blend'))
for o in bpy.context.scene.objects:
    if o.type=='MESH':print('ORIGINAL',o.name,'matrix',np.array(o.matrix_world).tolist(),'bounds',list(map(list,o.bound_box)),'dim',list(o.dimensions),flush=True)
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(p/'models/bride_closed_lids_refined.glb'))
for o in bpy.data.objects:
    if o not in before and o.type=='MESH':print('REFINED',o.name,'matrix',np.array(o.matrix_world).tolist(),'bounds',list(map(list,o.bound_box)),'dim',list(o.dimensions),flush=True)
