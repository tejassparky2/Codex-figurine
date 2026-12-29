"""lean_where.py : quick lean test of HER head only (8 ways, 8 and 10 deg) and WHERE it touches first (box in rest position)"""
import sys, math, numpy as np, manifold3d as mf; sys.path[:0]=['projects/couple_remote_bag/heads']; import seat
from concurrent.futures import ThreadPoolExecutor
D='projects/couple_remote_bag/heads/w/'
def man(p): z=np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
B=(man(D+'w_body.npz')+man(D+'w_neck.npz')).simplify(.03); h=man(D+(sys.argv[1] if len(sys.argv)>1 else 'w_head.npz')).simplify(.03); x,y,zt=seat.SEATS['w'][:3]; pv=np.array([x,y,zt+seat.FREE/2]); h0=h.translate([-q for q in pv]); B.volume(); h0.volume()
def t(j):
    n,ax,a=j; u=np.array(ax,float); u/=np.linalg.norm(u); K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]]); r=math.radians(a); R=np.eye(3)+math.sin(r)*K+(1-math.cos(r))*K@K; i=h0.transform(np.c_[R,pv])^B; V=i.volume()
    if V<=.02: return f'{n} {a}: free'
    q=i.bounding_box(); return f'{n} {a}: {V:.2f} mm3 in x {q[0]:.0f}..{q[3]:.0f} y {q[1]:.0f}..{q[4]:.0f} z {q[2]:.0f}..{q[5]:.0f}'
W=dict(front=(1,0,0),back=(-1,0,0),left=(0,-1,0),right=(0,1,0),fl=(.7,-.7,0),fr=(.7,.7,0),bl=(-.7,-.7,0),br=(-.7,.7,0))
with ThreadPoolExecutor(6) as E: print('\n'.join(E.map(t,[(n,a,g) for n,a in W.items() for g in (8,10)])))
