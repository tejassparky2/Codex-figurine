"""hook3.py : metal spring holders v3 (1 Jan 2027, owner: "That socket of box is very hard to slide please make it easy").
Same cup with the small wire hole as hook.py v2, but: pegs are slim wedges (0.2 mm air a side at the top, 0.6 at the tip, in the socket as DRAWN), cup 8.9 mm wide (fits the car man's oval neck too),
and a small trough: both holders lie in it while the gel dries, so the head stands straight (it stood 10 degrees crooked in the groove holders)."""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2','projects/man_on_white_suv/wob2']; import numpy as np,manifold3d as mf,wob2 as q,man_low as c
M=mf.Manifold; cyl=q.cyl; s,gr,OD,BORE,HW,HH=1.2,2.0,8.9,7.4,1.1,1.15
def cap():
    b=cyl(OD,gr+s,0)-cyl(BORE,gr+1,-1)-cyl(BORE+.5,.31,-.01,BORE); return b-M.cube((6,HW,HH)).translate((2,-HW/2,gr-HH))-M.hull_points([(BORE/2-.3,t*(HW/2+.3),z) for t in(-1,1) for z in(gr-HH-.3,gr)]+[(BORE/2+.35,t*HW/2,z) for t in(-1,1) for z in(gr-HH,gr)])
Z=gr+s-.05
TOP=cap()+M.hull_points([(i*a/2,j*b/2,z) for a,b,z in((6.8,4.8,Z),(6.0,4.0,gr+s+5.4)) for i in(-1,1) for j in(-1,1)]); LOW=cap()+cyl(4.6,4.5,Z,3.9)
def npz(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(q.O+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
def trough():
    """channel 9.1 wide, 34 long; both cups (8.9) lie in it, spring free over a deeper middle; open at the top so that the gel is reached"""
    b=M.cube((15,34,8.2),False).translate((-7.5,-17,0)); ch=M.cylinder(40,4.55,4.55,64,True).rotate((90,0,0)).translate((0,0,6.2))+M.cube((9.1,40,10),True).translate((0,0,11.2)); return b-ch-M.cube((9.1,7.5,10),True).translate((0,0,6.4))
ld=lambda p:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(p))
if __name__=='__main__':
    lowup=LOW.rotate((180,0,0)).translate((0,0,gr+s)); topdn=TOP.translate((0,0,s+13.2-gr)); rows=[('him',q.O+'m_neck.npz',q.O+'m_head.npz',q.AX['m'],q.ZNK['m'],q.HO['m']),('her',q.O+'w_neck.npz',q.O+'w_head.npz',q.AX['w'],q.ZNK['w'],q.HO['w']),('car man',c.O+'neck.npz',c.O+'head.npz',c.AX,c.ZN,c.HO)]
    for n,a,b,(x,y),zn,ho in rows:
        nk,hd=ld(a),ld(b).translate((-ho[0],-ho[1],0)); z=zn-q.DW; A=lowup.translate((x,y,z)); B=topdn.translate((x,y,z))
        print(n,'| lower: overlap %.3f, all turns %.3f, way in %.3f, air %.2f'%((A^nk).volume(),max((lowup.rotate((0,0,w)).translate((x,y,z))^nk).volume() for w in range(0,90,15)),max((A.translate((0,0,d))^nk).volume() for d in(1,3,6,10)),A.translate((0,0,.3)).min_gap(nk,5)),'| upper: overlap %.3f, way in %.3f, air %.2f'%((B^hd).volume(),max((B.translate((0,0,-d))^hd).volume() for d in(1,3,6)),B.translate((0,0,-.3)).min_gap(hd,5)))
        for e in(.2,.4):                                                # socket printed e mm smaller: grow the pegs instead by e/2 a side
            k=lambda m,w,d:m.scale((1+e/w,1+e/d,1)); PL=cyl(4.6,4.5,Z,3.9).rotate((180,0,0)).translate((0,0,gr+s)); PU=(TOP-cap())^M.cube((20,20,20)).translate((-10,-10,Z+.05)); PU=PU.translate((0,0,s+13.2-gr)); print('   socket %.1f mm smaller: lower %.3f, upper %.3f mm3 in the wall'%(e,(k(PL,4.6,4.6).translate((x,y,z))^nk).volume(),(k(PU,6.8,4.8).translate((x,y,z))^hd).volume()))
    foot=cyl(13.4,.2,0)-cyl(OD-.2,1,-.4); P=[(TOP+foot).translate((-27+15*i,9,0)) for i in range(4)]+[(LOW+foot).translate((-27+15*i,-6,0)) for i in range(4)]+[trough().translate((36,0,0))]; m=M.compose(P); npz('p_hook3',m); print('pieces',len(m.decompose()),'box',np.round(m.bounding_box(),1),'g %.1f'%(m.volume()/1000*1.24))
