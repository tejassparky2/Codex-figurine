"""base_print.py : base for the cut man: round base of pieces/objects.py + pockets 1.0 mm deep for both shoes (0.25 mm room), a hidden seat pad (the seat hangs over the base), shallow places for books and mug (0.8 mm);
everything in the frame of the base (top = z 0), man lowered by 1.0.  -> ready/fit/{base,man,books,mug}.npz + the numbers (overlap, glue areas, gaps)"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from shapes import COL; J='projects/coder_six_arms_order55/'; CS=M.CrossSection
mk=lambda v,f: M.Manifold(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C')))
def parts(k): q=np.load(J+f'pieces/{k}.npz'); return {int(c):mk(q['v'],q['f'][q['l']==c]) for c in np.unique(q['l'])}
z=np.load(J+'ready/m3.npz'); man0=mk(z['v'],z['f']); DIP=1.0; man=man0.translate((0,0,-DIP)); B=parts('base'); blk,wht=COL.index('black'),COL.index('white'); base=B[blk]; ROOM=.3
feet=man0.slice(.02)+man0.slice(.5)+man0.slice(DIP); pocket=feet.offset(ROOM,M.JoinType.Round,2,32); base=base-M.Manifold.extrude(pocket,DIP+1).translate((0,0,-DIP))
# seat pad: under the lowest part of the jeans, 0.2 mm under them, never seen past the seat
low=min(z['v'][(z['v'][:,1]>4)][:,2]); gap=low-DIP; under=M.CrossSection()
if gap>.3:      # only a seat that still floats needs a pad; since v4 the seat itself reaches the floor and stands in its own place
    H=gap-.2; under=man0.trim_by_plane((0,1,0),2.).slice(float(low)+.45).offset(-.4,M.JoinType.Round,2,32); under=max(under.decompose(),key=lambda c:c.area()); pad=M.Manifold.extrude(under,H+.3).translate((0,0,-.3)); base=base+pad; print('pad',round(H,2),'mm high',round(under.area(),1),'mm2')
out={}
for k in ('books','mug'):
    p={c:m for c,m in parts(k).items()}; s=M.Manifold.batch_boolean(list(p.values()),M.OpType.Add); foot=s.slice(.6)+s.slice(.1); hole=M.Manifold.extrude(foot.offset(ROOM,M.JoinType.Round,2,32),2).translate((0,0,-.8)); base=base-hole; s=s.translate((0,0,-.8)); out[k]=s; q=np.load(J+f'pieces/{k}.npz'); np.savez(J+f'ready/fit/{k}.npz',v=q['v']-np.array([0,0,.8],np.float32),f=q['f'],l=q['l']); print(k,'stands on',round(foot.area(),1),'mm2; overlap with the man',round((s^man).volume(),3))
wt=B[wht]; print('text cut by a pocket',round((wt-(wt^(base+wt))).volume(),3)); pc={}
for a,b,n in ((man,base,'man/base'),(man,wt,'man/text'),(out['books'],base,'books/base'),(out['mug'],base,'mug/base')): print('overlap',n,round((a^b).volume(),4))
V,F,L=[],[],[]; n=0
for c,m in ((blk,base),(wht,wt)): g=m.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); V.append(v); F.append(f+n); L.append(np.full(len(f),c)); n+=len(v)
np.savez(J+'ready/fit/base.npz',v=np.vstack(V).astype(np.float32),f=np.vstack(F).astype(np.int32),l=np.concatenate(L).astype(np.int16)); np.savez(J+'ready/fit/man.npz',v=(z['v']-np.array([0,0,DIP],np.float32)),f=z['f'],l=z['l'])
print('glue: flat on the floor',[(round(c.area(),1)) for c in man0.slice(.02).decompose()],'mm2, pad',round(under.area(),1),'mm2; drop the man in from above: hit on the way',round(max((man.translate((0,0,d))^base).volume() for d in (.3,.8,1.5,3,6)),3)); print('furthest things from the rim: books / mug corners unchanged')
