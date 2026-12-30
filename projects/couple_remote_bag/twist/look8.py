"""look8.py OUT [spring colour hex] : both heads on the screw pins (kit v8), whole couple; what is seen of spring and pins from 7 sides"""
import sys; OUT=sys.argv[1]; SP=sys.argv[2] if len(sys.argv)>2 else '#8F9399'; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x','.1']; import numpy as np; from PIL import Image,ImageDraw,ImageFont
import pins8 as p8,seat,neck_ring as r; from touch_where_lib import D,man; import quick_render as Q; Q.whiten(); PAL=f'#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11,{SP}'.split(',')
L=lambda k,t=(0,0,0):(lambda z:(z['v'].astype(float)+t,z['f'].astype(np.int64),z['l'].astype(int)))(np.load(D+k+'.npz'))
def msh(k,c): u=k.to_mesh(); return np.asarray(u.vert_properties[:,:3]),np.asarray(u.tri_verts),np.full(len(u.tri_verts),c)
LO=p8.LOPEN; UPN={}
def spring(d=.46,ID=6.6,N=6.2,L=LO,n=60,s=10):                       # 2 tight rings, N open, 2 tight; z=0 = under the first ring
    R=ID/2+d/2; t=np.linspace(0,1,int((4+N)*n)); a=t*(4+N)*2*np.pi; k=t*(4+N); zz=np.interp(k,[0,2,2+N,4+N],[d/2,.92,.92+L,L+1.84-d/2]); X=np.c_[R*np.cos(a),R*np.sin(a),zz]; T=np.gradient(X,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; U=np.c_[np.cos(a),np.sin(a),0*a]; V=np.cross(T,U); q=np.linspace(0,2*np.pi,s,endpoint=False); P=(X[:,None]+d/2*(np.cos(q)[None,:,None]*U[:,None]+np.sin(q)[None,:,None]*V[:,None])).reshape(-1,3); i=np.arange(len(X)-1)[:,None]*s; j=np.arange(s)[None]; a0=(i+j).ravel(); a1=(i+(j+1)%s).ravel(); F=np.r_[np.c_[a0,a1,a1+s],np.c_[a0,a1+s,a0+s]]; return P,F
def parts(k):                                                         # neck pin, spring, head pin, head shift: everything where it goes
    x,y,zt,_=seat.SEATS[k]; pl=zt+1; o=np.array(p8.OFF[k])+p8.SH[k]; top=pl+p8.HN[k]+1.84+LO+p8.BHK[k]; up=top-(zt+seat.FREE-1); hp=p8.head_pin(k).rotate((180,0,0)).translate((x+p8.SH[k][0],y+p8.SH[k][1],top)); P,F=spring(); return p8.neck_pin(k).translate((x,y,pl)),(P+[x+o[0],y+o[1],pl+p8.HN[k]],F),hp,(p8.SH[k][0],p8.SH[k][1],up)
if __name__=='__main__':
    G=[L('w_body_u2'),L('m_body')]
    for k in 'wm':
        x,y,zt,_=seat.SEATS[k]; a,s,h,t=parts(k); print(k,'head stands',round(t[2],2),'mm higher than first planned'); G+=[msh(a,0),(s[0],s[1],np.full(len(s[1]),5)),msh(h,0),L(k+'_head_u1',t)]; G+=[msh(r.cutneck(man('w_neck'),x,y,zt),0)] if k=='w' else [L('m_neck')]
    V=np.vstack([q[0] for q in G]); c=np.cumsum([0]+[len(q[0]) for q in G]); S=Q.Studio(V.astype('f4'),np.vstack([q[1]+c[i] for i,q in enumerate(G)]),np.concatenate([q[2] for q in G]),PAL,-1)
    W=420; I=Image.new('RGB',(7*W,2*470+40),'white'); d=ImageDraw.Draw(I); ft=ImageFont.truetype('arialbd.ttf',26)
    for j,bx in enumerate(([-46,4,-26,24,60,115],[4,54,-20,30,82,137])):
        for i,(yw,el) in enumerate(((0,0),(-35,0),(35,0),(-90,0),(90,0),(0,-25),(180,0))): I.paste(S.shot(yw,bx,W,470,elev=el,margin=.01,fast=True),(i*W,40+j*470)); d.text((i*W+10,5),f'yaw {yw} el {el}',font=ft,fill='black')
    I.save(OUT)
