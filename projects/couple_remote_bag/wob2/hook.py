"""hook.py : holders for the metal 7 x 12.5 kit spring that LOCK it by its own wire (owner's sketch 31 Dec 02:56 "a hole where spring goes in then we bend the rest ... if we bent and glued spring there").
Same groove as metal2.py + a T-shaped slot in the rim: the last 5 mm of wire stick out, drop into the slot, a small turn brings them under the lip, then they are folded round the outside and get a drop of gel.
Lower peg ROUND (4.9) in the square hole of the neck: the head can be turned straight before the gel is dry (the wire fixes the angle between the two holders).  Fits the necks and heads of wob2.py unchanged."""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,wob2 as q
M=mf.Manifold; cyl=q.cyl; s,gr,win,lip=1.2,2.0,.95,2.2                       # floor, groove depth, window height, window half width
def cap():
    c=cyl(9.4,gr+s,0)-(cyl(7.7,gr+1,-1)-cyl(5.5,gr+3,-2))-(cyl(8.1,.41,-.01,7.7)-cyl(5.1,1,-.3)); ring=cyl(12,20,-5)-cyl(6.6,22,-6)
    return c-(M.cube((8,1.2,gr+1),False).translate((0,-.6,-1))^ring)-(M.cube((8,2*lip,win),False).translate((0,-lip,gr-win))^ring)      # groove mouth at z 0 (on the plate), slot on +x
a,b=q.PU[0]/2,q.PU[1]/2
TOP=cap()+(q.bx(a,b,gr+s-.05,gr+s+q.HU-1)+q.bx(a,b,gr+s+q.HU-1.01,gr+s+q.HU,a-.6,b-.6)); LOW=cap()+cyl(4.9,q.HL-1,gr+s-.05)+cyl(4.9,1.05,gr+s+q.HL-1.05,3.7)
def tube(C,r=.25,k=10):
    C=np.asarray(C,float); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.zeros_like(C); n=np.cross(T[0],[0,0,1.]); n/=np.linalg.norm(n)
    for i,t in enumerate(T): n=n-t*(n@t); n/=np.linalg.norm(n); N[i]=n
    B=np.cross(T,N); u=np.linspace(0,2*np.pi,k,endpoint=False); V=(C[:,None]+r*(np.cos(u)[None,:,None]*N[:,None]+np.sin(u)[None,:,None]*B[:,None])).reshape(-1,3); m=len(C); i=np.arange(m-1)[:,None]*k; j=np.arange(k)[None]; j2=(j+1)%k
    F=np.concatenate([np.stack([i+j,i+j2,i+k+j],-1).reshape(-1,3),np.stack([i+j2,i+k+j2,i+k+j],-1).reshape(-1,3),np.array([[0,x+1,x] for x in range(1,k-1)]),np.array([[(m-1)*k,(m-1)*k+x,(m-1)*k+x+1] for x in range(1,k-1)])]); return V,F
def tail(fold,R=3.25):                                                           # wire from the ring at angle -25 deg out through the slot (+x), fold 0 = straight out, 1 = laid round the outside
    p=[(R*math.cos(t),R*math.sin(t)) for t in np.radians(np.linspace(-60,-22,14))]
    if fold: p+=[(3.55,-.75),(4.1,-.35),(4.75,.0),(4.97,.5)]+[(4.97*math.cos(t),4.97*math.sin(t)) for t in np.radians(np.linspace(11,55,14))]
    else: p+=[(3.5,-.8),(4.1,-.45),(5.0,-.1),(6.5,.05),(8.2,.1)]
    return p
def wire(L=13.2,n=6.4,fold=(1,1),R=3.25,r=.25):
    """whole spring standing on z 0 with both tails; upper end turned so that its tail comes out on +x too"""
    lo=[(x,y,r) for x,y in tail(fold[0])][::-1]; t=np.linspace(-60,-60-360*round(n),1200); k=(t[0]-t)/360; z=r+(L-2*r)*np.interp(k,[0,.7,round(n)-.7,round(n)],[0,.03,.97,1]); C=lo+[(R*math.cos(math.radians(w)),R*math.sin(math.radians(w)),h) for w,h in zip(t,z)][1:]
    hi=[(x,-y,L-r) for x,y in tail(fold[1])]; e=math.radians(-60); g=np.linspace(-60,-300,60)[1:]; C+=[(R*math.cos(math.radians(w)),R*math.sin(math.radians(w)),L-r) for w in g]+hi[1:]
    return tube(np.array(C))
def npz(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(q.O+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
lowup=LOW.rotate((180,0,0)).translate((0,0,gr+s)); topdn=TOP.translate((0,0,s+13.2-gr))      # standing, floor of the lower groove = s
if __name__=='__main__':
    foot=cyl(13.4,.2,0)-cyl(9.2,1,-.4)-M.cube((9,4.4,2),False).translate((0,-2.2,-1))      # own thin foot: the slicer's brim ran through the slot into the groove (seen in the lines); peel it off
    m=M.compose([(TOP+foot).translate((-15+15*i,8,0)) for i in range(3)]+[(LOW+foot).translate((-15+15*i,-8,0)) for i in range(3)]); npz('p_hook',m); print('pieces',len(m.decompose()),'genus/closed',m.status())
    V,F=wire(); w=M(mf.Mesh(V.astype(np.float32),F.astype(np.uint32))); print('wire ok',w.status(),round(w.volume(),2)); w=w.translate((0,0,s)); print('wire in the lower holder %.3f, in the upper %.3f mm3'%((w^lowup).volume(),(w^topdn.rotate((0,0,0))).volume()))
    ld=lambda n:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(q.O+n+'.npz'))
    for k in 'mw':
        x,y=q.AX[k]; z=q.ZNK[k]-q.DW; nk=ld(k+'_neck'); hd=ld(k+'_head').translate((-q.HO[k][0],-q.HO[k][1],0)); A=lowup.translate((x,y,z)); B=topdn.translate((x,y,z)); w2=w.translate((x,y,z))
        print(k,'overlap: lower-neck %.3f, upper-head %.3f, wire-neck %.3f, wire-head %.3f'%((A^nk).volume(),(B^hd).volume(),(w2^nk).volume(),(w2^hd).volume()),'air wire-neck %.2f'%w2.min_gap(nk,5),'| way in',[round(((A+w2).translate((0,0,d))^nk).volume(),3) for d in(1,4,9)],'| turned 45:',round((lowup.rotate((0,0,45)).translate((x,y,z))^nk).volume(),3))
