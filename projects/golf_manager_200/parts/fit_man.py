"""fit_man.py : club, badge and buckle pushed into their places on the golf man; overlap at each step, room; writes the joint pieces for glue_area.py (m_*.npz)"""
import json,numpy as np,manifold3d as mf; J='projects/golf_manager_200/parts/'; A=J+'a/'; M=mf.Manifold; FR=json.load(open(J+'w/frames.json')); mk=lambda v,f:M(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32)))
def sv(n,m): u=m.to_mesh(); np.savez(A+n+'.npz',v=np.asarray(u.vert_properties)[:,:3],f=np.asarray(u.tri_verts).astype(int),l=np.zeros(len(u.tri_verts),int))
a=np.load(J+'w/man.npz'); man=mk(a['v'],a['f']); z=np.load(A+'pr_club.npz'); club=mk(z['v']@np.array([[1,0,0],[0,0,-1],[0,1,0]],float).T+[0,-8.7,0],z['f']); ax=np.array(FR['club']['axis']); P=[('club',club,-ax)]
for n in('badge','buckle'): z=np.load(J+'w/p_%s.npz'%n); F=FR[n]; R=np.array(F['R']); P.append((n,mk(z['v']@R+np.array(F['o'])-[0,0,FR['cut']],z['f']),R[2]))
bad=0; near=lambda b,q:man.trim_by_plane((1,0,0),b[0]-q).trim_by_plane((-1,0,0),-(b[3]+q)).trim_by_plane((0,1,0),b[1]-q).trim_by_plane((0,-1,0),-(b[4]+q)).trim_by_plane((0,0,1),b[2]-q).trim_by_plane((0,0,-1),-(b[5]+q))
for n,m,d in P:
    o=[round((m.translate(tuple(u*d))^man).volume(),3) for u in(0,.3,.8,1.5,3,5,8,12,16)]; bad+=max(o)>.02; print('%-7s out along %s overlap %s room %.2f'%(n,np.round(d,2),o,man.min_gap(m,2)),'<<<' if max(o)>.02 else ''); q=m if n!='club' else m.trim_by_plane((0,0,1),73.5); sv('m_'+n,q); sv('m_hand' if n=='club' else 'm_on_'+n,near(q.bounding_box(),4))
print('RESULT','PASS' if not bad else 'FAIL')
