"""Reference close-up pass: closed lid volume, curved lash fans, tapered brows."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[2];JOB=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
import mesh3mf,meshutil
sys.path.insert(0,str(Path.home()/'.codex/skills/figurine-colorize/scripts'))
from paint_features import refine
OUT=JOB/'models/reference_eyes';OUT.mkdir(exist_ok=True)
src=JOB/'models/final_refined/traditional_couple_150mm_refined.3mf'
t=mesh3mf.read_3mf(src);v,f,lab=t.mesh.vertices.copy(),t.mesh.triangles,t.mesh.face_color_index
eyes=[dict(name='bride near',center=[4.2,7.55,118.99],axis=[.70,.714,0],out=[-.714,.70,0],half=1.30,width=.43,lashes=7),
dict(name='groom near',center=[-.23,6.76,129.62],axis=[-.51,.86,0],out=[.86,.51,0],half=1.40,width=.40,lashes=6),
dict(name='groom far',center=[1.88,1.17,129.62],axis=[.13,.9915,0],out=[.9915,-.13,0],half=1.55,width=.40,lashes=6)]
brows=[dict(name='bride',center=[3.25,7.45,120.92],axis=[.65,.76,0],out=[-.76,.65,0],half=1.60,width=.46,arch=.38),
dict(name='groom near',center=[.88,6.83,131.51],axis=[-.57,.822,0],out=[.822,.57,0],half=1.83,width=.65,arch=.31),
dict(name='groom far',center=[2.62,1.28,131.58],axis=[.16,.987,0],out=[.987,-.16,0],half=1.95,width=.65,arch=.31)]
def local(c,e):
    a=np.asarray(e['axis'],float);a/=np.linalg.norm(a)
    n=np.asarray(e['out'],float);n/=np.linalg.norm(n)
    d=c-np.asarray(e['center']);return d@a,d@n,d[:,2],n
c=v[f].mean(1);mask=np.zeros(len(f),bool)
for e in eyes+brows:
    s,p,z,n=local(c,e);mask|=(abs(s)<e['half']+.6)&(abs(p)<1.2)&(abs(z)<1.65)
v,f,lab=refine(v,f,lab,mask)
before=v.copy();normals=meshutil.face_normals(v,f)
# Vertex normals are only used to keep the local sculpt on the outward-facing skin.
vn=np.zeros_like(v)
for j in range(3):np.add.at(vn,f[:,j],normals)
vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
surface_report=[]
for e in eyes:
    s,p,z,n=local(v,e);h=e['half']
    near=(abs(s)<h+1.1)&(abs(p)<1.4)&(abs(z)<1.75)&((vn@n)>.15)
    radius=(s/(h+1.1))**2+(z/1.75)**2
    # Fit surrounding skin, excluding the depressed eye opening itself.
    ring=near&(radius<1)&(((s/h)**2+((z-.2)/.95)**2)>1)
    ids=np.flatnonzero(ring)
    X=np.stack([np.ones(len(ids)),s[ids],z[ids],s[ids]**2,s[ids]*z[ids],z[ids]**2],1)
    coef=np.linalg.lstsq(X,p[ids],rcond=None)[0]
    target=coef[0]+coef[1]*s+coef[2]*z+coef[3]*s*s+coef[4]*s*z+coef[5]*z*z
    envelope=np.clip(1-(s/(h+.3))**2,0,1)*np.clip(1-((z-.15)/1.05)**2,0,1)
    # Fill only the recessed opening; keep surrounding facial anatomy in place.
    delta=np.clip(target+.10*envelope-p,0,.24)*envelope
    active=near&(abs(s)<h+.3)&(z>-.7)&(z<1.2)
    delta[~active]=0
    v+=delta[:,None]*n
    surface_report.append({'eye':e['name'],'moved_vertices':int((delta>1e-6).sum()),'maximum_outward_mm':float(delta.max())})

# Fine source triangles near folds can overturn under a smooth-looking sculpt.
# Back off their local displacement until every triangle retains orientation.
displacement=v-before
from scipy.sparse import coo_matrix
edges=np.unique(np.sort(meshutil.edge_array(f),axis=1),axis=0)
length=np.linalg.norm(before[edges[:,0]]-before[edges[:,1]],axis=1)
weight=1/np.maximum(length,.03)
A=coo_matrix((np.r_[weight,weight],(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(v),len(v))).tocsr()
degree=np.asarray(A.sum(1)).ravel()
for _ in range(12):displacement=.5*displacement+.5*(A@displacement)/np.maximum(degree[:,None],1e-12)
original_normals=meshutil.face_normals(before,f)
original_areas=meshutil.face_areas(before,f)
valid_original=original_areas>1e-12
strength=1.;guarded=0
for iteration in range(32):
    v=before+displacement*strength
    ndot=(original_normals*meshutil.face_normals(v,f)).sum(1)
    bad=valid_original&((ndot<.10)|(meshutil.face_areas(v,f)<original_areas*.05))
    if not bad.any():break
    guarded+=int(bad.sum());strength*=.5
else:raise RuntimeError('Local eyelid sculpt did not pass orientation check')
assert (ndot[valid_original]>.099).all()
c=v[f].mean(1);report=[]
for e in eyes:
    s,p,z,n=local(c,e);h=e['half']
    roi=(abs(s)<h+.55)&(abs(p)<1.5)&(z>-.95)&(z<.85)&np.isin(lab,[4,5])
    lab[roi]=4
    u=np.clip(s/h,-1.4,1.4)
    curve=.26*u*u-.13
    taper=np.clip(1-abs(u)**3,0,1)**.55
    width=e['width']*(.22+.78*taper)
    ink=roi&(abs(s)<=h)&(abs(z-curve)<width/2)
    # Reference lashes fan below the closed lid and taper individually.
    for j,start in enumerate(np.linspace(-.45*h,.78*h,e['lashes'])):
        length=.23+.18*(j/(e['lashes']-1))
        dx=.16+.15*j/(e['lashes']-1)
        dz=-length
        anchor=.26*(start/h)**2-.13-.045
        a=(s-start);b=(z-anchor)
        tt=np.clip((a*dx+b*dz)/(dx*dx+dz*dz),0,1)
        distance=np.hypot(a-tt*dx,b-tt*dz)
        ink|=roi&(distance<(.105*(1-.72*tt)))&(a>-.12)&(b<.12)
    # Delicate outer wing, no eye whites or iris.
    ss=s-h
    wing=roi&(ss>=-.12)&(ss<.28)&(abs(z-(.13+.40*ss))<.10*np.clip(1-ss/.30,0,1))
    ink|=wing;lab[ink]=5
    report.append({'eye':e['name'],'dark_faces':int(ink.sum()),'lash_count':e['lashes']})
for e in brows:
    s,p,z,n=local(c,e);h=e['half'];u=s/h
    roi=(abs(s)<h+.7)&(abs(p)<1.65)&(abs(z)<.95)&np.isin(lab,[4,5])
    lab[roi]=4
    curve=e['arch']*(1-u*u)-.10*u
    # Full inner brow with a long tapered outer tip, as in the supplied closeup.
    width=e['width']*np.clip((1-u)/2,.035,1)**.52*np.clip((u+1)*4,0,1)**.35
    ink=roi&(abs(u)<=1)&(abs(z-curve)<width/2);lab[ink]=5

dest=OUT/'traditional_couple_150mm_reference_eyes.3mf'
mesh3mf.write_colorgroup_3mf(dest,v,f,lab,t.colorgroup,name='Traditional couple reference closed eyelids')
from precise_3mf import preserve_vertices
preserve_vertices(dest,v)
np.savez_compressed(OUT/'precise_mesh.npz',vertices=v)
serialized=mesh3mf.read_3mf(dest)
serialized_dot=(original_normals*meshutil.face_normals(serialized.mesh.vertices,serialized.mesh.triangles)).sum(1)
assert (serialized_dot[valid_original]>.099).all(), 'Export changed local triangle orientation'
mesh3mf.write_obj_mtl(OUT/'traditional_couple_150mm_reference_eyes.obj',v,f,lab,t.colorgroup)
audit={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'eyelids':surface_report,'paint':report,
       'maximum_vertex_displacement_mm':float(np.linalg.norm(v-before,axis=1).max()),'dimensions_mm':np.ptp(v,axis=0).tolist(),
       'orientation_guard':{'iterations':iteration,'sculpt_strength':strength,'minimum_normal_dot':float(serialized_dot[valid_original].min()),'inverted_triangles':int(((serialized_dot<0)&valid_original).sum()),'fold_backoff_checks':guarded,'preexisting_zero_area_after_subdivision':int((~valid_original).sum())},
       'scope':'Local near-eye surface fill and reference-guided paint. Bride far eye remains occluded and unmodified; no global facial proportion or pose changes.'}
(OUT/'eye_sculpt_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
