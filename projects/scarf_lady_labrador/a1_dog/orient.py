"""orient.py READY.3mf OUT.3mf : the same painted file standing upright (only the placement matrix changes; colours and mesh stay)."""
import sys,re,zipfile
from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'scripts')); import mesh3mf, numpy as np
a,b=sys.argv[1:3]; V=np.asarray(mesh3mf.read_3mf(a).meshes[0].vertices,float); c=(V.min(0)+V.max(0))/2; T='1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f'%(128-c[0],120-c[1],-V[:,2].min())
z=zipfile.ZipFile(a)
with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as o:
    for i in z.infolist():
        d=z.read(i.filename)
        if i.filename=='3D/3dmodel.model': d=re.sub(r'(<item objectid="\d+"[^>]*transform=")[^"]+(")',lambda m:m.group(1)+T+m.group(2),d.decode()).encode()
        if i.filename=='Metadata/model_settings.config': d=re.sub(r'(<assemble_item [^>]*transform=")[^"]+(")',lambda m:m.group(1)+T+m.group(2),d.decode()).encode()
        o.writestr(i,d)
print('upright',T)
