"""steps_test.py OUT : 4 pictures for the car man's wobble test (his real colours, only for the picture; the test is one colour)."""
import sys,math,numpy as np; sys.path[:0]=['scripts','projects/man_on_white_suv/wobble']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont; from scipy.spatial import cKDTree
W_='projects/man_on_white_suv/wobble/w/'; PAL=['#E6BAA8','#17171A','#FFFFFF','#2F5FA8','#D9A62E','#F07A1E','#9AA3AB']
d=np.load('projects/man_on_white_suv/ready/man/a0.npz'); C=d['v'][d['f']].mean(1); k=C[:,2]>68; T=cKDTree(C[k]); LL=d['l'][k]
def part(n,c=None,cut=False):
    a=np.load(W_+n+'.npz'); v,f=a['v'],a['f']
    if c is None: q,i=T.query(v[f].mean(1),workers=-1); l=np.where(q<.6,LL[i],0)
    else: l=np.full(len(f),c)
    if cut: g=v[f].mean(1)[:,0]<.3; f,l=f[g],l[g]
    return v,f,l
up=lambda q,dz:(q[0]+[0,0,dz],q[1],q[2])
def st(G): V=np.vstack([q[0] for q in G]); c=np.cumsum([0]+[len(q[0]) for q in G]); return Q.Studio(V.astype('f4'),np.vstack([q[1]+c[i] for i,q in enumerate(G)]),np.concatenate([q[2] for q in G]),PAL,-1)
import manifold3d as mf
def fine(n,c):
    a=np.load(W_+n+'.npz'); m=mf.Manifold(mf.Mesh(a['v'].astype(np.float32),a['f'].astype(np.uint32))).refine_to_length(.5).to_mesh(); f=np.asarray(m.tri_verts); return np.asarray(m.vert_properties)[:,:3].astype(float),f,np.full(len(f),c)
neck,head,sp=part('neck_real'),part('head_real'),fine('spring_2',5); half=lambda n:part(n,cut=True)
H,W=820,700; I=Image.new('RGB',(4*W,H+170),'white'); D=ImageDraw.Draw(I); f=lambda n:ImageFont.truetype('arialbd.ttf',n)
S=[(st([neck,up(sp,13)]),28,14,[-22,22,-14,24,70,136],'Push the orange spring into','the neck. Do not force it.'),(st([neck,sp,up(head,30)]),28,8,[-30,30,-20,26,70,168],'Push the head on','top of it.'),(st([half('neck_real'),sp,half('head_real')]),-90,4,[-24,24,-22,26,70,136],'Cut open: the spring sits','hidden inside the head.'),(st([neck,sp,head]),0,3,[-30,30,-22,26,70,136],'From the front nothing','is seen. Tap the head.')]
for i,(s,yw,el,bx,a,b) in enumerate(S):
    X=i*W; I.paste(s.shot(yw,bx,W-16,H,elev=el,margin=.03),(X+8,164)); D.ellipse((X+14,16,X+94,96),fill='#E02020'); D.text((X+54,56),str(i+1),font=f(56),fill='white',anchor='mm'); D.text((X+108,18),a,font=f(38),fill='black'); D.text((X+108,66),b,font=f(38),fill='black'); D.rectangle((X+3,3,X+W-3,H+167),outline='#BBBBBB',width=3)
I.save(sys.argv[1],quality=90); print(I.size)
