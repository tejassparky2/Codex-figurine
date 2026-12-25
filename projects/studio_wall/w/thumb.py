"""The template's small picture (another figurine) stays in a file made by a1_volumes_project.py: draw the plate itself from above and put it in.   thumb.py FILE.3mf pl4_"""
import sys,glob,io,zipfile,shutil,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from PIL import Image
f,pre=sys.argv[1:3]; DIR=sys.argv[3] if len(sys.argv)>3 else 'projects/studio_wall/w/s'; fig=plt.figure(figsize=(5.12,5.12),dpi=100); a=fig.add_axes([0,0,1,1]); a.set_xlim(-128,128); a.set_ylim(-128,128); a.axis('off'); fig.patch.set_alpha(0)
for c,h in (('black','#2a2a2e'),('brown','#5a3a2c'),('gold','#E0B23C'),('light','#f2f0ea')):
    for p in glob.glob(f'{DIR}/{pre}*_{c}.npz'):
        z=np.load(p); t=z['v'][z['f']]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); t=t[n[:,2]>1e-6]; t=t[np.argsort(t[:,:,2].mean(1))]; a.add_collection(PolyCollection(t[:,:,:2],facecolors=h,edgecolors=h,linewidths=.3))
b=io.BytesIO(); fig.savefig(b,format='png',transparent=True); im=Image.open(b).convert('RGBA'); T=f+'.tmp'
with zipfile.ZipFile(f) as z,zipfile.ZipFile(T,'w',zipfile.ZIP_DEFLATED) as o:
    for i in z.infolist():
        d=z.read(i)
        if i.filename.startswith('Metadata/') and i.filename.endswith('.png') and 'pick' not in i.filename: s=Image.open(io.BytesIO(d)).size; q=io.BytesIO(); im.resize(s,Image.LANCZOS).save(q,'PNG'); d=q.getvalue()
        o.writestr(i,d)
shutil.move(T,f); im.save(f'projects/studio_wall/w/s/thumb_{pre}.png')
