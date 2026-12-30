"""hold_steps.py : "But won't head come off?" -> renders/Head-stays-on.jpg: three locks of the spring on the pin and the pull test"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import runpy,math,numpy as np; from PIL import Image,ImageDraw
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/expand_steps.py',run_name='x'); card,tag,arr,f,G,RED=[O[k] for k in('card','tag','arr','f','G','RED')]; W=1200; import quick_render as Q,twist as t,pins as p; Q.whiten()
def msh(m,c): u=m.to_mesh(); return np.asarray(u.vert_properties[:,:3]),np.asarray(u.tri_verts),np.full(len(u.tri_verts),c)
def tube(X,r,c,k=10): X=np.asarray(X,float); T=np.gradient(X,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; A=np.cross(T,[.3,.2,1.]); A/=np.linalg.norm(A,axis=1)[:,None]; B=np.cross(T,A); b=np.linspace(0,2*np.pi,k,endpoint=False); V=(X[:,None]+r*(np.cos(b)[:,None]*A[:,None]+np.sin(b)[:,None]*B[:,None])).reshape(-1,3); i=np.arange(len(X)-1)[:,None]*k; j=np.arange(k); j2=(j+1)%k; F=np.concatenate([np.stack([i+j,i+j2,i+k+j2],-1).reshape(-1,3),np.stack([i+j,i+k+j2,i+k+j],-1).reshape(-1,3)]); return V,F,np.full(len(F),c)
def wire(dz=0.,tail=True,open_=2.6):
    a0=math.radians(20); n=3; a=np.linspace(0,2*math.pi*(n+open_),620); z=np.where(a<2*math.pi*n,a/(2*math.pi)*.5,n*.5+(a-2*math.pi*n)/(2*math.pi)*1.9); X=np.c_[3.62*np.cos(a0+a),3.62*np.sin(a0+a),p.BASE+.28+z+dz]
    if tail: h=np.linspace(-1.7,0,20)[:-1]; X=np.vstack([np.c_[np.full(19,X[0,0]),np.full(19,X[0,1]),X[0,2]+h],X])
    return tube(X,.25,1)
def shot(P,box,yaw=-95,el=30): V=np.vstack([q[0] for q in P]); o=np.cumsum([0]+[len(q[0]) for q in P]); F=np.vstack([q[1]+o[i] for i,q in enumerate(P)]); return Q.Studio(V.astype('f4'),F,np.concatenate([q[2] for q in P]),['#F07A1E','#2B2F34','#58B4F0','#A9A9AE'],-1).shot(yaw,box,1200,800,elev=el,margin=.03,fast=True)
pn=p.pin(6.7); bx=[-8,8,-8,8,-.5,12.5]; C=[]
o,d=card(970,'1','Bend the wire end down, 2 mm.\nIt goes into the small hole'); o.paste(shot([msh(pn,0),wire(4.6)],bx),(0,168)); d=ImageDraw.Draw(o); d.rectangle((0,0,W-1,969),outline='#D0D4D8',width=3); C.append((o,d))
o,d=card(970,'2','Turn and push 3 tight rings under the lip.\nWire end in the hole: it can not slide off'); o.paste(shot([msh(pn,0),wire(0)],bx),(0,168)); d=ImageDraw.Draw(o); d.rectangle((0,0,W-1,969),outline='#D0D4D8',width=3); C.append((o,d))
gl=t.cyl(8.3,1.35,p.BASE+.05)-t.cyl(6.2,9,-1); o,d=card(970,'3','Super glue gel round the 3 tight rings only.\nNever on the open rings'); o.paste(shot([msh(pn,0),wire(0),msh(gl,2)],bx),(0,168)); d=ImageDraw.Draw(o); d.rectangle((0,0,W-1,969),outline='#D0D4D8',width=3); C.append((o,d))
o,d=card(900,'4','Test first: glue your OLD open spring on a\nspare pin. Next day hang 1 litre water on it'); d.rectangle((380,200,820,235),fill='#8A6B4A'); d.text((850,217),'pin held in pliers',font=f(38),fill='black',anchor='lm'); d.rectangle((560,235,640,270),fill='#F07A1E')
for i in range(12): d.line((560,275+i*21,640,275+i*21+10),fill='#2B2F34',width=9)
d.line((600,527,600,570),fill='#2B2F34',width=8); d.rounded_rectangle((520,600,680,830),30,fill='#BFE1F7',outline='#2F7DD1',width=6); d.rectangle((565,565,635,602),fill='#2F7DD1'); d.text((600,715),'1 litre\n= 1 kg',font=f(40),fill='black',anchor='mm',align='center'); d.multiline_text((720,700),'holds = twice what\nthe spring can pull',font=f(40),fill=G,anchor='lm',spacing=8); C.append((o,d))
Z=Image.new('RGB',(W,sum(q[0].height+20 for q in C)),'white'); y=0
for q,_ in C: Z.paste(q,(0,y)); y+=q.height+20
Z.save('projects/couple_remote_bag/renders/Head-stays-on.jpg',quality=90); Z.resize((720,int(Z.height*.6))).save(OUT)
