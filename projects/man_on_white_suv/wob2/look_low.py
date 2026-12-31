"""look_low.py OUT : car man test in 4 pictures: numbered springs, spring into the neck, head on top, cut open"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/man_on_white_suv/wob2']; import quick_render as Q,man_low as c,manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
q=c.q; PAL=['#F4F4F2','#E8A07A','#2B6CB0']; M=mf.Manifold
def msh(m,k,L=.6): u=m.refine_to_length(L).to_mesh(); f=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),f,np.full(len(f),k)
def st(G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
hd=c.ld(c.O+'head.npz').translate((-c.HO[0],-c.HO[1],0)).simplify(.02); nk=c.ld(c.O+'neck.npz').simplify(.02); sp=q.spring(*c.SPR['2'])[0].translate((0,0,-2.45)).rotate((90,0,0)).translate((*c.AX,c.ZN-c.DW)); sg=c.ld(c.O+'p_springs.npz'); half=M.cube((60,120,140)).translate((-60,-60,40)); up=lambda m,z:m.translate((0,0,z))
f=lambda n:ImageFont.truetype('arialbd.ttf',n); W,H=700,800; I=Image.new('RGB',(4*W,H+170),'white'); D=ImageDraw.Draw(I)
S=[(st([msh(sg,1,.4)]),0,70,None,'2 springs of each strength.','1 = soft, 2 = middle, 3 = firm.'),(st([msh(nk,0),msh(up(sp,24),1,.4)]),25,18,[-22,22,-14,26,70,136],'Push a spring into the neck.','Flat side to the front. No glue.'),(st([msh(nk,0),msh(sp,1,.4),msh(up(hd,16),0)]),25,6,[-28,28,-26,32,70,152],'Head on top, push down.','One tap at the side.'),(st([msh(nk^half,0,.5),msh(sp,1,.4),msh(hd^half,0,.5)]),90,3,[-28,28,-28,32,70,136],'Cut open: the spring sits','LOW, inside the neck.')]
for i,(s,yw,el,bx,a,b) in enumerate(S):
    X=i*W; I.paste(s.shot(yw,bx,W-16,H,elev=el,margin=.04),(X+8,164)); D.ellipse((X+14,16,X+94,96),fill='#E02020'); D.text((X+54,56),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate((a,b)):
        n=38
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,18+48*j),t,font=f(n),fill='black')
    D.rectangle((X+3,3,X+W-3,H+167),outline='#BBBBBB',width=3)
I.save(sys.argv[1],quality=90); print(I.size)
