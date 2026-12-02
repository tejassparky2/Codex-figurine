"""Transfer the reviewed color field to the repaired join; repaint anatomy on the new head shape."""
from pathlib import Path
import sys,json,argparse
import numpy as np,trimesh
from scipy.spatial import cKDTree
ap=argparse.ArgumentParser();ap.add_argument('--raw',action='store_true');args=ap.parse_args()
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent;OUT=JOB/('preview_output' if args.raw else 'output');OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'));import mesh3mf,meshutil
sys.path.insert(0,str(ROOT/'projects/traditional_couple_150mm'));from precise_3mf import preserve_vertices
sys.path.insert(0,str(Path.home()/'.codex/skills/figurine-colorize/scripts'));from paint_features_compat import parse_paint,apply_features
a=np.load(JOB/('joined_raw.npz' if args.raw else 'joined_repaired.npz'));v,f=a['vertices'].copy(),a['triangles']
field=np.load(JOB/'precolor_field.npz');c=v[f].mean(1);distance,ix=cKDTree(field['centers']).query(c);lab=field['labels'][ix].copy()
b=np.load(JOB/'aligned_meshes.npz');body=c[:,2]+.35*c[:,0]<110
_,ix=cKDTree(b['body_v'][b['body_f']].mean(1)).query(c[body]);lab[body]=b['body_labels'][ix]
scale=150/np.ptp(v[:,2]);v*=scale;v[:,2]-=v[:,2].min();v[:,:2]-=(v[:,:2].min(0)+v[:,:2].max(0))/2;c=v[f].mean(1)
palette=['#C82020','#123C9C','#D8A13B','#FFFFFF','#E9AC70','#211913']
# The reference's jasmine and plume are white; source texture shading had made patches gold.
flowers=(c[:,0]>17.8)&(c[:,2]>106)&(c[:,2]<130.3);lab[flowers]=3
lab[c[:,2]>147]=3
neck=(c[:,0]<-3)&(c[:,2]>125)&(c[:,2]<130)&(c[:,2]+.35*c[:,0]>121)&(lab==2);lab[neck]=4
skin,dark,red=palette[4],palette[5],palette[0]
front=[
 f'poly:{skin}@-6,121.2;-.7,121.2;-.7,124.6;-6,124.6|on={skin}+{dark}|depth=.65',
 f'poly:{skin}@-6,124.6;-.7,124.6;-.7,126.7;-6,126.7|on={skin}+{dark}+{palette[2]}|depth=.55',
 f'poly:{skin}@-1.8,132.3;2.2,132.3;2.2,134.0;-1.8,134.0|on={skin}+{dark}|depth=.7',
 f'poly:{skin}@-2.2,134.0;3.3,134.0;3.3,136.4;-2.2,136.4|on={skin}+{dark}|depth=.55',
 f'poly:{skin}@-12,120.2;-9.4,120.2;-9.0,124.8;-11.5,124.7|on={skin}+{dark}|depth=.45',
 f'stroke:{dark}@.32;-.85,133.15;-.25,132.98;.40,132.99;1.18,133.16|on={skin}+{dark}|depth=.7',
 f'stroke:{dark}@.34;-4.65,123.90;-4.00,123.64;-3.25,123.42;-2.35,123.30|on={skin}+{dark}|depth=.7',
 f'poly:{dark}@-1.5,134.8;-1.2,135.25;-.3,135.42;.6,135.20;1.8,134.85;2.8,134.45;1.6,134.65;.6,134.8;-.6,134.95|smooth=2|on={skin}+{dark}|depth=.55',
 f'poly:{dark}@-5.8,125.1;-4.7,125.75;-3.5,126.1;-2.5,126.0;-2.1,125.65;-2.4,125.45;-3.3,125.70;-4.3,125.50|smooth=2|on={skin}+{dark}|depth=.55',
 f'poly:{skin}@-4.9,118.0;-1.0,118.0;-1.0,120.2;-4.9,120.2|on={skin}+{red}|depth=.65',
 f'lips:{red}@.32,.36;-4.25,119.35;-3.30,119.05;-1.85,118.98|on={skin}+{red}|depth=.65',
]
for u,z in [(-4.3,123.77),(-3.95,123.64),(-3.60,123.52),(-3.25,123.43),(-2.9,123.34)]:front.append(f'stroke:{dark}@.16;{u},{z};{u-.13},{z-.27}|on={skin}+{dark}|depth=.7')
for u in [-.5,-.1,.3,.7]:
    z=133.0+.15*(u/.9)**2
    front.append(f'stroke:{dark}@.14;{u},{z};{u+.12},{z-.22}|on={skin}+{dark}|depth=.7')
mesh=trimesh.Trimesh(v,f,process=False)
mesh,lab=apply_features(mesh,lab,palette,[shape for s in front for shape in parse_paint(s)],view=180,refine_levels=0)
far=[
 f'poly:{skin}@-3,132.3;1.2,132.3;1.2,134.1;-3,134.1|on={skin}+{dark}|depth=.65',
 f'poly:{skin}@-3,134.3;1.4,134.3;1.4,136.2;-3,136.2|on={skin}+{dark}|depth=.55',
 f'stroke:{dark}@.3;-2.1,133.25;-1.1,133.06;.3,133.20|on={skin}+{dark}|depth=.7',
 f'poly:{dark}@-2.5,134.65;-1.6,135.2;-.5,135.4;.8,135.05;1.1,134.65;-.5,134.93;-1.5,134.9|smooth=2|on={skin}+{dark}|depth=.55']
mesh,lab=apply_features(mesh,lab,palette,[shape for s in far for shape in parse_paint(s)],view=270,refine_levels=0)
v,f=mesh.vertices,mesh.faces
dest=OUT/'couple_meshy_heads_joined_150mm.3mf'
mesh3mf.write_colorgroup_3mf(dest,v,f,lab,palette,name='Meshy heads joined to original bodies 150mm');preserve_vertices(dest,v)
mesh3mf.write_obj_mtl(OUT/'couple_meshy_heads_joined_150mm.obj',v,f,lab,palette)
trimesh.Trimesh(v,f,process=False).export(OUT/'couple_meshy_heads_joined_150mm.stl')
np.savez_compressed(JOB/('preview_final_mesh.npz' if args.raw else 'final_mesh.npz'),vertices=v,triangles=f,labels=lab)
(JOB/'final_color_specs.json').write_text(json.dumps({'front_view':180,'front_shapes':front,'far_view':270,'far_shapes':far,'palette':palette,'uniform_scale':scale,'dimensions_mm':np.ptp(v,axis=0).tolist(),'head_color_transfer_note':'Approximate registration from Tripo texture, with reference-guided face repaint; Meshy 3MF has no texture.'},indent=2))
print('FINAL',dest,meshutil.topology_report(v,f),flush=True)
