"""split_bag.py : golf bag for the U1 without a stop: black foot off (flat disc, printed apart, glued flat), the two doubled clubs behind go, five holes for the flag poles in a row behind the clubs.
b1.npz (0 navy 1 black 2 rust 3 silver 4 gold) -> parts/b/bag.npz (0 navy 1 rust 2 silver 3 gold), foot.npz, poles.json"""
import sys,json; sys.path[:0]=['scripts','scripts/auto']; import numpy as np,manifold3d as mf; from paint_bool import Paint,biggest; J='projects/golf_manager_200/'; O=J+'parts/b/'; M=mf.Manifold; mf.set_circular_segments(96)
z=np.load(J+'color_bag/work/b1.npz'); v,F,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(); P=Paint(); g=P.add(v,F,l); cyl=lambda x,y,r,z0,z1:M.cylinder(z1-z0,r).translate((x,y,z0)); C=np.array([.5,3.])
m=mf.Manifold(mf.Mesh(v.astype(np.float32),F.astype(np.uint32))); fl=[]                                                    # floor of the mouth
for x,y in((2,12),(-4,13),(8,11),(0,-6),(5,-5)): s=m^M.cube((.2,.2,30)).translate((x-.1,y-.1,55)); fl.append(max(q.bounding_box()[5] for q in s.decompose() if q.bounding_box()[2]<55.1))
FL=float(np.median(fl)); print('mouth floor at z',np.round(fl,2)); CUT=4.35
box=lambda x0,x1,y0,y1,z0,z1:M.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0)); rear=box(-40,-11.9,4.7,30,FL+.02,120)+box(-12,1,6.45,30,FL+.02,120); rear=(rear^cyl(*C,14.05,FL,78.2))+(rear^box(-60,60,-60,60,78.15,130)); X=[-8.5,-4.0,.5,5.0,9.5]; Y0=9.6; R=1.75
# flat at the back, round in front: a pole goes in one way only and the flag looks forward
H=R+.15; poles=sum((cyl(x,Y0,H,FL-16.,FL+20)+box(x-H,x+H,Y0,Y0+H,FL-16.,FL+20) for x in X),M()); g=biggest(g-P.solid(rear,3),1); g=biggest(g-P.solid(poles,0)-P.solid(box(-60,60,-60,60,-5,CUT),0)); 
# Tripo's clubs go (heads and shafts 1.4 x too big against the customer's photo), the clubs of clubs.py come in
top=box(-60,60,-60,60,78.6,140)+cyl(*C,14.05,FL+.02,140); g=biggest(g-P.solid(top^(M.cube((200,200,200),True)-box(16.5,60,-60,8,60,84)),0)); q=np.load(J+'parts/b/clubs.npz')
# the rim where Tripo's clubs had grown into it: made new as a clean ring piece (measured on the rest of the rim: circle 17.8 round (-.71, 3.26), top 77.85)
rc=(-.71,3.26); wed=lambda t0,t1,z0,z1:M.extrude(mf.CrossSection([[(0,0)]+[(30*np.cos(np.radians(t)),30*np.sin(np.radians(t))) for t in np.linspace(t0,t1,60)]],mf.FillRule.NonZero),z1-z0).translate((*rc,z0)); rg=lambda r0,r1,z0,z1:M.cylinder(z1-z0,r1).translate((*rc,z0))-M.cylinder(z1-z0+2,r0).translate((*rc,z0-1))
g=biggest(g-P.solid(rg(12.,20.,75.3,79.5)^wed(101,302,75,80),0)); g=g+P.solid(M.revolve(mf.CrossSection.circle(2.03,64).translate((15.8,0)),160).translate((*rc,75.82))^wed(100,303,73,79),0)
# floor of the mouth raised to 2.3 mm under the rim (not seen from the front): the thin 1:1 shafts stand free on 8 mm only; the pole holes go on through it, 0.3 mm wider a side
UP=75.55; g=g+P.solid(cyl(*C,14.5,FL-.3,UP),0); H2=R+.3; g=biggest(g-P.solid(poles+sum((cyl(x,Y0,H2,FL+1.,FL+20)+box(x-H2,x+H2,Y0,Y0+H2,FL+1.,FL+20) for x in X),M()),0))
for k in range(5): f_=q['f'][q['l']==k]; u_=np.unique(f_); h_=np.full(len(q['v']),-1); h_[u_]=np.arange(len(u_)); g=g+P.solid(M(mf.Mesh(q['v'][u_].astype(np.float32),h_[f_].astype(np.uint32))),3)
g=biggest(g)
V,f,L,new=P.out(g); V[:,2]-=CUT; L=np.where(L==1,2,L); c=V[f].mean(1); K=np.array([0,1,1,2,3])[L]
T=V[f]; a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); print('open edges',(np.unique(e,axis=0,return_counts=True)[1]!=2).sum(),'height',V[:,2].max().round(1),'glue face %.0f mm2'%a[(T[:,:,2]<.01).all(1)].sum())
for i,n in enumerate('navy rust silver gold'.split()): print('  ',n,T[K==i][:,:,2].min().round(1),T[K==i][:,:,2].max().round(1),a[K==i].sum().round())
np.savez(O+'bag.npz',v=V,f=f,l=K.astype(np.int16)); ft=m.trim_by_plane((0,0,-1),-CUT); u=ft.to_mesh(); np.savez(O+'foot.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); json.dump(dict(x=X,y=Y0,r=R,floor=FL-CUT,deep=16.,foot=CUT),open(O+'poles.json','w'))
