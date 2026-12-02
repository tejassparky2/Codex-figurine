from pathlib import Path
import sys, numpy as np, trimesh, json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,r'C:\Users\tejas\.codex\skills\figurine-colorize\scripts')
sys.path.insert(0,str(ROOT.parent/'meshy_body_join'))
import paint_features_compat as pf
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
import mesh3mf
EYES={
 'meshy':[(-32.24,121.32,3.15,1.38,-12),(-18.09,118.29,3.05,1.28,-12),(12.95,110.83,2.75,1.20,9.5),(26.28,113.06,2.85,1.25,9.5),(28.55,75.15,2.65,1.25,8.5),(39.22,76.77,2.70,1.30,8.5)],
 'tripo':[(-30.28,122.53,3.25,1.38,-11.5),(-15.10,119.43,3.15,1.33,-11.5),(14.11,110.46,2.95,1.25,10.8),(28.36,113.15,3.0,1.28,10.8),(33.36,73.71,2.75,1.25,8),(44.53,75.27,2.8,1.28,8)]}
for name in ['meshy','tripo']:
 a=np.load(ROOT/'models'/f'{name}_colored.npz');m=trimesh.Trimesh(a['V'],a['F'],process=False);lab=a['labels'].copy();pal=a['palette'].tolist();C=m.triangles_center
 # Restore the father's white shirt over all sleeve depths, below the beard.
 if name=='tripo':
  mask=(C[:,0]<-4)&(C[:,2]<83)&(lab==1);lab[mask]=0;print('white shirt cleanup',mask.sum(),flush=True)
 # The reference's beard is continuous. Keep its original texture boundary,
 # but classify brown beard strands as the dark filament instead of skin.
 vc=np.load(ROOT/'models'/f'{name}_print_colorfield.npz')['vcol'];rgb=vc[m.faces].mean(1)
 beard=(C[:,0]<-4)&(C[:,0]>-49)&(C[:,2]>87)&(C[:,2]<113)&(C[:,1]<10)&(lab==3)&(rgb[:,0]<155)&(rgb[:,1]<115)&(rgb[:,2]<95)
 lab[beard]=4;print(name,'beard texture recovery',beard.sum(),flush=True)
 # Locally refine the eye and bindi boundaries on the complete watertight mesh.
 shapes=[]
 for x,z,rx,ry,deg in EYES[name]:
  shapes+=pf.parse_paint(f'eye:#FFFFFF,#202024,#DEA16D@{x},{z},{rx},{ry},{deg},1.05,0.28')
 # Bindi positions are checked in the front projection below.
 bindis={'meshy':[(17.0,120.2,.65),(31.8,82.7,.50)],'tripo':[(19.7,119.9,.65),(37.8,81.0,.50)]}
 for x,z,r in bindis[name]:shapes+=pf.parse_paint(f'ellipse:#B74E4B@{x},{z},{r},{r*1.18}|on=#DEA16D')
 m,lab=pf.apply_features(m,lab,pal,shapes,view=0,refine_levels=2)
 assert m.is_watertight and m.is_winding_consistent
 np.savez_compressed(ROOT/'models'/f'{name}_refined.npz',V=m.vertices,F=m.faces,labels=lab,palette=np.array(pal))
 # Fast projection allows checking placement before exporting the final project.
 pf.preview(m,lab,pal,[],0,[-52,60,65,150],11,ROOT/'renders'/f'{name}_face_paint_review.png',grid=False)
 mesh3mf.write_colorgroup_3mf(ROOT/'output'/f'{name}_family_150mm_6color.3mf',m.vertices,m.faces,lab,pal,name=name+' family 150mm six color master')
 mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_6color_painted.3mf',[(m.vertices,m.faces,[mesh3mf.PAINT_CODES[i] for i in lab])],pal,offsets=[(135,135)],name=name+' family six color appearance master')
 lab4=np.array([0,1,1,2,3,2],np.uint8)[lab];pal4=[pal[i] for i in [0,1,3,4]]
 mesh3mf.write_bambu_project(ROOT/'output'/f'{name}_family_150mm_U1_4color.3mf',[(m.vertices,m.faces,[mesh3mf.PAINT_CODES[i] for i in lab4])],pal4,offsets=[(135,135)],name=name+' family U1 four color alternative')
 print('Refined and exported',name,flush=True)
