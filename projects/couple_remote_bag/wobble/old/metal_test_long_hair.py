"""metal_test.py : wobble test for order 61 with the METAL springs of the owner's 200-piece kit (photo 29 Dec 2026).
Spring: compression 9.5 x 19 mm (12 in the box).  Both ends sit 3.5 mm deep in a ring groove (10.0 / 7.6 mm), 12 mm stay free; most of it is hidden in the head, 2.5 mm air under the chin.
Him: plain head 30 x 33 x 39 mm on a neck 15 mm.  Her: head 34 x 34 x 40 mm + hair down the back, 62 mm long, on a neck 11.7 mm with shoulders and a back; 3 mm air to the hair (the hard case: the hair pulls the head backwards)."""
import numpy as np, manifold3d as mf, math, json
D='projects/couple_remote_bag/wobble/w/'; import os; os.makedirs(D,exist_ok=True)
M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(72)
GO,GI,DEEP,FREE,GAP=10.0,7.6,3.5,12.0,2.5; POCK=15.0
def cyl(d,h,z=0,d2=None): return M.cylinder(h,d/2,(d2 or d)/2).translate((0,0,z))
def groove(z,up):   # ring groove, opening at z, going up or down, little lead-in at the opening
    s=1 if up else -1; a=cyl(GO,DEEP+.01,z if up else z-DEEP-.01)-cyl(GI,DEEP+.01,z if up else z-DEEP-.01); return a+(cyl(GO,.4,z-.01,GO-.8)+cyl(GO+.8,.4,z-.01,GO)-cyl(GI,.5,z-.02) if up else cyl(GO,.4,z-.4,GO+.8)-cyl(GI,.5,z-.45))
def ell(rx,ry,rz,c): return M.sphere(1,96).scale((rx,ry,rz)).translate(c)
def egg(rx,ry,rz,c): return M.batch_hull([ell(rx,ry,rz,c),M.cylinder(.1,.6).scale((rx,ry,1)).translate((c[0],c[1],c[2]+rz-.1))])     # flat crown, no overhang over 45 deg when it prints on its crown
def head(rx,ry,H,hair=None):
    h=egg(rx,ry,H/2,(0,0,H/2)); h=h^M.cube((200,200,H),True).translate((0,0,H/2+1.2)); z0=1.2       # flat chin, 1.2 mm cut
    if hair is not None: h+=hair
    p=FREE-GAP; h-=cyl(POCK,p+.01,z0-.01)+cyl(POCK+1.5,.8,z0-.01,POCK)
    h-=groove(z0+p,True); return h.translate((0,0,-z0))      # chin at z=0
def pill(w,d,h,z=0): 
    c=CS.batch_hull([CS.circle(d/2).translate((-(w-d)/2,0)),CS.circle(d/2).translate(((w-d)/2,0))]); return M.extrude(c,h).translate((0,0,z))
# him
him_h=head(15,16.5,39.0+1.2); P1=14.0; him_b=cyl(42,3,0)+cyl(15,P1)-groove(P1,False)
# her: hair = shell round the back of the head + a flat mass behind the back, 22 mm below the chin
back=9.0; air=3.0; inner=-(back+air); T=4.5
hair=M.batch_hull([pill(30,T,1,0).translate((0,inner-T/2,-22)),pill(38,T,1).translate((0,inner-T/2,4)),pill(34,T,1).translate((0,inner-T/2,24))])
hair+=egg(18.5,18.5,20,(0,-1.5,21.2))-M.cube((80,60,80),True).translate((0,30+3,0))
her_h=head(17,17,40.0+1.2,hair); P2=29.0; body=pill(30,2*back,P2-4,0)+M.hull(pill(30,2*back,.1,P2-4.1)+cyl(11.7,.1,P2-2))+cyl(11.7,P2)
her_b=pill(52,40,3,0)+body-groove(P2,False)
FACE=float(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 5.0
face=her_h^M.cube((80,40,80),True).translate((0,20+FACE,0)); rest=her_h-M.cube((80,40,80),True).translate((0,20+FACE,0))
# numbers
rho=1.24e-3; g=9.81e-3
def props(m):   # solid volume, centre of mass, inertia estimate from sample points
    b=m.bounding_box(); mesh=m.to_mesh(); import trimesh; t=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts); return t.volume,t.center_mass,t.area
E=206000.; nu=.3; Gm=E/2.6
for nme,h in (('him',him_h),('her',her_h)):
    V,c,A=props(h); w=(A*1.2+ (V-A*1.2)*.10)*rho      # 3 walls 1.2 mm + 10 % inside
    if nme=='her':     # front part printed solid
        Vf,cf,Af=props(face); add_=(Vf-1.2*Af*.6)*.90*rho; c=(c*w+cf*add_)/(w+add_); w+=add_
    zc=c[2]+GAP; zm=FREE/2; W=w*g; r=np.array([c[1],zc-zm]); R2=(V*.75/math.pi)**(2/3); J=(w*1e-3)*((r[1]**2)+.5*R2)*1e-6
    print(f'{nme}: solid {V/1000:.1f} cm3, about {w:.1f} g, centre {c[1]:.1f} mm behind the spring, {r[1]:.1f} mm above its middle')
    for d in (.5,.6,.7,.8):
        I=math.pi*d**4/64; n=(19-2*DEEP)/(19-2*d)*6.5; k=2*E*I*Gm/(math.pi*n*(9.5-d)/2*(E+2*Gm)); s=k-W*r[1]
        print(f'   wire {d}: {k:.1f} Nmm/rad, '+(f'{math.sqrt(s*1e-3/J)/2/math.pi:.1f} wobbles/s, leans back {math.degrees(-W*r[0]/s):.0f} deg' if s>0 else 'falls over'))
def save(n,ms):
    for k_,q in enumerate(ms): u=q.to_mesh(); np.savez(D+n+(f'_{k_}' if len(ms)>1 else '')+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int))
def lay(n,ms,x,y,flip):
    ms=[q.rotate((180,0,0)) if flip else q for q in ms]; bs=np.array([q.bounding_box() for q in ms]); lo,hi=bs[:,:3].min(0),bs[:,3:].max(0); t_=(x-(lo[0]+hi[0])/2,y-(lo[1]+hi[1])/2,-lo[2]); ms=[q.translate(t_) for q in ms]; save(n,ms); print(n,'bodies',[len(q.decompose()) for q in ms],(hi-lo).round(1))
lay('p_himhead',[him_h],-24,24,True); lay('p_himbody',[him_b],-24,-24,False); lay('p_herhead',[rest,face],26,26,True); lay('p_herbody',[her_b],28,-24,False)
for n,h,b,P in (('him',him_h,him_b,P1),('her',her_h,her_b,P2)):
    H=h.translate((0,0,P+GAP)); print(n,'overlap',round((H^b).volume(),3),'smallest air',round(H.min_gap(b,10),2)); save('as_'+n+'h',[H]); save('as_'+n+'b',[b])
    for a in (4,6,8,10,12):
        q=[]
        for ax in ((a,0,0),(-a,0,0),(0,a,0)): q.append(round((h.translate((0,0,GAP-FREE/2)).rotate(ax).translate((0,0,P+FREE/2))^b).volume(),2))
        print('   tilt',a,'deg front/back/side touches (mm3):',q)
