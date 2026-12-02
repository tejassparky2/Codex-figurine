"""Local closed-lid painting; retain the original eyelid sculpt and six slots."""
from pathlib import Path
import sys,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil
sys.path.insert(0,str(Path.home()/'.codex/skills/figurine-colorize/scripts'))
from paint_features import refine
JOB=Path(__file__).resolve().parent; OUT=JOB/'models'
t=mesh3mf.read_3mf(OUT/'traditional_couple_150mm_6color.3mf')
v,f,labels=t.mesh.vertices,t.mesh.triangles,t.mesh.face_color_index
# Eye axes follow the actual surface orientation, not a single global view.
eyes=[dict(name='bride visible eye',center=[4.2,7.55,118.99],axis=[.70,.714,0],half=1.25,width=.34,lashes=True),
      dict(name='groom near eye',center=[-.23,6.76,129.62],axis=[-.51,.86,0],half=1.37,width=.29,lashes=False),
      dict(name='groom far eye',center=[1.88,1.17,129.62],axis=[.13,.9915,0],half=1.55,width=.29,lashes=False)]
def coordinates(c,e):
    d=c-np.array(e['center']); a=np.array(e['axis']);a/=np.linalg.norm(a)
    return d@a,d@np.array([-a[1],a[0],0]),d[:,2]
for level in range(2):
    c=v[f].mean(1);mask=np.zeros(len(f),bool)
    for e in eyes:
        s,p,z=coordinates(c,e)
        mask|=(abs(s)<e['half']+.35)&(abs(p)<1.1)&(abs(z)<1.0)
    v,f,labels=refine(v,f,labels,mask)
c=v[f].mean(1); changes=[]
for e in eyes:
    s,p,z=coordinates(c,e);half=e['half']
    roi=(abs(s)<half+.20)&(abs(p)<.95)&(z>-.95)&(z<.70)
    clear=roi&np.isin(labels,[4,5]);labels[clear]=4
    # A softly curved closed lash line: skin above and below, no iris/white.
    line=.24*(s/half)**2-.08
    taper=np.clip(1-(abs(s)/half)**4,0,1)
    thick=e['width']*(.5+.5*taper)
    ink=roi&(abs(s)<=half)&(abs(z-line)<thick/2)
    if e['lashes']:
        # Two short, tapered lashes at the outer corner, within the same eye ROI.
        for start,length in [(.62,.42),(.95,.38)]:
            t0=s-start
            lashz=.24*(start/half)**2-.08-.65*t0
            ink|=roi&(t0>=0)&(t0<=length)&(abs(z-lashz)<.11*(1-.65*t0/length))
    labels[ink]=5
    changes.append({'eye':e['name'],'cleared_faces':int(clear.sum()),'painted_faces':int(ink.sum())})
dest=OUT/'traditional_couple_150mm_closed_eyes.3mf'
mesh3mf.write_colorgroup_3mf(dest,v,f,labels,t.colorgroup,name='Traditional couple - refined closed eyes')
mesh3mf.write_obj_mtl(OUT/'traditional_couple_150mm_closed_eyes.obj',v,f,labels,t.colorgroup)
(JOB/'closed_eyes_audit.json').write_text(json.dumps({'eyes':eyes,'changes':changes,'faces':len(f),'vertices':len(v),'note':'Only eye surface colors and local triangulation changed. No eyelid volume reconstruction. Occluded bride far eye preserved.'},indent=2))
print(json.dumps(changes,indent=2))
