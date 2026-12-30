"""new_head_look.py OUT : old and new head of her on the body (front, 35 left / right, sides, back, from below) + thickness behind the new inside faces + free lean in 8 directions"""
import sys,math; OUT=sys.argv[1]; NOPIC='nopic' in sys.argv; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import numpy as np,trimesh; from PIL import Image,ImageDraw,ImageFont; sys.argv=['x','.1']
from touch_where_lib import *; import pins as p,neck_ring as r,new_head as nh; from concurrent.futures import ThreadPoolExecutor
x,y,zt,_=seat.SEATS['w']; pl=zt+1; z=np.load(D+'w_head_n.npz'); v,f,l,nw=z['v'],z['f'],z['l'],z['new']; m=trimesh.Trimesh(v,f,process=False); c,n,a=m.triangles_center,m.face_normals,m.area_faces; sel=np.flatnonzero(nw&(a>.002)); i=np.random.default_rng(0).choice(sel,6000,p=a[sel]/a[sel].sum())
H=man('w_head_n'); pv=np.array([x,y,pl+p.BASE+p.GRIP+p.MOVE/2]); b=(B['w']+r.cutneck(N['w'],x,y,zt)+r.ring().translate((x,y,pl))).simplify(.03); h=H.simplify(.03); b.volume(); h.volume(); print('standing still: overlap',round((h^b).volume(),3),'air',round(h.min_gap(b,5),2),'mm | to him',round(h.min_gap((B['m']+HD['m']).simplify(.05),12),1),'mm')
D8={'front':(1,0,0),'back':(-1,0,0),'left':(0,-1,0),'right':(0,1,0),'front left':(.7,-.7,0),'front right':(.7,.7,0),'back left':(-.7,-.7,0),'back right':(-.7,.7,0)}
def g(q): return q[0],next((e-1 for e in range(9,24) if (h.transform((lambda R:np.c_[R,pv-R@pv])(rot(e,q[1])))^b).volume()>.05),23)
with ThreadPoolExecutor(6) as ex: print('free lean',dict(ex.map(g,D8.items())),flush=True)
o,ir,_=m.ray.intersects_location(c[i]-n[i]*.03,-n[i],multiple_hits=False); t=np.linalg.norm(o-c[i][ir],axis=1); print('wall left behind the inside faces mm: thinnest',t.min().round(2),'1 %',np.percentile(t,1).round(2),'5 %',np.percentile(t,5).round(2),'middle',np.median(t).round(1)); q=c[i][ir][t<1.2]; print('   thinner than 1.2 mm at',len(q),'of',len(t),'points', q.round(0)[:8].tolist())
if not NOPIC:
    import quick_render as Q; Q.whiten(); PAL='#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11,#8F9399'.split(','); L=lambda k:(lambda z:(z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int)))(np.load(D+k+'.npz'))
    def msh(k,c): u=k.to_mesh(); return np.asarray(u.vert_properties[:,:3]),np.asarray(u.tri_verts),np.full(len(u.tri_verts),c)
    def st(P): V=np.vstack([q[0] for q in P]); s=np.cumsum([0]+[len(q[0]) for q in P]); return Q.Studio(V.astype('f4'),np.vstack([q[1]+s[i] for i,q in enumerate(P)]),np.concatenate([q[2] for q in P]),PAL,-1)
    a=st([L('w_body_u2'),L('w_neck'),L('w_head_u1')]); e=st([L('w_body_u2'),msh(r.cutneck(N['w'],x,y,zt)+r.ring().translate((x,y,pl)),0),(v,f,l)]); bx=[-46,6,-26,24,45,120]; I=Image.new('RGB',(7*420,2*560+40),'white'); d=ImageDraw.Draw(I); ft=ImageFont.truetype('arialbd.ttf',28)
    for k,(yw,el) in enumerate(((0,3),(-35,3),(35,3),(-90,0),(90,0),(180,3),(0,-35))):
        for j,s in enumerate((a,e)): I.paste(s.shot(yw,bx,420,560,elev=el,margin=.01,fast=True),(k*420,40+j*560))
        d.text((k*420+10,4),f'yaw {yw} el {el}',font=ft,fill='black')
    I.save(OUT)
