"""steps2.py OUT : test plate 1 in 4 pictures (his real colours for the head only so that it is easy to see)"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/couple_remote_bag/wob2']; import quick_render as Q,wob2 as q,manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
PAL=['#E6BAA8','#17171A','#FFFFFF','#01387B','#BB1D11','#F07A1E','#C9CDD2']; ld=lambda f,cut=None:(lambda z:(z['v'].astype(float),(z['f'] if cut is None else z['f'][z['v'][z['f']].mean(1)[:,0]<cut]),(z['l'].astype(int) if cut is None else z['l'][z['v'][z['f']].mean(1)[:,0]<cut].astype(int))))(np.load(f))
def msh(m,c): u=m.refine_to_length(.5).to_mesh(); f=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),f,np.full(len(f),c)
up=lambda a,x=0,y=0,z=0:(a[0]+[x,y,z],a[1],a[2])
def st(G): V=np.vstack([g[0] for g in G]); c=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+c[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
x,y=q.AX['m']; body=ld(q.D+'m_body.npz'); nk=ld(q.O+'m_neck.npz'); hd=up(ld(q.O+'m_head.npz'),-q.HO['m'][0],-q.HO['m'][1]); sp=msh(q.stand(q.spring(*q.SPR['2'],notch=2)[0],'m'),5); half=lambda f:ld(f,x)
flat=[]
for i,n in enumerate('123'): m=q.spring(*q.SPR[n],notch=int(n))[0]; flat.append(up(msh(m.rotate((90,0,0)),5),12*i-12,0,0))
W,H=700,800; I=Image.new('RGB',(4*W,H+170),'white'); D=ImageDraw.Draw(I); f=lambda n:ImageFont.truetype('arialbd.ttf',n)
S=[(st(flat),0,6,[-22,22,-8,8,-9,26],'3 strengths, 2 of each.','1 notch = soft, 3 = firm.'),(st([body,up(nk,0,0,9),up(sp,0,0,24)]),20,14,[x-26,x+26,y-18,y+18,78,134],'New neck into his body,','spring into the neck. No glue.'),(st([body,nk,sp,up(hd,0,0,24)]),20,8,[x-28,x+28,y-20,y+20,84,160],'Test head on top.','Tap it from the side.'),(st([half(q.O+'m_neck.npz'),sp,up(half(q.O+'m_head.npz'),-q.HO['m'][0],-q.HO['m'][1])]),-90,3,[x-24,x+24,y-24,y+24,76,136],'Cut open: the spring sits','LOW, in the neck = slow swing.')]
for i,(s,yw,el,bx,a,b) in enumerate(S):
    X=i*W; I.paste(s.shot(yw,bx,W-16,H,elev=el,margin=.03),(X+8,164)); D.ellipse((X+14,16,X+94,96),fill='#E02020'); D.text((X+54,56),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate((a,b)):
        n=38
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,18+48*j),t,font=f(n),fill='black')
    D.rectangle((X+3,3,X+W-3,H+167),outline='#BBBBBB',width=3)
I.save(sys.argv[1],quality=90); print(I.size)
