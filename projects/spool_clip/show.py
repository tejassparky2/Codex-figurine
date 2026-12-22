import sys; sys.path.insert(0,'projects/spool_clip'); import clip, numpy as np, manifold3d as m
from PIL import Image, ImageDraw
im=Image.new('RGB',(1500,760),'white'); d=ImageDraw.Draw(im); S=34
for j,(n,(jaw,lo,hi)) in enumerate(clip.SIZES.items()):
    s,c=clip.outline(jaw); ox,oy=170+j*490,270; T=lambda p:(ox+p[0]*S,oy-p[1]*S); t=(lo+hi)/2; x0=(c-t)/2; d.rectangle([T((x0,0)),T((x0+t,-13.6))],fill='#cfe3ff')
    a=lambda p:sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2
    for p in sorted(s.to_polygons(),key=lambda p:-abs(a(p))): d.polygon([T(q) for q in p],fill='#e0902a' if a(p)>0 else 'white',outline='black')
    d.ellipse([T((clip.CX-.875,clip.CY+.875)),T((clip.CX+.875,clip.CY-.875))],fill='#c02020'); d.text((ox-60,20),f'{n}: rim {lo}-{hi} mm',fill='black')
im.save('projects/spool_clip/outline.png')
# on a spool: rim 200 mm, 2.5 thick, 60 between rims, wound filament, clip S, end in the clip
R=100.; th=3.2; b,s,c=clip.solid(2.6,2); cyl=lambda r,h,x:m.Manifold.cylinder(h,r,r,240).rotate((0,90,0)).translate((x,0,0))
off=(c-th)/2; rim=cyl(R,th,off)-cyl(27,th+2,off-1); rim2=cyl(R,th,off+th+60)-cyl(27,th+2,off+th+59); roll=cyl(78,60,off+th)-cyl(27,62,off+th-1)
B=b.translate((0,0,-6.5)).translate((0,R,0)); part=[(roll,3),(rim+rim2,4),(B,0)]
path=[]                                                          # filament: leaves the roll, rises over the rim edge, runs through the clip
for u in np.linspace(0,1,60):
    a=-1.15*(1-u); q=min(1,max(0,(u-.35)/.5)); q=q*q*(3-2*q); r=79*(1-q)+(R+clip.CY)*q+3.6*np.exp(-((u-.83)/.10)**2); x=(off+th+7)*(1-q)+clip.CX*q; path.append((x,r*np.cos(a),r*np.sin(a)))
path+=[(clip.CX,R+clip.CY,z) for z in np.linspace(.5,17,12)]; path=[p for i,p in enumerate(path)]
fil=m.Manifold.batch_boolean([m.Manifold.hull(m.Manifold.sphere(.875,16).translate(p)+m.Manifold.sphere(.875,16).translate(q)) for p,q in zip(path,path[1:])],m.OpType.Add); part.append((fil,3))
V=[];F=[];L=[];o=0
for g,l in part:
    q=g.to_mesh(); v=np.asarray(q.vert_properties)[:,:3]; f=np.asarray(q.tri_verts); V.append(v);F.append(f+o);L.append(clip.colours(q) if l==0 else np.full(len(f),l,np.int8)); o+=len(v)
V=np.vstack(V); V=np.c_[V[:,2],V[:,0],V[:,1]]; F=np.vstack(F).astype(np.int32)
np.savez('projects/spool_clip/scene.npz',v=V,f=F,l=np.concatenate(L)); print(V.min(0),V.max(0))
