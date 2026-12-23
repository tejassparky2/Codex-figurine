"""plates.py : closed bodies per colour, laid out on the plates (0,0 = plate middle) -> ready/p/<plate>_<colour>.npz
a = base + text strip + mug (black, white) | b = console + screen (black, white, red -> dark green, bright blue -> yellow, one pause at 4.0 mm) | c = bag + tile (red, yellow, white, dark green) | d = books for the U1, lying on their backs (royal blue, black, white, pink; three stops in the last layers: red, dark green, yellow in)"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from shapes import *; from text import text
J='projects/coder_six_arms_order55/'; O=J+'ready/p/'; mk=lambda v,f: M.Manifold(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C')))
def parts(f): q=np.load(f); return {COL[int(c)]:mk(q['v'],q['f'][q['l']==c]) for c in np.unique(q['l'])}
def save(plate,B):
    for c,m in B.items(): g=m.to_mesh(); np.savez(O+f'{plate}_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); b=m.bounding_box(); print(plate,c,round(m.volume()),'mm3',np.round(b,1).tolist())
def add(B,c,m): B[c]=B[c]+m if c in B else m
# a: base with a curved place for the strip
BR,CY,HH,TH=71.,-12.,14.,1.2; q=parts(J+'ready/fit/base.npz'); base=q['black']+q['white']; out=rr(-48.5,1.5,48.5,12.5,2.); RN=BR-TH/2
rec=M.Manifold.extrude(out.offset(.15,M.JoinType.Round,2,32),3.).refine_to_length(.8).warp_batch(lambda p: np.c_[(BR-TH-.1+p[:,2])*np.cos(-np.pi/2+p[:,0]/RN),CY+(BR-TH-.1+p[:,2])*np.sin(-np.pi/2+p[:,0]/RN),p[:,1]-HH]); base=base-rec; print('base',base.status(),'pieces',len(base.decompose()))
t=CS(); x=0
for i,w in enumerate(('Code','Play','Learn','Snack')):
    k,wd=text(w,'seguibl.ttf',5.4,.25); t=t+k.translate((x,0)); x+=wd
    if i<3: t=t+circ(x+4.2,2.4,.95); x+=8.4
s=90/x if x>90 else 1; t=t.scale((s,s)).translate((-x*s/2,7.0))+cap(-25,25,3.1,1.1); st=M.Manifold.extrude(out,TH); ink=M.Manifold.extrude(t,1).translate((0,0,TH-.6)); A={}; sh=(0,-12,HH); mv=lambda m: m.translate((0,14,0))
add(A,'black',mv(base.translate((0,0,HH)))); add(A,'black',(st-ink).translate((-20,-87,0))); add(A,'white',(st^ink).translate((-20,-87,0))); mg=parts(J+'pieces/mug.npz')
# the handle's ring started 1.5 mm out in the air: a 45 degree root under it (nothing hangs, and it is stronger)
root=M.Manifold.extrude(CS([[(57.,1.),(57.9,1.),(63.0,6.1),(62.,6.5),(57.,6.5)]]),2.4).transform(np.array([[1,0,0,0],[0,0,1,-31.2],[0,1,0,0]],float)); root=root if root.volume()>0 else root.scale((1,-1,1)); cup=mg['white']+mg['black']; mg['white']=mg['white']+root; print('mug pieces',[round(q.volume(),3) for q in mg['white'].decompose()],'text cut',round((mg['white']^mg['black']).volume(),3))
v_,f_,l_=[],[],[]; n_=0
for c,m in mg.items(): g=m.to_mesh(); w=np.asarray(g.vert_properties)[:,:3]; t_=np.asarray(g.tri_verts); v_.append(w-[0,0,.8]); f_.append(t_+n_); l_.append(np.full(len(t_),COL.index(c))); n_+=len(w)
np.savez(J+'ready/fit/mug.npz',v=np.vstack(v_).astype(np.float32),f=np.vstack(f_),l=np.concatenate(l_))
for c,m in mg.items(): add(A,c,m.translate((-48.5+57,30-69,0)))
save('a',A)
bend=lambda m: m.refine_to_length(.6).warp_batch(lambda p: np.c_[(BR-TH-.1+p[:,2])*np.cos(-np.pi/2+p[:,0]/RN),CY+(BR-TH-.1+p[:,2])*np.sin(-np.pi/2+p[:,0]/RN),p[:,1]-HH])
q0=parts(J+'ready/fit/base.npz')
for c,m in {'black':base+bend(st-ink),'white':bend(st^ink)}.items(): g=m.to_mesh(); np.savez(O+f'scene_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32))
B={}; T={}
for c,m in parts(O+'console.npz').items(): add(B,c,m.translate((-20,0,0)))
for c,m in parts(O+'tablet.npz').items(): add(B,c,m.translate((18,0,0)))
save('b',B); C={}
for c,m in parts(O+'bag.npz').items(): add(C,c,m.translate((-18,0,0)))
for c,m in parts(O+'tile.npz').items(): add(C,c,m.translate((16,0,0)))
save('c',C)
# g: the three hand pieces that must be glued, on one plate: black, white, red, bright blue; ONE stop at 4.4 mm (black -> dark green, bright blue -> yellow; layer 4.2 has no blue, white or red is in the hotend)
G={}
for k,x in (('console',-32),('tablet',2),('bag',32)):
    for c,m in parts(O+k+'.npz').items(): add(G,c,m.translate((x,0,0)))
save('g',G)
# d: books, spines up; the little squares stand 0.48 mm proud on white
bk=parts(J+'pieces/books.npz'); R=np.array([[1,0,0,45.85],[0,0,1,-12.5],[0,-1,0,-25.2]],float); D={}; sq=('yellow','green','pink','red'); top=13.8; LIFT={'pink':0.,'red':0.,'green':.16,'yellow':.32}      # one spool changes per layer: 13.96 blue -> red, 14.12 black -> green, 14.28 white -> yellow
for c,m in bk.items():
    w=m.transform(R)
    if c in sq:
        f=w.slice(top-.1); up=LIFT[c]; add(D,'white',w); add(D,c,M.Manifold.extrude(f,.48).translate((0,0,top+up)))
        if up: add(D,'white',M.Manifold.extrude(f,up).translate((0,0,top)))
    else: add(D,c,w)
save('d',D)
