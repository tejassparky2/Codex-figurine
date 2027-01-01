"""pic_redo.py OUT PHOTO : where to cut the gold line off the flag plate (owner's photo), and the new clip flag"""
import json,sys,io,contextlib,numpy as np,manifold3d as mf; sys.path[:0]=['scripts','projects/golf_manager_200/parts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
with contextlib.redirect_stdout(io.StringIO()): import redo as r
M=mf.Manifold; f=lambda n:ImageFont.truetype('arialbd.ttf',n); PAL=['#D9A514','#D8281E']
def msh(m,c,L=.5): u=m.refine_to_length(L).to_mesh(); t=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),t,np.full(len(t),c)
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
a=Image.open(sys.argv[2]).convert('RGB'); s=a.width/1500; a=a.crop([int(v*s) for v in (180,820,1130,1290)]).resize((1150,569),3); k=1150/950; X=lambda x:(x-180)*k; Y=lambda y:(y-820)*k+150
W=Image.new('RGB',(2330,1010),'white'); W.paste(a,(8,150)); D=ImageDraw.Draw(W); R='#E02020'
for (x0,y0),(x1,y1) in(((330,1115),(346,1220)),((703,1040),(718,1135))): D.line([(X(x0),Y(y0)),(X(x1),Y(y1))],fill=R,width=12)
for x,y in((300,1085),(745,1160)): D.ellipse((X(x)-30,Y(y)-30,X(x)+30,Y(y)+30),fill=R)
D.text((X(300),Y(1085)),'1',font=f(38),fill='white',anchor='mm'); D.text((X(745),Y(1160)),'2',font=f(38),fill='white',anchor='mm')
D.text((20,20),'Cut the thin gold line off at 1 and 2.',font=f(44),fill='#111'); D.text((20,76),'The plate with the steps is good, keep it.',font=f(44),fill='#12A150')
D.text((20,750),'The piece of line inside the plate stays there.',font=f(40),fill='#111'); D.text((20,806),'Scrape both cuts flat.',font=f(40),fill='#111')
u=r.up; b=u.bounding_box(); im=st(msh(r.rod,0),msh(u.translate((0,-16,0)),1)).shot(-52,[b[0]-8,b[3]+2,b[1]-20,b[4]+2,b[2]-10,b[5]+12],1130,840,elev=20,margin=.02); W.paste(im,(1190,150)); D.text((1200,20),'New red flag = a clip, open at the back.',font=f(44),fill='#111'); D.text((1200,76),'It goes on from the FRONT, no sliding.',font=f(44),fill='#12A150')
W.save(sys.argv[1],quality=90); print(W.size)
