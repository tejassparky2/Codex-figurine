"""ease_golf.py : 0.30 mm air a side (was 0.15) for the golf pieces still to print that are pushed in by hand (owner 2 Jan 2027): grip of the club inside the hand, legs of the basket handle.  -> parts/a/pr_club_e.npz, pr_handle_e.npz"""
import json,numpy as np,manifold3d as mf; J='projects/golf_manager_200/parts/'; A=J+'a/'; M=mf.Manifold; E=.15; pl=json.load(open(A+'place.json')); T=pl['top']-pl['deep']; U=np.array([[1,0,0],[0,0,-1],[0,1,0]],float)
mk=lambda v,f:M(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32))); big=lambda y0,y1:M.cube((200,y1-y0,60)).translate((-100,y0,-10))
def thin(m,y0,y1,S):
    p=m^big(y0,y1); q=p
    for s in S: q=q^m.translate(s)
    return (m-big(y0,y1))+q
z=np.load(A+'pr_club.npz'); g={k:mk(z['v'],z['f'][z['l']==k]) for k in(7,1)}; g[1]=thin(g[1],69.9,90.,[(E,0,0),(-E,0,0),(0,0,-E),(0,-E,0)]); V,F,L,n=[],[],[],0
for k in(7,1): u=g[k].to_mesh(); V.append(np.asarray(u.vert_properties)[:,:3]); F.append(np.asarray(u.tri_verts).astype(int)+n); L.append(np.full(len(F[-1]),k)); n+=len(V[-1])
np.savez(A+'pr_club_e.npz',v=np.vstack(V).astype(float),f=np.vstack(F),l=np.concatenate(L))
h=np.load(A+'pr_handle.npz'); H=thin(mk(h['v'],h['f']),-9.,-.2,[(E,0,0),(-E,0,0),(0,E,0),(0,0,-2*E)]); u=H.to_mesh(); np.savez(A+'pr_handle_e.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(int),l=np.zeros(len(u.tri_verts),int)); print('pieces',len(g[1].decompose()),len(H.decompose()))
mn=pl['man']; bx,by=pl['basket']; q=3.6; tr=lambda m,o:m.transform(np.c_[U,np.array(o,float)]); W=np.load(J+'w/man.npz'); man=mk(W['v']+np.array([*mn,T]),W['f']); B=np.load(A+'pr_basket.npz'); bas=mk(B['v'],B['f']).translate((bx,by,T))
club=tr(g[1],(mn[0],mn[1]-8.7,T)); hand=tr(H,(bx,by+q/2-E,T+19.4)); print('grip in the hand: overlap %.3f, air %.2f'%((club^man).volume(),(club^M.cube((60,60,14)).translate((mn[0],mn[1]-40,T+71))).min_gap(man,3))); legs=hand.trim_by_plane((0,0,-1),-(T+19.4-.5)); print('legs in the basket: overlap %.3f, air %.2f'%((hand^bas).volume(),legs.min_gap(bas,3)))
