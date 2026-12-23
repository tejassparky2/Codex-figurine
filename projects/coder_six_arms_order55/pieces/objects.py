"""objects.py : base, books, mug in the scene's own place (his soles at z = 0) -> base.npz books.npz mug.npz ; tells what touches what"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; import npz_store; from text import text; from shapes import *
J='projects/coder_six_arms_order55/pieces/'; CS=M.CrossSection; Mf=M.Manifold; IN=.8
def save(k,B):
    V,F,L=[],[],[]; n=0
    for c,m in B.items():
        g=m.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); V.append(v); F.append(f+n); L.append(np.full(len(f),COL.index(c))); n+=len(v)
    np.savez(J+k+'.npz',v=np.vstack(V).astype(np.float32),f=np.vstack(F).astype(np.int32),l=np.concatenate(L).astype(np.int16)); print(k,{c:round(m.volume()) for c,m in B.items()},'mm3')
def front(cs,y,x0,z0): return Mf.extrude(cs,IN+1).transform(np.array([[1,0,0,x0],[0,0,1,y-1],[0,1,0,z0]],float))      # drawing plane = x, z ; goes IN deep behind the face at y
# base: round (owner 2026-12-23 "We can make round base"); the text runs round the front
BR,CY,HH=71.,-12.,14.; b=slab(CS.circle(BR,256),HH,1.0,.3).translate((0,CY,-HH)); t=CS(); x=0; fs='seguibl.ttf'
for i,w in enumerate(('Code','Play','Learn','Snack')):
    q,wd=text(w,fs,5.4,.25); t=t+q.translate((x,0)); x+=wd
    if i<3: t=t+circ(x+4.2,2.4,.95); x+=8.4
s=90/x if x>90 else 1; t=t.scale((s,s)).translate((-x*s/2,7.0))+cap(-25,25,3.1,1.1)
u=Mf.extrude(t,IN+1).refine_to_length(.6).warp_batch(lambda p: np.c_[(BR-IN+p[:,2])*np.cos(-np.pi/2+p[:,0]/BR),CY+(BR-IN+p[:,2])*np.sin(-np.pi/2+p[:,0]/BR),p[:,1]-HH]); save('base',{'black':b-u,'white':b^u}); print('text width',round(x*s,1),'scale',round(s,3))
# books
B={}; add=lambda c,m: B.__setitem__(c,B[c]+m if c in B else m); X0,X1,Y0,Y1=-62.6,-29.6,-39.,-25.2; h=6.3
for i,(name,cov,sq,dx) in enumerate((('BIM & Construction','jeans','yellow',0.),('Data Science','jeans','green',.5),('System Design','jeans','pink',-.4),('AI Tools','black','red',.9))):
    z=i*h; x0,x1=X0+dx,X1+dx; c=Mf.extrude(rr(0,0,x1-x0,h-.25,1.0),Y1-Y0).transform(np.array([[1,0,0,x0],[0,0,1,Y0],[0,1,0,z]],float)); c=c+Mf.cube((x1-x0-1.6,Y1-Y0-1.6,.5)).translate((x0+.8,Y0+.8,z+h-.3))*1 if False else c
    pg=Mf.cube((3.2,Y1-Y0-1.6,h-1.9)).translate((x1-2.6,Y0+1.6,z+.85)); gap=Mf.cube((2,Y1-Y0,h-1.9)).translate((x1-.6,Y0+1.6,z+.85)); c=c-gap; pg=pg-gap
    cap_h=3.3; q,wd=text(name,'seguibl.ttf' if len(name)<14 else 'seguibl.ttf',cap_h,.05); room=x1-x0-7.6; nar=min(1,room/wd); q,wd=text(name,'seguibl.ttf',cap_h,.05,nar); T=front(q,Y0,x0+5.8,z+1.45); Q=front(rr(0,0,3.2,3.2,.4),Y0,x0+1.4,z+1.45); print(f'  {name}: letters {cap_h} mm high, width factor {nar:.2f}'); body=c-pg
    add('white',(body^T)+(c^pg)); add(sq,body^Q); add(cov,body-T-Q)
    if i<3: add(cov,Mf.cube((x1-x0-5,Y1-Y0-3,.6)).translate((x0+2,Y0+1.5,z+h-.4)))
save('books',B)
# mug
C=np.array([48.5,-30.]); R,HM=9.2,19.5; cup=Mf.revolve(CS([[(0,0),(R-.6,0),(R,.6),(R,HM-.5),(R-.5,HM),(R-1.4,HM),(R-1.9,HM-.5),(R-1.9,2.5),(0,2.5)]]),96); ring=Mf.revolve(CS.circle(1.55,32).translate((4.9,0)),64).transform(np.array([[1,0,0,R+1.2],[0,0,1,0],[0,1,0,HM*.52]],float)); ring=ring-Mf.cylinder(HM+4,R-.6,R-.6,96).translate((0,0,-2)); q1,w1=text('Build','seguibl.ttf',3.5,.1); q2,w2=text('Better','seguibl.ttf',3.5,.1); m=q1.translate((-w1/2,12.6))+q2.translate((-w2/2,7.7))+circ(-1.5,5.6,.55)+circ(1.5,5.6,.55)+stroke([(-2.4,3.9),(-1.6,3.0),(-.6,2.55),(.6,2.55),(1.6,3.0),(2.4,3.9)],.85)
a0=np.radians(-90-8); tx=Mf.extrude(m,IN+1).refine_to_length(.45).warp_batch(lambda p: np.c_[(R-IN+p[:,2])*np.cos(a0+p[:,0]/R),(R-IN+p[:,2])*np.sin(a0+p[:,0]/R),p[:,1]]); cup=cup+ring; tr=lambda k: k.translate((C[0],C[1],0)); save('mug',{'white':tr(cup-tx),'black':tr(cup^tx)})
if '--fit' in sys.argv:
    z=np.load(J+'man.npz'); man=M.Manifold(M.Mesh(vert_properties=z['v'],tri_verts=z['f'].astype(np.uint32)))
    for k,g in (('books',Mf.batch_boolean(list(B.values()),M.OpType.Add)),('mug',tr(cup)),('base',b)): print('overlap with the man:',k,round((man^g).volume(),2),'mm3')

P_=np.array([(X0-.4,Y0),(X0-.4,Y1),(C[0]+R+1.2+6.45,C[1])]); print('furthest corner from the rim, mm:',np.round(BR-np.hypot(P_[:,0],P_[:,1]-CY),1))
