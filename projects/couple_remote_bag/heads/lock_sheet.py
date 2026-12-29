"""lock_sheet.py : how the lock disc holds the spring, 3 steps -> renders/Spring-lock-3-steps.jpg"""
import sys, math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q, seat
from PIL import Image, ImageDraw, ImageFont
Q.whiten(); pal=['#E6BAA8','#4C4C50','#8FC1E8']
def M(m,l,dz=0,dx=0): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); return np.asarray(u.vert_properties)[:,:3].astype(float)+[dx,0,dz],f,np.full(len(f),l)
def coil(dz=0,pry=0.):                                 # last ring flat, then up; pry = room for the disc
    a=np.linspace(0,2*math.pi*5.6,900); n=a/2/math.pi; z=.28+np.where(n<1,0,np.where(n<2,(n-1)**1.3*2.6,2.6+(n-2)*4.8)); z=z+pry*np.clip((n-.98)/.16,0,1); r=4.475; c=np.c_[r*np.cos(a-.2),r*np.sin(a-.2),z+dz]; T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; u=np.cross(T,[0,0,1.]); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(T,u); m=12; b=np.arange(m)*2*math.pi/m; v=(c[:,None]+.275*(np.cos(b)[None,:,None]*u[:,None]+np.sin(b)[None,:,None]*w[:,None])).reshape(-1,3); i=np.arange((len(a)-1)*m); j=i//m*m+(i+1)%m; return v,np.r_[np.c_[i,j,i+m],np.c_[j,j+m,i+m]],np.full(2*len(i),1)
def join(P):
    V,F,L,n=[],[],[],0
    for v,f,l in P: V.append(v); F.append(f+n); L.append(l); n+=len(v)
    return np.vstack(V).astype('f4'),np.vstack(F),np.concatenate(L)
h=seat.plug().rotate((180,0,0)); b=h.bounding_box(); h=h.translate((0,0,-b[2])); top=seat.PLUG; dk=seat.disc()
S=[('1. Slide the disc in from the side,\n    between the last ring and the next',[coil(6.5,.9),M(dk,2,7.1,-8.5)]),('2. Glue on the middle and the rim',[M(h,0),coil(6.5,.95),M(dk,2,7.1)]),('3. Press down 30 seconds.\n    The last ring is locked under the disc',[M(h,0),coil(top-seat.DEEP,1.05),M(dk,2,top)])]
W,H=760,900; o=Image.new('RGB',(3*W,H+120),'white'); d=ImageDraw.Draw(o); f=ImageFont.truetype('arialbd.ttf',34); box=[-14,9,-9,9,-.1,29]
for k,(t,P) in enumerate(S): v,F,l=join(P); s=Q.Studio(v,F,l,pal,-1); o.paste(s.shot(-52,box,W,H,elev=24,margin=.0,fast=True),(k*W,120)); d.multiline_text((k*W+24,18),t,fill='black',font=f,spacing=8)
o.save('projects/couple_remote_bag/renders/Spring-lock-3-steps.jpg',quality=93); print(o.size)
