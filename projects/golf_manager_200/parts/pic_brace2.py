"""pic_brace2.py OUT : where the stepped gold plate goes, seen from behind: turn the bag round, wide end down, long finger at the tallest flag (owner 2 Jan 02:2x "Again where this goes why it's made")"""
import sys,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
A='projects/golf_manager_200/parts/a/'; f=lambda n:ImageFont.truetype('arialbd.ttf',n); PAL=['#E0B93C','#3A231A','#0F3C86','#8D4931','#9AA4AE','#D9A514','#FF7A00']
def ld(n,m=None,k=None): z=np.load(A+n+'.npz'); l=z['l'].astype(int); return z['v'].astype(float),z['f'].astype(int),(np.full(len(l),k) if k is not None else np.array([m.get(int(x),4) for x in range(l.max()+1)])[l])
import collections; z=np.load(A+'bag_up.npz'); print('bag labels',collections.Counter(z['l'].tolist()).most_common(6)); bag=ld('bag_up',eval(sys.argv[2])); fl=ld('flags_3d',{0:0,1:1}); br=ld('brace_up',k=6)
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
up=lambda g,x=0,y=0,z=0:(g[0]+[x,y,z],g[1],g[2]); W,H=800,1000; I=Image.new('RGB',(3*W,H+150),'white'); D=ImageDraw.Draw(I); R='#E02020'
P=[(st(bag,fl,up(br,-34,8,0)),180,6,[-36,46,-20,30,40,180],'Turn the bag round: this is the','BACK. Plate (orange) = your piece.'),(st(bag,fl,br),180,6,[-36,46,-20,30,40,180],'Glue on the flat backs of the 5 poles,','press the plate on. It ends above the bag.'),(st(bag,fl,br),0,6,[-36,90,-20,30,40,180],'From the FRONT you see only a little','gold between the poles.')]
for i,(s,y,e,b,a1,a2) in enumerate(P):
    X=i*W; I.paste(s.shot(y,b,W-16,H,elev=e,margin=.03),(X+8,146)); D.ellipse((X+14,16,X+94,96),fill=R); D.text((X+54,56),str(i+1),font=f(54),fill='white',anchor='mm')
    for j,t in enumerate((a1,a2)):
        n=37
        while D.textlength(t,font=f(n))>W-118: n-=1
        D.text((X+108,18+48*j),t,font=f(n),fill='black')
    D.rectangle((X+3,3,X+W-3,H+146),outline='#BBBBBB',width=3)
def ar(a,b,c='#1B5FB8',w=14): a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); D.line([tuple(a),tuple(b-d*30)],fill=c,width=w); D.polygon([tuple(b),tuple(b-d*42+n*26),tuple(b-d*42-n*26)],fill=c)
for a,b in eval(sys.argv[3]) if len(sys.argv)>3 else (): ar(a,b)
for x,y,t in eval(sys.argv[4]) if len(sys.argv)>4 else (): D.text((x,y),t,font=f(34),fill='#1B5FB8',anchor='mm',stroke_width=5,stroke_fill='white')
I.save(sys.argv[1],quality=90); print(I.size)
