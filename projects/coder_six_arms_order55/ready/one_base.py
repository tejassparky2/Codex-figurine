"""one_base.py [books]: base + base text + mug (+ books) as ONE piece, colours as closed bodies (minimum split, owner 2026-12-23 "See for minimum split").  Frame: base bottom = 0, base top = 14.
-> ready/p/<e|f>_<colour>.npz   e = with the books (U1, squares change spool at three heights)   f = without the books (A1, black + white; the books' place 0.8 mm deep as before)"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from shapes import COL; J='projects/coder_six_arms_order55/'
CS=M.CrossSection; mk=lambda v,f: M.Manifold(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C')))
def parts(f): q=np.load(f); return {COL[int(c)]:mk(q['v'],q['f'][q['l']==c]) for c in np.unique(q['l'])}
SINK=.4; bk={c:m.translate((0,0,-SINK)) for c,m in parts(J+'pieces/books.npz').items()}; mg={c:m.translate((0,0,.8-SINK)) for c,m in parts(J+'ready/fit/mug.npz').items()}; b0=parts(J+'ready/fit/base.npz')
U=lambda ms: M.Manifold.batch_boolean(list(ms),M.OpType.Add); H=14.
# the base as built for the man (shoe pockets, seat pad); its places for books and mug are filled again where the piece now belongs to the base
def fill(base,ob): b=ob.bounding_box(); q=ob.slice(b[2]+.05)+ob.slice(b[2]+.6); return base+M.Manifold.extrude(q.offset(.6,M.JoinType.Round,2,32),1.2).translate((0,0,-1.2))
for name,obs in (('e',(bk,mg)),('f',(mg,))):
    base=b0['black']; B={}
    for o in obs: base=fill(base,U(o.values()))
    for o in obs: base=base-U(o.values())
    add=lambda c,m: B.__setitem__(c,B[c]+m if c in B else m); add('black',base-b0['white']); add('white',b0['white'])
    for o in obs: [add(c,m) for c,m in o.items()]
    allm=U(B.values()); print(name,'one solid:',len(allm.decompose()),'piece(s)',round(allm.volume()),'mm3; colours overlap',round(sum(m.volume() for m in B.values())-allm.volume(),2))
    for c,m in B.items(): m=m.translate((0,12,H)); g=m.to_mesh(); np.savez(J+f'ready/p/{name}_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); b=m.bounding_box(); print('  ',name,c,round(m.volume()),np.round(b,1).tolist())
