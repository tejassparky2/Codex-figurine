"""touch_where.py : owner 30 Dec "The head wobbles very little compared to prototype" -> how far can each head really swing, when the spring stands straight and when it stands 1-2 mm beside the middle / leans like in his photo; and what does it hit first?"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat,trimesh
D='projects/couple_remote_bag/heads/w/'; man=lambda p:(lambda z:mf.Manifold(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))).simplify(.04))(np.load(D+p+'.npz')); rot=lambda a,ax:trimesh.transformations.rotation_matrix(math.radians(a),ax)[:3,:3]
B={'w':man('w_body_u2'),'m':man('m_body')}; N={k:man(k+'_neck') for k in 'wm'}; HD={k:man(k+'_head_u1') for k in 'wm'}
DIR={'front':(1,0,0),'back':(-1,0,0),'viewer left':(0,-1,0),'viewer right':(0,1,0)}
def put(k,a,ax,off=(0,0,0),lean=0.,down=.7):          # spring middle = pivot; off = spring head beside the middle; lean = rest lean to the viewer's left
    x,y,zt,_=seat.SEATS[k]; pv=np.array([x,y,zt+seat.FREE/2]); R=rot(a,ax)@rot(-lean,(0,1,0)); T=np.eye(4)[:3]; T[:,:3]=R; T[:,3]=pv-R@pv+np.array(off)-[0,0,down]; return HD[k].transform(T)
for k,n in (('w','HER'),('m','HIM')):
    x,y,zt,_=seat.SEATS[k]
    for name,off,lean in (('spring straight',(0,0,0),0),('1 mm to the left',(-1,0,0),0),('as in the photo: 1.9 mm left, 13 deg',(-1.9,0,0),13),('half as bad: 1 mm, 6 deg',(-1,0,0),6)):
        out=[]
        for d,ax in DIR.items():
            hit=None
            for a in range(0,17):
                h=put(k,a,ax,off,lean); q=(h^N[k]).volume(); r=(h^B[k]).volume()
                if q>.05 or r>.05: hit=(a,'neck' if q>r else 'body'); break
            out.append(f"{d} {hit[0] if hit else '16+'} deg"+(f" ({hit[1]})" if hit else ''))
        print(n,'|',name,'|',', '.join(out),flush=True)
# room round the neck at rest
for k,n in (('w','HER'),('m','HIM')):
    x,y,zt,sink=seat.SEATS[k]; h=put(k,0,(1,0,0)); print(n,'height -> hole width in the head | neck width',[(int(z),round(2*math.sqrt(max((mf.CrossSection.circle(12,96)-h.slice(z).translate((-x,-y))).area(),0)/math.pi),1),round(2*math.sqrt(N[k].slice(z).area()/math.pi),1)) for z in range(int(zt-4),int(zt+seat.FREE)-1,2)],'rim of the neck at',zt+sink)
