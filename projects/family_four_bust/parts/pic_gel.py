"""pic_gel.py OUT : where the two drops of gel go behind the father's glasses (2 Jan 2027)"""
import sys,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
z=np.load('projects/family_four_bust/ready/s150/father/n.npz'); v,f,l=z['v'],z['f'],z['l'].astype(int); C=['#E6BAA8','#17171A','#F4F4F2','#0B5D3B','#24388A','#7A3F86','#E8B923','#8C979D','#BB1D11','#1FC24A']; ft=lambda n:ImageFont.truetype('arialbd.ttf',n)
def drop(c,r):
    u=np.linspace(0,np.pi,13); w=np.linspace(0,2*np.pi,19)[:-1]; P=np.array([[np.sin(a)*np.cos(b),np.sin(a)*np.sin(b),np.cos(a)] for a in u for b in w])*r+c; T=[]
    for i in range(12):
        for j in range(18): a,b,c_,d=i*18+j,i*18+(j+1)%18,(i+1)*18+j,(i+1)*18+(j+1)%18; T+=[[a,c_,b],[b,c_,d]]
    return P,np.array(T)
G=[drop(np.array(q,float),r) for q,r in (((-31.1,-8.4,120.5),1.2),((-4.0,-5.4,121.5),1.1))]; V,F,L=[v],[f],[l]; n=len(v)
for p,t in G: V.append(p); F.append(t+n); L.append(np.full(len(t),9)); n+=len(p)
s=Q.Studio(np.vstack(V).astype('f4'),np.vstack(F),np.concatenate(L),C,6); Q.shine(.3); W,H=900,760; T=150; I=Image.new('RGB',(3*W,H+T),'white'); D=ImageDraw.Draw(I)
for i,(yaw,el,b,t1,t2,ar) in enumerate(((-62,42,[-42,-12,-16,14,112,130],'Seen from above, his LEFT side.','Tiny drop of gel BEHIND the corner (green).',((560,120),(470,300))),(58,42,[-28,4,-16,16,112,130],'The same on his RIGHT side.','Use a toothpick. Keep off the lens and face.',((330,120),(420,300))),(0,7,[-42,4,-16,16,110,130],'Front: almost nothing shows (gel is clear).','Let it dry 10 minutes before you touch it.',None))):
    X=i*W; I.paste(s.shot(yaw,b,W-16,H-8,elev=el,margin=.0,fast=len(sys.argv)>2),(X+8,T)); D.ellipse((X+14,26,X+94,106),fill='#E02020'); D.text((X+54,66),str(i+1),font=ft(54),fill='white',anchor='mm')
    for j,t in enumerate((t1,t2)): D.text((X+108,20+48*j),t,font=ft(33),fill='black')
    D.rectangle((X+3,3,X+W-3,H+T-4),outline='#BBBBBB',width=3)
I.save(sys.argv[1],quality=90); print(I.size)
