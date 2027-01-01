"""spring3.py sim|plate : printed springs v3: the ends are WEDGES (1 Jan 2027: the 4.8 mm end did not go into the 5.04 mm hole by hand).
Small end 4.1 at the tip -> 4.95 at the folds, big end 6.3 x 4.3 -> 7.15 x 5.15: it starts in any hole from 4.4 mm and stops snug wherever the hole really is, no rocking.  Folds and lengths as tested before.  Edge at the plate cut by 0.4 mm."""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/wob2','projects/man_on_white_suv/wob2']; import numpy as np,manifold3d as mf,wob2 as q,man_low as c
M=mf.Manifold; CS=mf.CrossSection; LF,HL,HU=q.LF,q.HL,q.HU; G=.15                                          # G: the folds start this far from the end block
def wedge(y0,y1,a0,a1,t0,t1,cut,foot=.4):
    """block from y0 (folds side: width a1, height t1) to y1 (tip: a0, t0), flat on the plate; long edges cut by `cut`, the two at the plate by at least `foot`"""
    P=[]
    for y,a,t in((y0,a1,t1),(y1,a0,t0)):
        h=a/2; k=max(cut,foot); P+=[(s*(h-k),y,0) for s in(-1,1)]+[(s*h,y,k) for s in(-1,1)]+[(s*h,y,t-cut) for s in(-1,1)]+[(s*(h-cut),y,t) for s in(-1,1)]
    return M.hull_points(P)
def spring(a,b,T,n=9):
    zig=q.spring(a,b,T)[0]^M.cube((30,LF+2*G,30),True).translate((0,LF/2,0)); return zig+wedge(-G+.01,-HL,4.1,4.95,4.1,4.95,.8)+wedge(LF+G-.01,LF+HU,6.3,7.15,4.3,5.15,.6)
def holes(w,e=0.):
    """the real holes: w 'm' = his neck + head hole; e = how much smaller (mm, whole width) they printed"""
    a,b=q.PL[0]/2+q.C-e/2,q.PL[1]/2+q.C-e/2; A,B=q.PU[0]/2+q.C-e/2,q.PU[1]/2+q.C-e/2; o=.28-e*.3
    low=q.bx(a,b,-HL-.3,.1)^M.cube(((q.PL[0]+2*q.C-.8)*2**.5-e,)*2+(HL+2,),True).rotate((0,0,45)).translate((0,0,-HL/2)); return low+q.bx(a,b,-.4,.01,a+.4,b+.4),q.bx(A,B,0,HU+.3)
def number(n): SEG={'1':[((0,-2.),(0,2.)),((0,2.),(-1.1,1.1))],'2':[((-1.2,1.9),(1.2,1.9)),((1.2,1.9),(1.2,0)),((1.2,0),(-1.2,0)),((-1.2,0),(-1.2,-1.9)),((-1.2,-1.9),(1.2,-1.9))],'3':[((-1.2,1.9),(1.2,1.9)),((1.2,1.9),(1.2,-1.9)),((1.2,0),(-1.,0)),((1.2,-1.9),(-1.2,-1.9))]}[n]; k=CS.circle(.42); return CS.batch_boolean([CS.batch_hull([k.translate(p),k.translate(r)]) for p,r in SEG],mf.OpType.Add)
SETS=dict(couple=q.SPR,car=c.SPR)
def enter(which,e):
    """how deep an end goes into its hole (pushed in .1 mm steps, free to shift front-back) before it touches"""
    m=spring(*q.SPR['2']); low,big=holes('m',e); L=HL if which=='small' else HU; blk=m.rotate((90,0,0)).translate((0,2.47,0)) if which=='small' else m.rotate((-90,0,0)).translate((0,-2.57,LF)); hole=low if which=='small' else big.mirror((0,0,1)); ring=M.cube((16,16,L+.4)).translate((-8,-8,-L-.4))-hole; best=0.
    for d in np.arange(.1,L+.01,.1):
        if min((blk.translate((0,dy,L-d))^ring).volume() for dy in np.arange(-.5,.51,.1))>2e-3: break
        best=float(d)
    return round(best,1)
if __name__=='__main__' and sys.argv[1]=='sim':
    m=spring(*q.SPR['2']); print('pieces',len(m.decompose()),'box',np.round(m.bounding_box(),2),'g',round(m.volume()/1000*1.24,2))
    for e in(0.,.1,.2,.3,.4,.5): print('hole printed %.1f mm smaller: small end %.1f of 5 mm deep, big end %.1f of 6'%(e,enter('small',e),enter('big',e)))
if __name__=='__main__' and sys.argv[1]=='plate':
    pad=M.cylinder(.2,4.,4.,64); out={}
    for s,S in SETS.items():
        g=[]; names=('1','2','3')*(2 if s=='couple' else 1)
        for i,n in enumerate(names):
            m=spring(*S[n]); dig=number(n).translate((0,.35 if s=='car' else 0))
            if s=='car': dig=dig+CS.square((3.6,.84),True).translate((0,-2.25))
            m=m-M.extrude(dig,2).translate((0,LF+HU/2+.2,4.15)); m=m+pad.translate((0,-HL-3.5,0))+pad.translate((0,LF+HU+3.5,0)); g.append(m.translate((12.5*i-31.25,-10 if s=='couple' else -10-44,0)))
        a=M.compose(g); u=a.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(q.O+'s3_'+s+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int)); out[s]=a; print(s,len(a.decompose()),'springs, box',np.round(a.bounding_box(),1),'foot mm2 each',round(a.slice(.1).area()/len(names)),'g',round(a.volume()/1000*1.24,1))
    print('gap between the sets',round(out['couple'].min_gap(out['car'],30),1))
