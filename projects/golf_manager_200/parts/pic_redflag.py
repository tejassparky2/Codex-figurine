"""pic_redflag.py OUT : the red flag goes on from the LOWER end of its pole (owner photo 2 Jan 01:5x: he tried it over the ball), then pole into the hole of the base"""
import json,sys,numpy as np,manifold3d as mf; OUT=sys.argv[1]; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
J='projects/golf_manager_200/parts/'; A=J+'a/'; M=mf.Manifold; pl=json.load(open(A+'place.json')); fx,fy=pl['flag']; zt=pl['top']-13+66.1; U=[[1,0,0],[0,0,-1],[0,1,0]]
def ld(n,off=(0,0,0),lab=None,rot=None): z=np.load(J+n+'.npz'); v=z['v'].astype(float); v=v if rot is None else v@np.array(rot,float).T; f=z['f'] if lab is None else z['f'][np.isin(z['l'],lab)]; return M(mf.Mesh((v+np.array(off,float)).astype(np.float32),f.astype(np.uint32)))
b=np.load(A+'pr_all.npz'); allp=M(mf.Mesh(b['v'].astype(np.float32),b['f'][b['l']==5].astype(np.uint32))).decompose(); rod=max(allp,key=lambda m:m.bounding_box()[5] if abs(m.bounding_box()[0]+92.5)<4 else -1); fl=ld('a/pr_redflag',(fx,fy+3.15,zt-2.2),None,U)
print('from below',[round((fl.translate((0,0,-d))^rod).volume(),3) for d in(70,55,40,25,12,5,1,0)],'over the ball',[round((fl.translate((0,0,d))^rod).volume(),2) for d in(1,2,4,8)],'room %.2f'%fl.translate((0,0,-20)).min_gap(rod,3)); print('rod',np.round(rod.bounding_box(),1))
PAL=['#D9A514','#D8281E','#2E8B3A','#8A3F2A','#D8C49A']; f=lambda n:ImageFont.truetype('arialbd.ttf',n)
def msh(m,c,L=.6): u=m.refine_to_length(L).to_mesh(); t=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),t,np.full(len(t),c)
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
cut=M.cube((70,60,40)).translate((fx-22,fy-36,0)); bs=[msh(ld('a/base_'+n)^cut,c,2.) for n,c in(('green',2),('brown',3),('sand',4))]
W,H=800,860; I=Image.new('RGB',(3*W,H+150),'white'); D=ImageDraw.Draw(I); ZT=rod.bounding_box()[5]; ZB=rod.bounding_box()[2]
P=[(st(msh(rod,0),msh(fl.translate((0,0,24)),1)),-15,8,[fx-24,fx+28,fy-10,fy+10,ZT-30,ZT+26],'WRONG: not over the ball,','the ball is thicker than the hole.'),(st(msh(rod,0),msh(fl.translate((0,0,-78)),1)),-15,8,[fx-32,fx+36,fy-10,fy+10,ZB-38,ZT+3],'RIGHT: from the LOWER end, flat','side on flat side, up to the ball.'),(st(msh(rod,0),msh(fl,1),*bs),-15,16,[fx-24,fx+36,fy-30,fy+12,10,ZT+4],'Then pole into the D-shaped hole.','Flat side of the pole to the back.')]
for i,(s,y,e,bx,a1,a2) in enumerate(P):
    X=i*W; I.paste(s.shot(y,bx,W-16,H,elev=e,margin=.03),(X+8,146)); c='#E02020' if i==0 else '#12A150'; D.ellipse((X+14,16,X+94,96),fill=c); D.text((X+54,56),'X' if i==0 else str(i),font=f(54),fill='white',anchor='mm')
    for j,t in enumerate((a1,a2)): D.text((X+108,18+48*j),t,font=f(37),fill='black')
    D.rectangle((X+3,3,X+W-3,H+146),outline='#BBBBBB',width=3)
I.save(OUT,quality=90); print(I.size)
def ar(a,b,c,w=14): a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); D.line([tuple(a),tuple(b-d*30)],fill=c,width=w); D.polygon([tuple(b),tuple(b-d*42+n*26),tuple(b-d*42-n*26)],fill=c)
ar((1380,900),(1380,560),'#12A150'); ar((600,330),(600,560),'#E02020'); D.line([(540,390),(660,510)],fill='#E02020',width=16); D.line([(660,390),(540,510)],fill='#E02020',width=16); I.save(OUT,quality=90)
