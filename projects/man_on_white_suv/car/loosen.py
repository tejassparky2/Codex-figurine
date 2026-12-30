"""loosen.py : run after car.py --split, before plates.py.  The two halves are printed standing on supports; scars.py showed the marks lie exactly where wheels, floor, bumper and rear glass are glued (0.10-0.16 mm room, our rule over support marks is 0.30).
Only the small black parts get thinner there, the halves stay as they are.  Also: rails free on their whole way in, tyres 0.6 mm flat at the bottom (flat on flat holds the glue; a round tyre touches a line)."""
import numpy as np,manifold3d as mf,glob,os; M=mf.Manifold; W='projects/man_on_white_suv/car/w/'; S='projects/man_on_white_suv/car/sim/'; FLAT=.6
mk=lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); o=lambda n:mk(np.load(W+'orig/'+n+'.npz'))
def sv(n,m,c): m=M.compose([q for q in m.decompose() if q.volume()>.3]); u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(W+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=f,l=np.full(len(f),c)); return m
H=mk(np.load(S+'front.npz'))+mk(np.load(S+'rear.npz')); U=lambda L:M.batch_boolean(L,mf.OpType.Add)
def near(m,p=2.): b=m.bounding_box(); return H^M.cube(tuple(b[i+3]-b[i]+2*p for i in range(3))).translate(tuple(b[i]-p for i in range(3)))
def clear(m,shifts): h=near(m); return m-U([h.translate(s) for s in shifts])
def say(n,a,b): print('%-10s %.2f -> %.2f cm3, pieces %d'%(n,a.volume()/1000,b.volume()/1000,len(b.decompose())))
w=o('w_1'); parts=[]
for q in w.decompose(): parts.append(clear(q,[(0,0,-.3),(0,.3,0),(0,-.3,0),(0,.21,-.21),(0,-.21,-.21)]) if q.volume()>200 else q)
w1=U(parts).trim_by_plane((0,0,1),FLAT); say('wheels',w,sv('w_1',w1,1)); w2=o('w_2'); say('rims',w2,sv('w_2',w2.trim_by_plane((0,0,1),FLAT),2))
f=o('u_floor'); say('floor',f,sv('u_floor',clear(f,[(0,0,-.3)]),1))
a=o('u_apron'); say('bumper',a,sv('u_apron',clear(a,[(0,0,-.3),(0,.28,0),(0,.2,-.2)]),1))
g=o('i_glass_rear'); say('rear glass',g,sv('i_glass_rear',clear(g,[(0,.28,0),(0,.2,.15),(0,0,-.25),(0,.18,-.18)]),1))
r=o('u_rail'); r2=M.batch_boolean([r]+[r.translate(q) for q in ((.1,0,0),(-.1,0,0),(0,.24,0),(0,-.24,0),(0,0,-.05))],mf.OpType.Intersect); say('rails',r,sv('u_rail',r2,1))
# a spare, slimmer badge on the black plate: the one on the front plate has only 0.10 mm room
e=mk(np.load(W+'i_emblem.npz')); b=e.bounding_box(); cx,cz=(b[0]+b[3])/2,(b[2]+b[5])/2; kx,kz=1-.14/(b[3]-b[0]),1-.14/(b[5]-b[2]); say('badge 2',e,sv('i_emblem2',e.translate((-cx,0,-cz)).scale((kx,1,kz)).translate((cx,0,cz)),2))
