from pathlib import Path
import sys,numpy as np,trimesh
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,r'C:\Users\tejas\.codex\skills\figurine-colorize\scripts');sys.path.insert(0,str(ROOT.parent/'meshy_body_join'))
import paint_features_compat as pf
sys.path.insert(0,str(ROOT.parents[1]/'scripts'));import mesh3mf
for name in ['meshy','tripo']:
 a=np.load(ROOT/'models'/f'{name}_refined.npz');m=trimesh.Trimesh(a['V'],a['F'],process=False);lab=a['labels'].copy();pal=a['palette'].tolist();C=m.triangles_center
 # Remove the earlier provisional forehead marks; put each on its source mark.
 for x,z in ({'meshy':[(18.1,120.2),(33,85)],'tripo':[(19.6,120),(38,84)]}[name]):
  lab[(lab==5)&((C[:,0]-x)**2+(C[:,2]-z)**2<2.5**2)]=3
 shapes=[]
 for x,z,r in ({'meshy':[(17,120.2,.65),(31.8,82.7,.5)],'tripo':[(19.7,119.9,.65),(37.8,81,.5)]}[name]):
  shapes+=pf.parse_paint(f'ellipse:#B74E4B@{x},{z},{r},{r*1.18}|on=#DEA16D')
 m,lab=pf.apply_features(m,lab,pal,shapes,view=0,refine_levels=2)
 assert m.is_watertight and m.is_winding_consistent
 np.savez_compressed(ROOT/'models'/f'{name}_final.npz',V=m.vertices,F=m.faces,labels=lab,palette=np.array(pal))
 mesh3mf.write_colorgroup_3mf(ROOT/'output'/f'{name}_family_150mm_6color.3mf',m.vertices,m.faces,lab,pal,name=name+' family 150mm six color master')
 mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_6color_painted.3mf',[(m.vertices,m.faces,[mesh3mf.PAINT_CODES[i] for i in lab])],pal,offsets=[(135,135)],name=name+' family six color appearance master')
 lab4=np.array([0,1,1,2,3,2],np.uint8)[lab];pal4=[pal[i] for i in [0,1,3,4]]
 mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_U1_4color.3mf',[(m.vertices,m.faces,[mesh3mf.PAINT_CODES[i] for i in lab4])],pal4,offsets=[(135,135)],name=name+' family U1 four color alternative')
 print('Final details saved',name,len(m.faces),flush=True)
