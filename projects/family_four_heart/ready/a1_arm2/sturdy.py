"""sturdy.py IN.3mf OUT.3mf : a small standing part for the A1 that will not be shaken loose (boy's arm fell off, 2026-12-22): wide brim, slow walls, soft acceleration (the A1 moves the bed)."""
import sys,json,zipfile
S={'brim_type':'outer_only','brim_width':'12','brim_object_gap':'0','initial_layer_speed':'20','initial_layer_infill_speed':'25','initial_layer_travel_speed':'80','outer_wall_speed':'50','inner_wall_speed':'70','small_perimeter_speed':'40','sparse_infill_speed':'70','internal_solid_infill_speed':'70','top_surface_speed':'50','gap_infill_speed':'40','support_speed':'60','support_interface_speed':'50','bridge_speed':'25','travel_speed':'250',
   'default_acceleration':'1500','outer_wall_acceleration':'1000','inner_wall_acceleration':'1500','travel_acceleration':'2000','initial_layer_acceleration':'300','initial_layer_travel_acceleration':'1000','top_surface_acceleration':'1000','sparse_infill_acceleration':'1500'}
F={'nozzle_temperature_initial_layer':'225','textured_plate_temp_initial_layer':'65'}
zi=zipfile.ZipFile(sys.argv[1]); c=json.loads(zi.read('Metadata/project_settings.config')); done=[]
for k,v in {**S,**F}.items():
    if k not in c: continue
    c[k]=[v]*len(c[k]) if isinstance(c[k],list) else v; done.append(k)
d=c.get('different_settings_to_system') or ['','','']; print('listed before',d); q=[x for x in d[0].split(';') if x]; d[0]=';'.join(sorted(set(q)|{k for k in done if k in S}))
if len(d)>1: d[1]=';'.join(sorted(set(x for x in d[1].split(';') if x)|{k for k in done if k in F}))
c['different_settings_to_system']=d; print('changed',done,'\nnot in file',[k for k in {**S,**F} if k not in c])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist(): zo.writestr(it,json.dumps(c,indent=4,ensure_ascii=False).encode() if it.filename=='Metadata/project_settings.config' else zi.read(it.filename))
