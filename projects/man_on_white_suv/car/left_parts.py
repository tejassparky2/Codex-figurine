"""left_parts.py OUT [ARROWS]: where the last loose car parts go (owner photos 2 Jan 00:45: 2 rails, rear bumper, 2 mirrors, badge; tail lights and silver bar not on his photos)"""
import sys,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
S='projects/man_on_white_suv/car/sim/'; f=lambda n:ImageFont.truetype('arialbd.ttf',n)
PAL=['#F4F4F2','#2A2A2E','#12A150','#F07A1E','#2F6FDB','#9B30C8','#D01818','#9AA4AE']; COL=dict(railL=2,railR=2,emblem=3,bumper=4,mirrorL=5,mirrorR=5,lampL=6,lampR=6,bar=7,floor=1,rearglass=1,windowL=1,windowR=1,wheelBL=1,wheelBR=1,wheelFL=1,wheelFR=1,front=0,rear=0)
def st(off={}):
    V,F,L,n=[],[],[],0
    for k,c in COL.items(): z=np.load(S+k+'.npz'); v=z['v'].astype(float)+np.array(off.get(k,(0,0,0)),float); V.append(v); F.append(z['f'].astype(int)+n); L.append(np.full(len(z['f']),c)); n+=len(v)
    return Q.Studio(np.vstack(V).astype('f4'),np.vstack(F),np.concatenate(L),PAL,-1)
up=(0,0,16); E1=st(dict(railL=up,railR=up,emblem=(0,18,0),lampL=(-6,20,0),lampR=(6,20,0),bar=(0,20,-1),bumper=(0,14,-18))); E2=st(dict(mirrorL=(-16,0,4),mirrorR=(16,0,4),railL=up,railR=up)); E3=st(dict(bumper=(0,0,-22)))
W,H=1000,840; I=Image.new('RGB',(3*W,H+560),'white'); D=ImageDraw.Draw(I)
P=[(E1,205,24,[-60,60,100,290,-8,122]),(E2,-28,18,[-76,76,20,200,8,122]),(E3,200,-28,[-60,60,120,262,-16,100])]
for i,(s,y,e,b) in enumerate(P): I.paste(s.shot(y,b,W-10,H,elev=e,margin=.02),(i*W+5,90))
for i,t in enumerate(('From behind','From the front','From behind, seen from below')): D.text((i*W+20,20),t,font=f(50),fill='#111')
T=[(2,'1','Roof rails: into the 2 long grooves in the roof. Longer slot to the FRONT.'),(3,'2','Badge: into the round hollow over the number plate.'),(4,'3','Rear bumper: from BELOW, curved edge to the back, straight tongue to the front.'),(5,'4','Mirrors: foot into the pocket at the front corner of the side windows, white side to the front.'),(6,'5','RED tail lights, 2 pieces: not on your photos. Printed with her red test head on the A1.'),(7,'6','SILVER bar, 98 mm, thin: not on your photos. Printed beside the front half, with the mirrors.')]
for k,(c,n,t) in enumerate(T):
    y=H+110+k*72; D.ellipse((24,y,80,y+56),fill=PAL[c]); D.text((52,y+28),n,font=f(38),fill='white',anchor='mm'); D.text((100,y+5),t,font=f(42),fill='#111')
for c,n,x,y in eval(sys.argv[2]) if len(sys.argv)>2 else (): D.ellipse((x-32,y-32,x+32,y+32),fill=PAL[c],outline='white',width=5); D.text((x,y),n,font=f(42),fill='white',anchor='mm')
I.save(sys.argv[1],quality=90); print(I.size)
