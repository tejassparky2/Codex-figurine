"""metal2.py : the whole, uncut springs of his 200-piece kit in the new necks and heads (31 Dec 02:14 "Anyways to make it easy and wobble good as videos? With spring we have?").
Prints the swing for every compression spring of the lid label, then makes holders for the 7 x 12.5 one: a cap with a ring groove (spring end drops in 2 mm, a drop of gel later) and the same square pegs as the printed spring."""
import sys,math,json; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,wob2 as q
M=mf.Manifold; cyl=q.cyl; H={'him':(19.6,14.2,2438,2117,q.LF/2),'her':(19.9,10.4,6411,6243,q.LF/2)}                      # weight, balance point over the spring middle, inertia (weigh2.py)
if __name__=='__main__':
    print('spring (label), rings that move, wire -> stiffness, him / her swings a second; space between the holders is 13.2 mm = the 7 x 12.5 spring as measured on his photo against the printed window (13.2 long, 7.0 wide, 5 rings that move)')
    for nm,D,L,ns,ds in(('7 x 12.5',7,13.2,(5,),(.4,.45,.5)),('9.5 x 16',9.5,16,(3,4),(.5,.55)),('9.5 x 19',9.5,21.3,(4,),(.55,)),('7 x 19',7,19,(5,6),(.45,.5)),('9 x 35',9,35,(8,),(.55,))):
        for n in ns:
            for d in ds:
                K=200000*d**4/(64*(D-d)*n)*2/(1+1.3); up=max(L-13.2,-1.5); o=[]
                for g,h,Jy,Jx,_ in H.values(): h2=h+up/2; w=g*9.81e-3; Ke=K-w*h2; o.append('%.1f'%(math.sqrt(Ke*1e-3/((Jy+g*h2*h2)*1e-9))/2/math.pi) if Ke>.15*w*h2 else 'falls over')
                print(f'  {nm:9s} {n} rings wire {d:.2f}: K {K:4.1f}  him {o[0]}  her {o[1]}',('| %.0f mm too long: head stands higher'%(L-13.2) if L>15.5 else ''))
    a,b=q.PU[0]/2,q.PU[1]/2; c=q.PL[0]/2; s,gr=1.2,2.0; cap=cyl(9.4,gr+s,0)-(cyl(7.7,gr+1,-1)-cyl(5.5,gr+3,-2))-(cyl(8.1,.41,-.01,7.7)-cyl(5.1,1,-.3))          # groove 5.5 - 7.7 mm: takes 6.9 to 7.5 mm springs of 0.4 - 0.6 mm wire
    top=cap+(q.bx(a,b,gr+s-.05,gr+s+q.HU-1)+q.bx(a,b,gr+s+q.HU-1.01,gr+s+q.HU,a-.6,b-.6)); low=cap+((q.bx(c,c,gr+s-.05,gr+s+q.HL-1)+q.bx(c,c,gr+s+q.HL-1.01,gr+s+q.HL,c-.6,c-.6))^q.dia(gr,9))
    P=[]; [P.append(top.translate((48+11*i,22,0))) for i in range(3)]; [P.append(low.translate((48+11*i,9,0))) for i in range(3)]; m=M.compose(P); u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(q.O+'p_metal.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
    ld=lambda n:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(q.O+n+'.npz'))
    for k in 'mw':
        x,y=q.AX[k]; z=q.ZNK[k]-q.DW; lo=low.rotate((180,0,0)).translate((x,y,z+gr+s)); hi=top.translate((x,y,z+q.LF-gr-s)); nk=ld(k+'_neck'); hd=ld(k+'_head').translate((-q.HO[k][0],-q.HO[k][1],0)); print(k,'low holder in the neck overlap %.3f, top holder in the head %.3f, spring space %.1f mm'%((lo^nk).volume(),(hi^hd).volume(),q.LF-2*s),'| way in',[round((lo.translate((0,0,d))^nk).volume(),3) for d in(1,5,12)])
