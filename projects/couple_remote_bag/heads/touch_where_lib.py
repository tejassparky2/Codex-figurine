"""touch_where.py : owner 30 Dec "The head wobbles very little compared to prototype" -> how far can each head really swing, when the spring stands straight and when it stands 1-2 mm beside the middle / leans like in his photo; and what does it hit first?"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat,trimesh
D='projects/couple_remote_bag/heads/w/'; man=lambda p:(lambda z:mf.Manifold(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))).simplify(.04))(np.load(D+p+'.npz')); rot=lambda a,ax:trimesh.transformations.rotation_matrix(math.radians(a),ax)[:3,:3]
B={'w':man('w_body_u2'),'m':man('m_body')}; N={k:man(k+'_neck') for k in 'wm'}; HD={k:man(k+'_head_u1') for k in 'wm'}
DIR={'front':(1,0,0),'back':(-1,0,0),'viewer left':(0,-1,0),'viewer right':(0,1,0)}
def put(k,a,ax,off=(0,0,0),lean=0.,down=.7):          # spring middle = pivot; off = spring head beside the middle; lean = rest lean to the viewer's left
    x,y,zt,_=seat.SEATS[k]; pv=np.array([x,y,zt+seat.FREE/2]); R=rot(a,ax)@rot(-lean,(0,1,0)); T=np.eye(4)[:3]; T[:,:3]=R; T[:,3]=pv-R@pv+np.array(off)-[0,0,down]; return HD[k].transform(T)
