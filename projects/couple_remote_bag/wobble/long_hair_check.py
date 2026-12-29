"""long_hair_check.py : can ALL her long hair stay ONE piece with the head? (owner 29 Dec: "With full hair with it's weight will it wobble?", "Won't it looks odd when half hair stays and half wobbles?")
Plain shapes of her real size, spring 9.6 x 21.8 mm measured from his photos (wire 0.55-0.65), 15 mm free.  Weight, balance, speed, and the lean until the hair touches back or shoulders."""
import numpy as np, manifold3d as mf, math, trimesh
M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(64); rho=1.24e-3; g=9.81e-3; E=206000.; G=E/2.6; FREE,GAP=15.,2.5
pill=lambda w,d,h,z=0: M.extrude(CS.batch_hull([CS.circle(d/2).translate((-(w-d)/2,0)),CS.circle(d/2).translate(((w-d)/2,0))]),h).translate((0,0,z)); ell=lambda a,b,c,p: M.sphere(1,72).scale((a,b,c)).translate(p)
def pr(m): u=m.to_mesh(); t=trimesh.Trimesh(u.vert_properties[:,:3],u.tri_verts); return t.volume,t.center_mass,t.area
back=8.5; P=25.; torso=M.hull(pill(33,17,.1,0)+pill(31,15,.1,P-2.5))+M.cylinder(P,6,6)      # shoulders 33 mm wide, neck 12 mm
for air in (3.,4.,5.):
  for T in (4.,5.5):
    yh=-(back+air); hair=M.batch_hull([pill(27,T,.1).translate((0,yh-T/2,-22)),pill(35,T,.1).translate((0,yh-T/2,0)),pill(33,T,.1).translate((0,yh-T/2,20))])
    skull=ell(17,17,19.5,(0,0,19.5)); shell=ell(18.3,18.3,20,(0,-1.5,20))-M.cube((80,60,80),True).translate((0,33,20)); h=skull+shell+hair; h-=M.cylinder(12.6,7.5,7.5).translate((0,0,-.1)); front=h^M.cube((80,40,60),True).translate((0,20+4,20))
    V,c,A=pr(h); w=(A*1.2+max(0,V-A*1.2)*.10)*rho; Vf,cf,Af=pr(front); best=None
    for fill in np.arange(0,1.01,.1):      # face front filled as counterweight
        add=max(0,Vf-1.2*Af*.6)*(.9*fill)*rho; cc=(c*w+cf*add)/(w+add)
        if best is None or abs(cc[1])<abs(best[1][1]): best=(w+add,cc,fill)
    W,cc,fill=best; z=cc[2]+GAP-FREE/2; H0=h.translate((0,0,GAP-FREE/2)); lim={}
    for nm,ax in (('back',(1,0,0)),('front',(-1,0,0)),('side',(0,1,0))):
        for a in np.arange(1,21,1.):
            if (H0.rotate(tuple(a*v for v in ax)).translate((0,0,P+FREE/2))^torso).volume()>.05: break
        lim[nm]=int(a-1)
    s=[]
    for d in (.55,.6,.65):
        K=2*E*math.pi*d**4/64*G/(math.pi*4.3*(9.6-d)/2*(E+2*G)); k=K-W*g*z; JJ=W*1e-3*(z*z+230)*1e-6; s.append(f'{math.sqrt(k*1e-3/JJ)/2/math.pi:.1f}/s, leans {math.degrees(-W*g*cc[1]/k):.0f} deg' if k>0 else 'falls')
    print(f'air {air:.0f} hair {T} mm thick: {W:.1f} g (face filled {fill*100:.0f} %), centre {cc[1]:.1f} mm from the spring | wire .55 {s[0]} | .6 {s[1]} | .65 {s[2]} | free lean {lim}')
