"""free_steps.py : owner 30 Dec "The head wobbles very little compared to prototype" -> where her hair touches the body, how to find it with a paper strip, which way to bend -> renders/More-wobble.jpg"""
import sys, runpy, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat, pics, trimesh, touch_where_lib as T
from PIL import Image
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,card,tag,F,cyl=[g[k] for k in ('M','coil','arrow','card','tag','F','cyl')]
import quick_render as Q
pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#7DB8E8','#4C4C50','#FF1F1F','#18B050','#FFE27A']; X,Y,zt,_=seat.SEATS['w']; w,h=1000,1050
lab=lambda P,l:(P[0],P[1],np.full(len(P[2]),l)); red=lambda *a,**k:lab(arrow(*a,**k),7)
def shot(P,box,yaw=0,elev=10):
    V,Fc,L,n=[],[],[],0
    for v,f,l in P: V.append(v); Fc.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(Fc),np.concatenate(L),pal,-1).shot(yaw,box,w,h-170,elev=elev,margin=.02,fast=True)
body,neck,head=[pics.L('w_'+n) for n in ('body','neck','head')]
hit=mf.Manifold.batch_boolean([T.put('w',a,ax)^T.B['w'] for a in (10,11) for ax in (T.DIR['back'],T.DIR['viewer left'],T.DIR['viewer right'])],mf.OpType.Add); big=[q for q in hit.decompose() if q.volume()>.05]; print('places',[[round((q.bounding_box()[j]+q.bounding_box()[j+3])/2) for j in range(3)] for q in big],[round(q.volume(),1) for q in big])
from scipy.spatial import cKDTree
u=hit.refine_to_length(.6).to_mesh(); hv=np.asarray(u.vert_properties)[:,:3]; bl=body[2].copy(); cc=body[0][body[1]].mean(1); bl[cKDTree(hv).query(cc)[0]<.45]=9; bodyr=(body[0],body[1],bl)      # the skin of the body the hair can hit, in red
a,da=card(shot([bodyr,neck],[X-22,X+22,Y-14,Y+18,40,88],180,14),1,'Her hair can touch her back\nHERE (seen from behind)',w,h); tag(da,500,1005,'Yellow = touches first. Head not drawn',36)
def turned(R,pv,P): return ((P[0]-pv)@R.T+pv,P[1],P[2])
strip=M(mf.Manifold.cube((9,.5,34)).translate((X-4.5,-.25,-34)).rotate((-16,0,0)).translate((0,Y+8.5,62)),9)
b,db=card(shot([body,neck,head],[X-24,X+24,Y-16,Y+20,24,100],150,-8),2,'Slide a paper strip in from below:\nleft, middle, right',w,h); db.polygon([(425,694),(525,694),(545,930),(440,930)],fill='#FFE27A',outline='#8a7420'); db.line((620,900,620,760),fill='#E02020',width=20); db.polygon([(620,700),(585,765),(655,765)],fill='#E02020'); tag(db,500,1005,'Where it sticks, the head touches',36)
pv=np.array([X,Y,zt+10]); R=trimesh.transformations.rotation_matrix(math.radians(9),(1,0,0))[:3,:3]; hd=turned(R,pv,head); zz=head[0][:,2].max()
c,dc=card(shot([body,neck,hd,red((X,Y+34,zz-14),(0,-1,0),18,1.6)],[X-30,X+30,Y-34,Y+36,40,zz+5],90,4),3,'Push the head AWAY from there,\npast the middle. Let go. Repeat',w,h); tag(dc,500,1005,'Touching behind = push to the front',36)
d,dd=card(shot([body,neck,head],[X-30,X+30,Y-24,Y+24,40,zz+5],0,4),4,'Paper passes everywhere?\nNow flick the head again',w,h); tag(dd,500,1005,'Face straight, same gap all round',36)
o=Image.new('RGB',(2020,2*h+20),'white'); [o.paste(q,((n%2)*1020,(n//2)*(h+20))) for n,q in enumerate((a,b,c,d))]; o.save('projects/couple_remote_bag/renders/More-wobble.jpg',quality=92); print(o.size)
