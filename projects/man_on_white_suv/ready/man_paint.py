"""man_paint.py IN OUT (copied to the chain folder as paint.py): no support on his face, the neck solid inside (big head: 199 mm2 neck, 14 x 15.6 mm), walls unchanged = no line on the skin."""
import sys,subprocess; from pathlib import Path; W=str(Path(__file__).resolve().parent); I,O=sys.argv[1:3]
subprocess.run([sys.executable,'scripts/face_block.py',I,W+'/n.npz',W+'/tb.3mf','--box=-14.5,14.5,-20,-3,88,126'],check=True)
subprocess.run([sys.executable,'projects/martial_girl_kick/ready/solid_boxes.py',W+'/tb.3mf',O,W+'/n.npz','neck=0,7.5,84.5/0,0,1/11,11,5.5','--infill-only'],check=True)
import zipfile,shutil,re,os      # 25 mm forward: the tower stands behind him in the back left corner (owner rule 2026-12-30)
t=O+'.tmp'
with zipfile.ZipFile(O) as a,zipfile.ZipFile(t,'w',zipfile.ZIP_DEFLATED) as b:
    for n in a.namelist():
        d=a.read(n)
        if n in('3D/3dmodel.model','Metadata/model_settings.config'):
            s,k=re.subn(r'(<(?:item|assemble_item)\b[^>]*transform="(?:\S+ ){10})(\S+)( )',lambda m:m[1]+'%.8f'%(float(m[2])-25)+m[3],d.decode()); d=s.encode(); print(n,'moved',k)
        b.writestr(n,d)
os.replace(t,O)
