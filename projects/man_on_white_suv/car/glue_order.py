"""glue_order.py : the real parts pulled apart with the number of the gluing step on each -> renders/Car-glue-order.jpg;  same order as the simulation (assembly_sim.py)."""
import sys,json,colorsys,numpy as np,manifold3d as mf,os,glob; sys.path.insert(0,'scripts'); import npz_store,quick_render as Q; from PIL import Image,ImageDraw,ImageFont
import trimesh
J='projects/man_on_white_suv/'; W=J+'car/w/'; PAL=['#F4F4F2','#141416','#A3AAB0','#F28A1E','#C8241C','#E6BAA8','#14408C','#D9AE1E']; lo=np.load(J+'car/sim/lo.npz'); SJ=json.load(open(J+'seat_man9.json')); P=[]      # (v,f,l,step)
def crisp(v,f,l,ang=.85):
    t=v[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); k=a>1e-9; f,l=f[k],l[k]; t=v[f]; return t.reshape(-1,3),np.arange(3*len(f)).reshape(-1,3),l
def ld(n): z=np.load(W+n+'.npz'); return z['v'],z['f'].astype(np.int64)
def split(n): v,f=ld(n); return [(np.asarray(p.vertices),np.asarray(p.faces)) for p in trimesh.Trimesh(v,f,process=False).split(only_watertight=False)]
def add(v,f,c,d,step): P.append((v+np.array(d,float),f,np.full(len(f),c) if np.isscalar(c) else c,step))
for k,dy in (('front',-34),('rear',34)):
    for p in sorted(glob.glob(W+f'h_{k}_*.npz')): z=np.load(p); u=mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))).trim_by_plane((0,0,1),float(lo[k])).to_mesh(); add(np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(np.int64),int(p[-5]),(0,dy,0),1)
add(*ld('u_floor'),1,(0,0,-52),2)
for q in split('i_glass_side'): add(*q,1,(np.sign(q[0][:,0].mean())*62,0,14),3)
for q in split('u_rail'): add(*q,1,(0,0,34),4)
add(*ld('i_glass_rear'),1,(0,74,26),5); add(*ld('i_lamps'),4,(0,84,4),5); add(*ld('i_bar'),2,(0,100,-2),5); add(*ld('i_emblem'),2,(0,112,6),5); add(*ld('u_apron'),1,(0,82,-8),6)
for c in (0,1,2):
    for q in split(f'm_{c}'): add(*q,c,(np.sign(q[0][:,0].mean())*46,-62,30),7)
for n,c in (('w_1',1),('w_2',2)):
    for q in split(n): m=q[0].mean(0); add(*q,c,(np.sign(m[0])*66,-34 if m[1]<130 else 34,-22),8)
m=np.load(J+'ready/man/a0.npz'); add(m['v']+[0,SJ['ty'],SJ['tz']],m['f'].astype(np.int64),np.array([5,1,0,6,7])[m['l']],(0,-92,56),9)
b=np.load(J+'base/pill156/assembled.npz'); add(b['bv']-b['fig_off'],b['bf'].astype(np.int64),np.where(b['bl']==0,1,0),(0,0,-118),10)
def studio(P,pal):
    V,F,L,n=[],[],[],0
    for v,f,l,s in P: v,f,l=crisp(v,f,l) if len(f)<400000 else (v,f,l); V.append(v); F.append(f+n); L.append(l); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(F),np.concatenate(L),pal,-1)
Q.whiten(); col=['#%02X%02X%02X'%tuple(int(255*x) for x in colorsys.hsv_to_rgb(i/10,1,1)) for i in range(10)]; S=studio(P,PAL); I=studio([(v,f,np.full(len(f),s-1),s) for v,f,l,s in P],col); w,h=1900,1350; F=lambda s:ImageFont.truetype('arialbd.ttf',s); out=[]
for yaw in (-40,-140):
    im=S.shot(yaw,None,w,h,elev=16,margin=.03); g=np.asarray(I.shot(yaw,None,w,h,elev=16,margin=.03,fast=True).convert('RGB')).astype(int); sat=(g.max(2)-g.min(2))>.75*np.maximum(g.max(2),1); hue=np.zeros(g.shape[:2]); mx,mn=g.max(2),g.min(2); r_,g_,b_=[g[:,:,i] for i in range(3)]; df=np.maximum(mx-mn,1); hue=np.where(mx==r_,((g_-b_)/df)%6,np.where(mx==g_,(b_-r_)/df+2,(r_-g_)/df+4))/6*10; d=ImageDraw.Draw(im); done=[]
    from scipy import ndimage as ndi
    for s in ([q for q in range(10) if q!=6] if yaw<-90 else range(10)):
        k=sat&(mx>40)&(np.abs((hue-s+5)%10-5)<.32); k=ndi.binary_opening(k,iterations=2); lab,n=ndi.label(k)
        if not n: continue
        ar=ndi.sum(k,lab,range(1,n+1)); 
        for j in np.argsort(-ar)[:(2 if s in(0,2,3,6) else 4 if s==7 else 3 if s==4 else 1)]:
            if ar[j]<120: continue
            e=ndi.distance_transform_edt(lab==j+1); y,x=np.unravel_index(e.argmax(),e.shape)
            if s==8: y+=0
            if any((x-a)**2+(y-c)**2<62**2 for a,c in done): continue
            done.append((x,y)); d.ellipse((x-30,y-30,x+30,y+30),fill='#0A7A3D',outline='white',width=4); d.text((x,y),str(s+1),font=F(38),fill='white',anchor='mm')
    out.append(im)
T=['1  Glue the two halves','2  Floor from below','3  Side windows','4  Roof rails','5  Rear window, tail lights, silver bar, badge','6  Rear bumper','7  Mirrors','8  Wheels','9  Man, from the front','10  Car on the base, name strip']
o=Image.new('RGB',(w,2*h+330),'white'); o.paste(out[0],(0,0)); o.paste(out[1],(0,h)); d=ImageDraw.Draw(o)
for i,t in enumerate(T): d.text((60+(i//5)*950,2*h+20+(i%5)*58),t,font=F(40),fill='black')
o.save(J+'renders/Car-glue-order.jpg',quality=92); print(o.size)
