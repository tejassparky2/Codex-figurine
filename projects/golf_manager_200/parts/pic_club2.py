"""pic_club2.py OUT : how the two pieces of the golf club go in while the man is already glued on the base"""
import sys,json,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
A='projects/golf_manager_200/parts/a/'; f=lambda n:ImageFont.truetype('arialbd.ttf',n); C=['#E6BAA8','#17171A','#F4F4F2','#01387B','#D7CAAB','#E8B923','#4C2C21','#A9B1B5','#8D4931','#19A83A','#C8102E','#FF7A00']; pl=json.load(open(A+'place.json')); T=pl['top']-pl['deep']
def g(n,m=None,o=(0,0,0)): z=np.load(n); l=z['l'].astype(int); return z['v'].astype(float)+np.array(o,float),z['f'].astype(int),l if m is None else np.array([m.get(int(x),0) for x in range(l.max()+1)])[l]
man=g('projects/golf_manager_200/parts/w/man.npz',None,(*pl['man'],T)); gr=g(A+'base_green.npz',{int(x):9 for x in np.unique(np.load(A+'base_green.npz')['l'])}); top=lambda o,c=1:g(A+'c2_top.npz',{1:c},o); low=lambda o:g(A+'c2_low.npz',{7:7,1:1},o)
def st(*G): V=np.vstack([x[0] for x in G]); n=np.cumsum([0]+[len(x[0]) for x in G]); return Q.Studio(V.astype('f4'),np.vstack([x[1]+n[i] for i,x in enumerate(G)]),np.concatenate([x[2] for x in G]),C,5)
Q.shine(.25); W,H=800,900; I=Image.new('RGB',(3*W,H+150),'white'); D=ImageDraw.Draw(I); b=[-34,46,-40,20,24,122]
P=[(st(man,gr,top((0,0,-20),11)),'Short black piece (orange here):','push it UP into the hand, NO glue yet.',[((455,760),(455,600))]),(st(man,gr,top((0,0,0),1),low((16,-16,0))),'Gel on the slanted face. Stand the long','piece FLAT on the green, press together.',[((700,560),(590,520))]),(st(man,gr,top((0,0,0)),low((0,0,0))),'Push the club DOWN till its head is flat on','the green. Now gel: under head + at hand.',[((610,120),(520,205)),((600,400),(600,560)),((720,760),(615,845))])]
for i,(s,a1,a2,ar) in enumerate(P):
    X=i*W; I.paste(s.shot(18,b,W-16,H,elev=8,margin=.02),(X+8,146)); D.ellipse((X+14,26,X+94,106),fill='#E02020'); D.text((X+54,66),str(i+1),font=f(54),fill='white',anchor='mm')
    for j,t in enumerate((a1,a2)): D.text((X+108,20+48*j),t,font=f(33),fill='black')
    D.rectangle((X+3,3,X+W-3,H+146),outline='#BBBBBB',width=3)
    for p,q in ar: p,q=np.array(p,float)+[X,146],np.array(q,float)+[X,146]; d=(q-p)/np.linalg.norm(q-p); n=np.array([-d[1],d[0]]); D.line([tuple(p),tuple(q-d*30)],fill='#1B5FB8',width=14); D.polygon([tuple(q),tuple(q-d*42+n*26),tuple(q-d*42-n*26)],fill='#1B5FB8')
I.save(sys.argv[1],quality=90); print(I.size)
