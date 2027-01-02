"""pic_steps.py OUT : the gluing order of the family as 6 numbered pictures (green = glue), 2 Jan 2027"""
import sys,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont; from scipy.spatial import cKDTree
B='projects/family_four_bust/base/glue/'; ft=lambda n:ImageFont.truetype('arialbd.ttf',n)
C=['#E6BAA8','#17171A','#F4F4F2','#0B5D3B','#24388A','#7A3F86','#E8B923','#8C979D','#BB1D11','#1FC24A','#3A3A40']
def g(n):
    z=np.load(B+n+'.npz'); return z['v'].astype(float),z['f'].astype(int),z['l'].astype(int)
fa,mo,sm,ba,pl=[g(n) for n in ('father','mother','small','base','plaque')]; ba=(*ba[:2],ba[2]*0+10); k=pl[2]*0+10
c=pl[0][pl[1]].mean(1); nz=np.cross(pl[0][pl[1][:,1]]-pl[0][pl[1][:,0]],pl[0][pl[1][:,2]]-pl[0][pl[1][:,0]]); n_=nz/np.maximum(np.linalg.norm(nz,axis=1,keepdims=True),1e-9)
ax=np.median(n_[(n_[:,1]<-.5)],0); ax/=np.linalg.norm(ax); h=(pl[0]-pl[0].mean(0))@ax; hi=h.max(); k[h[pl[1]].max(1)>hi-.3]=2; pl=(*pl[:2],k)
way=lambda a:np.array([-np.sin(np.radians(a)),np.cos(np.radians(a)),0]); d1,d2=way(12),way(36)
def green(a,b,d):      # flat faces of a that meet b
    v,f,l=a; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); q=np.flatnonzero(n@d>.9); t=cKDTree(b[0]); cc=v[f[q]].mean(1)
    e=np.r_[b[0],b[0][b[1]].mean(1),b[0][b[1][:,[0,1]]].mean(1),b[0][b[1][:,[1,2]]].mean(1),b[0][b[1][:,[2,0]]].mean(1)]; D,_=cKDTree(e).query(cc,workers=-1); l=l.copy(); l[q[D<1.2]]=9; print('green',(l==9).sum()); return v,f,l
mg,sg=green(mo,fa,d1),green(sm,mo,d2); bot=lambda a:(a[0],a[1],np.where(a[0][a[1]][:,:,2].max(1)<15.3,9,a[2])); mv=lambda a,o:(a[0]+np.array(o,float),a[1],a[2])
def st(*G): V=np.vstack([x[0] for x in G]); n=np.cumsum([0]+[len(x[0]) for x in G]); return Q.Studio(V.astype('f4'),np.vstack([x[1]+n[i] for i,x in enumerate(G)]),np.concatenate([x[2] for x in G]),C,6)
Q.shine(.3); W,H=900,860; T=150; I=Image.new('RGB',(3*W,2*(H+T)),'white'); D=ImageDraw.Draw(I)
L=[(lambda:st(fa,mv(mo,-62*d1)),20,24,'TEST WITHOUT GLUE. All on a flat table.','Mother goes straight in from the FRONT.',[((650,850),(636,738))]),
 (lambda:st(mg),200,8,'Fits? Take her out. Gel only on the','GREEN flat face of her back.',[]),
 (lambda:st(fa,mo,mv(sm,-60*d2)),8,24,'Push her in, hold 1 minute. Then the small','boy, from the FRONT RIGHT (test first).',[((800,825),(762,700))]),
 (lambda:st(sg),205,8,'Gel only on the GREEN flat face of his','back. Push in, hold 1 minute.',[]),
 (lambda:st(ba,mv(pl,(0,-34,22))),14,34,'Gel in the long pocket of the base,','push the text plate in.',[((450,330),(450,450))]),
 (lambda:st(ba,pl,*[mv(bot(a),(0,0,48)) for a in (fa,mo,sm)]),10,4,'Gel under all bodies, put the family down','in the middle, 1 mm free left and right.',[((80,560),(80,720)),((820,560),(820,720))])]
pv=len(sys.argv)>2
for i,(s,yaw,el,a1,a2,ar) in enumerate(L):
    X,Y=i%3*W,i//3*(H+T); I.paste(s().shot(yaw,None,W-16,H-8,elev=el,margin=.05,fast=pv),(X+8,Y+T)); D.ellipse((X+14,Y+26,X+94,Y+106),fill='#E02020'); D.text((X+54,Y+66),str(i+1),font=ft(54),fill='white',anchor='mm')
    for j,t in enumerate((a1,a2)): D.text((X+108,Y+20+48*j),t,font=ft(35),fill='black')
    D.rectangle((X+3,Y+3,X+W-3,Y+H+T-4),outline='#BBBBBB',width=3)
    for p,q in ar: p,q=np.array(p,float)+[X,Y+T],np.array(q,float)+[X,Y+T]; d=(q-p)/np.linalg.norm(q-p); n=np.array([-d[1],d[0]]); D.line([tuple(p),tuple(q-d*30)],fill='#FF7A00',width=18); D.polygon([tuple(q),tuple(q-d*48+n*30),tuple(q-d*48-n*30)],fill='#FF7A00')
I.save(sys.argv[1],quality=90); print(I.size)
