"""Rough print time and filament of the wall set: every piece sliced as one colour, 0.28 mm, A1 (not the final files)."""
import json,subprocess,numpy as np,trimesh,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T=Path('projects/studio_wall/w/t').resolve(); K=Path('projects/krishna_flute_seated/base/A1v3'); Z=np.load('projects/studio_wall/w/parts.npz')
for n in ('machine','filament'): (T/f'{n}.json').write_bytes((K/f'{n}.json').read_bytes())
p=json.load(open(K/'process.json',encoding='utf8')); p.update(layer_height='0.28',initial_layer_print_height='0.2',wall_loops='3',sparse_infill_density='12%',enable_support='0',brim_type='no_brim'); json.dump(p,open(T/'process.json','w'))
m={n:trimesh.Trimesh(Z[f'p_{n}_v'],Z[f'p_{n}_f'],process=True) for n in ('black','gold','light','dark','back')}
part={n:list(q.split(only_watertight=False)) for n,q in m.items()}; J={}
def box(q): return q.bounds.mean(0)
hexs=[q for n in ('black','gold','back') for q in part[n] if abs(box(q)[0])<20 and box(q)[1]>-20]; J['hex']=trimesh.util.concatenate(hexs)
sel=lambda f:[q for n in ('black','gold','light','dark') for q in part[n] if 150<box(q)[0]<700 and f(box(q)[1])]
mark=trimesh.util.concatenate(sel(lambda y:y>-130)); word=sel(lambda y:y<-150)
cx,cy=420,24
for i,(sx,sy) in enumerate(((-1,1),(1,1),(1,-1))):
    q=trimesh.util.concatenate([w for w in (c.slice_plane((cx,cy,0),(sx,0,0),cap=True).slice_plane((cx,cy,0),(0,sy,0),cap=True) for c in mark.split(only_watertight=False)) if len(w.faces)]); J[f'mark{i}']=q
for i,(a,b) in enumerate(((150,335),(335,515),(515,700))): J[f'word{i}']=trimesh.util.concatenate([q for q in word if a<box(q)[0]<=b])
def run(n):
    q=J[n].copy(); q.apply_translation((128-q.bounds[:,0].mean(),128-q.bounds[:,1].mean(),-q.bounds[0,2])); q.export(T/f'{n}.stl')
    r=subprocess.run([r'C:\Program Files\Bambu Studio\bambu-studio.exe','--slice','0','--outputdir',f'o_{n}','--load-settings','machine.json;process.json','--load-filaments','filament.json',f'{n}.stl'],cwd=T,capture_output=True,text=True,timeout=100)
    f=T/f'o_{n}'/'result.json'; d=json.load(open(f)) if f.exists() else {}; pl=(d.get('sliced_plates') or [{}])[0]; return n,(q.extents).round(),d.get('error_string'),round(pl.get('total_predication',0)/3600,2),[round(x['total_used_g']) for x in pl.get('filaments',[])]
for n in J: (T/f'o_{n}').mkdir(exist_ok=True)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(run,J): print(*r)
