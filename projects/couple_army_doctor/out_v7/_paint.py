
from _audit_tools import *
from scipy.ndimage import gaussian_filter, binary_fill_holes, map_coordinates, label
import ast

# Reuse the project's conforming triangle cut without rerunning v6.
tree = ast.parse((source / 'fix_couple.py').read_text(encoding='utf-8-sig'))
fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'sdf_cut')
env = {'np':np,'V':v,'F':f,'L':old.copy()}
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(source / 'fix_couple.py'),'exec'),env)

def front_mask(box, ppm=60):
    ids, depth = raster(v,f,0,box,ppm=ppm)
    base = np.full(ids.shape,255,dtype=np.uint8)
    base[ids>=0] = old[ids[ids>=0]]
    return base,depth

def cut_front(name, box, depth, ppm, mask, paint, allowed, clip=None):
    vv,ff,ll=env['V'],env['F'],env['L']
    ox,oz,ex,ez=box
    cc=vv[ff].mean(1)
    ix=np.floor((cc[:,0]-ox)*ppm).astype(int)
    iz=np.floor((ez-cc[:,2])*ppm).astype(int)
    height,width=depth.shape
    match=(ix>=0)&(ix<width)&(iz>=0)&(iz<height)&np.isin(ll,allowed)
    ind=np.flatnonzero(match)
    dep=depth[iz[ind],ix[ind]]
    match[ind]=np.isfinite(dep)&(np.abs(cc[ind,1]-dep)<0.18)
    if clip is not None: match &= clip(cc)
    vi=np.unique(ff[match])
    vals=map_coordinates(mask,[(ez-vv[vi,2])*ppm-.5,(vv[vi,0]-ox)*ppm-.5],
                         order=1,mode='constant',cval=0.,prefilter=False)
    field=np.full(len(vv),.5)
    field[vi]=.5-vals
    before=np.count_nonzero(match & (ll==paint))
    cross=env['sdf_cut'](field,paint,match)
    print(name, 'old faces',before,'split',cross,flush=True)

# Two masks per eye. First paint the complete opening including the lash,
# then paint the clipped iris and upper lash. Approximating the reference by
# smoothing the already aligned edges keeps position, slant, and gaze.
face_regions=[
 ('officer',(-14,133,-1,139),0.065),
 ('doctor',(-1.35,120.4,7.4,125.8),0.075),
]
for who,box,sigma in face_regions:
    ppm=72
    base,dep=front_mask(box,ppm)
    xx=box[0]+(np.arange(base.shape[1])[None,:]+.5)/ppm
    zz=box[3]-(np.arange(base.shape[0])[:,None]+.5)/ppm
    if who=='doctor':
        window=(xx > -1.05) & (xx < 7.22) & ~((xx < 0.) & (zz > 124.25))
        eye_row=np.where(xx<2.4,122.55,123.98)
    else:
        window=(xx>-13.4)&(xx<-1.72)
        eye_row=137.02
    ink=(base==1)&window
    components,n=label(ink)
    for k in range(1,n+1):
        part=components==k
        if part.sum()<12 or part[0].any() or part[-1].any() or part[:,0].any() or part[:,-1].any():
            ink[part]=False
    # Remove paint just outside the two eye/brow groups before reapplying
    # the smooth contours. Limit by local depth and distance from the ink.
    opening=binary_fill_holes(ink|((base==2)&window))
    core=(ink|(base==2))&window
    expanded=(gaussian_filter(core.astype(float),ppm*.12)>.005) & (xx > (-1.03 if who=='doctor' else -14.0))
    cut_front(who+' reset',box,dep,ppm,expanded.astype(float),0,[1,2])
    white=opening & (zz<eye_row)
    cut_front(who+' eye opening',box,dep,ppm,gaussian_filter(white.astype(float),ppm*sigma),2,[0,1,2])
    # Only a tiny amount of smoothing on the iris keeps the lash line intact.
    cut_front(who+' brows and iris',box,dep,ppm,gaussian_filter(ink.astype(float),ppm*sigma*.77),1,[0,2])

ppm=60
box=(-16,113,0,129)
base,dep=front_mask(box,ppm)
xx=box[0]+(np.arange(base.shape[1])[None,:]+.5)/ppm
zz=box[3]-(np.arange(base.shape[0])[:,None]+.5)/ppm
# Remove the skin-colored wedges in the shirt beside the tie.
collar=(xx>-10.9)&(xx<-3.35)&(zz>114.0)&(zz<120.86)
collar |= (xx>-4.0)&(xx<-3.25)&(zz>120.2)&(zz<123.3)
cut_front('shirt collar',box,dep,ppm,collar.astype(float),2,[0])

box=(-1,87,19,108)
base,dep=front_mask(box,ppm)
xx=box[0]+(np.arange(base.shape[1])[None,:]+.5)/ppm
zz=box[3]-(np.arange(base.shape[0])[:,None]+.5)/ppm
cut_front('uniform fleck by scope',box,dep,ppm,((xx>3.1)&(xx<4.65)&(zz>101.3)&(zz<103.35)).astype(float),3,[2])
cut_front('stethoscope inside fleck',box,dep,ppm,((xx>11.45)&(xx<13.1)&(zz>99.1)&(zz<103.3)).astype(float),2,[4])

# Bridge interrupted beads with the smallest matching band across the
# visible wrist. Accept only the surface of the actual wrist.
box=(16,72,26,82)
base,dep=front_mask(box,ppm)
xx=box[0]+(np.arange(base.shape[1])[None,:]+.5)/ppm
zz=box[3]-(np.arange(base.shape[0])[:,None]+.5)/ppm
beads=np.array([(18.69,77.53),(19.02,77.00),(19.37,76.46),(19.85,76.07),
                (20.22,75.77),(20.63,75.44),(21.05,75.13),(21.53,74.91),
                (22.04,74.74),(22.55,74.65)])
band=np.zeros(base.shape,dtype=bool)
for (x,z),(a,b) in zip(beads[:-1],beads[1:]):
    dx,dz=a-x,b-z
    alpha=np.clip(((xx-x)*dx+(zz-z)*dz)/(dx*dx+dz*dz),0,1)
    band|=(xx-x-alpha*dx)**2+(zz-z-alpha*dz)**2<.255**2
cut_front('bracelet connected across beads',box,dep,ppm,band.astype(float),4,[0])

vv,ff,ll=env['V'],env['F'],env['L']
mesh=trimesh.Trimesh(vv,ff,process=False)
assert mesh.is_watertight and mesh.is_winding_consistent and mesh.body_count==1
assert np.all(mesh.area_faces>0)
base_area=trimesh.Trimesh(v,f,process=False).area
assert abs(mesh.area-base_area)<1e-7*base_area
np.savez(out/'_paint_v7.npz',v=vv,f=ff.astype(np.int32),l=ll.astype(np.uint8))
for name,yaw,box,elev,ppm in panels + [('his_eyes',0,(-14,132,-1,140),0,56)]:
    bef,_=raster(v,f,yaw,box,elev,ppm)
    aft,_=raster(vv,ff,yaw,box,elev,ppm)
    a=img(bef,old,box,ppm)
    b=img(aft,ll,box,ppm)
    both=Image.new('RGB',(a.width*2,a.height),'white')
    both.paste(a,(0,0))
    both.paste(b,(a.width,0))
    both.save(out/f'_verify_{name}.png')
print('finish mesh',len(ff),'faces. Surface area',mesh.area,flush=True)


