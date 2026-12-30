"""plate_pic.py OUT : what is on the A1 test plate, as it prints (one colour), every part named"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/couple_remote_bag/wob2']; import quick_render as Q,wob2 as q; from PIL import Image,ImageDraw,ImageFont
import manifold3d as mf
PAL=['#E6BAA8','#D9DDE2']; L=lambda n:(lambda z:(z['v'].astype(float),z['f'],np.zeros(len(z['f']),int)))(np.load(q.O+n+'.npz')); G=[L(n) for n in('p_mhead','t_neck','p_springs','t_hold')]
def fine(g): m=mf.Manifold(mf.Mesh(g[0].astype(np.float32),g[1].astype(np.uint32))).refine_to_length(.6).to_mesh(); f=np.asarray(m.tri_verts); return np.asarray(m.vert_properties)[:,:3].astype(float),f,np.zeros(len(f),int)
G=[G[0]]+[fine(g) for g in G[1:]]; V=np.vstack([g[0] for g in G]); c=np.cumsum([0]+[len(g[0]) for g in G]); S=Q.Studio(V.astype('f4'),np.vstack([g[1]+c[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
lo,hi=V.min(0),V.max(0); print('plate',lo.round(1),hi.round(1)); W,H=1500,1050; im=S.shot(0,[lo[0]-6,hi[0]+6,lo[1]-6,hi[1]+6,0,40],W,H,elev=42,margin=.04); I=Image.new('RGB',(W,H+150),'white'); I.paste(im,(0,150)); D=ImageDraw.Draw(I); f=lambda n:ImageFont.truetype('arialbd.ttf',n); D.text((24,16),'A1 now: Wobble-Test-Him-A1-v3',font=f(52),fill='#111'); D.text((24,84),'Apricot only  |  1 h 35  |  27 g',font=f(38),fill='#555'); 
def tag(x,y,t,c='#1B5FB8',n=32): w=max(D.textlength(a,font=f(n)) for a in t.split('\n')); h=(n+8)*len(t.split('\n')); D.rounded_rectangle((x,y,x+w+26,y+h+14),12,fill=c); [D.text((x+13,y+7+(n+8)*i),a,font=f(n),fill='white') for i,a in enumerate(t.split('\n'))]
tag(30,838,'1  Test head, upside down\n(one colour, 20 g)'); tag(560,175,'2  His new neck'); tag(1085,470,'3  Holders for your\nmetal spring:\nwide peg = head\nsmall peg = neck'); tag(60,960,'4  Printed springs'); 
for i,x in enumerate((582,743,905,1067,1227,1390)): D.text((x,1140),'%d notch'%(i%3+1)+('es' if i%3 else ''),font=f(28),fill='#111',anchor='mm')
for i,x in enumerate((582,743,905,1067,1227,1390)): D.text((x,1174),('soft','middle','firm')[i%3],font=f(28),fill='#1B5FB8',anchor='mm')
I.save(sys.argv[1],quality=92)
