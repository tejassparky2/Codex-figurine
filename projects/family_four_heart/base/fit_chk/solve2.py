import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk')
import io,contextlib
src=open('projects/family_four_heart/base/fit_chk/solve_base.py').read().split("best=None")[0]; exec(src)
from top import cut
x0=np.load('projects/family_four_heart/base/fit_chk/base_pose.npy')
A=np.load(R+'base/assembled.npz'); S=cut(A['bv'],A['bf'],14.5); mid=S.mean(1); ins=(np.abs(mid[:,0])<57)&(np.abs(mid[:,1])<36); PK=S[ins]      # pocket outline
# pocket edge seen in the photo (upper rim), base right side
edge=np.array([(675,1062),(690,1047),(710,1025),(730,1005),(745,992),(760,975),(768,967)],float)
PT=np.concatenate([np.c_[a[None]+(b-a)[None]*np.linspace(0,1,8)[:,None],np.full(8,15.)] for a,b in PK if a[0]>29 and a[1]>-7])
side=[(1010,870),(1060,905),(1110,940),(1150,968)]
def res2(x):
    r=[((proj(x,P3)-P2)*np.array([.3,.3,.7,2])[:,None]).ravel()]; h=proj(x,H); d,_=cKDTree(c).query(h); r.append(d*.12)
    d,_=cKDTree(proj(x,PT)).query(edge); r.append(d*1.0)
    for (a,b),q in lines:
        P,B=proj(x,np.array([a,b],float)); u=(B-P)/np.linalg.norm(B-P); r.append([.7*((p[0]-P[0])*u[1]-(p[1]-P[1])*u[0]) for p in q])
    P,B=proj(x,np.array([[59.5,30,15],[59.5,-24,15]],float)); u=(B-P)/np.linalg.norm(B-P); r.append([.5*((p[0]-P[0])*u[1]-(p[1]-P[1])*u[0]) for p in side])
    return np.concatenate(r)
s=least_squares(res2,x0,x_scale=np.r_[.1,.1,.1,10,10,20,200],loss='soft_l1',max_nfev=400); x=s.x; print(s.cost,x.round(3),'pts',(proj(x,P3)-P2).round(1).tolist()); np.save('projects/family_four_heart/base/fit_chk/base_pose2.npy',x)
from PIL import ImageDraw
o=Image.fromarray(np.clip(im.astype(float)*2.2,0,255).astype('uint8')); d=ImageDraw.Draw(o)
def seg(S,z,col,w=2):
    for a,b in S: p=proj(x,np.array([[a[0],a[1],z],[b[0],b[1],z]],float)); d.line([tuple(p[0]),tuple(p[1])],fill=col,width=w)
seg(PK,15,'#00ff00',3)
off=A['fig_off']
for n,p,col in(('mom','ready/w9_mom/mom.npz','#ffd000'),('girl','ready/parts6/girl_uw.npz','#ff00ff')):
    z=np.load(R+p); seg(cut(z['v']+off,z['f'],14+1.0),14.5,col,2)
o.crop((0,750,1300,1500)).save('projects/family_four_heart/base/fit_chk/base_ov2.jpg')
