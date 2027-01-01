"""pic_sticks.py OUT : the new strong golf sticks: customer's picture | old | new from the front, and how they go in (owner 2 Jan "Gulf stick were too week they just snapping off")"""
import sys,numpy as np; sys.path[:0]=['scripts']; import quick_render as Q; from PIL import Image,ImageDraw,ImageFont
A='projects/golf_manager_200/parts/a/'; C='projects/golf_manager_200/parts/c/'; f=lambda n:ImageFont.truetype('arialbd.ttf',n); PAL=['#E0B93C','#3A231A','#01387B','#8D4931','#9AA4AE','#D9A514','#FF7A00','#1E1E20']; FL=75.58
def ld(n,m,off=(0,0,0)): z=np.load(n); l=z['l'].astype(int); return z['v'].astype(float)+np.array(off,float),z['f'].astype(int),np.array([m.get(int(x),4) for x in range(l.max()+1)])[l]
bag=ld(A+'bag_up.npz',{0:2,1:3,2:4,3:5}); fl=ld(A+'flags_3d.npz',{0:0,1:1}); c=bag[0][bag[1]].mean(1); k=~((bag[2]==4)&(c[:,2]>FL+.3)); bare=(bag[0],bag[1][k],bag[2][k]); m={7:4,1:7}; N=lambda n,o=(0,0,0),col=None:(lambda g:(g[0],g[1],g[2] if col is None else np.where(g[2]==7,7,col)))(ld(C+n+'.npz',m,o))
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
W,H=800,760; I=Image.new('RGB',(3*W,2*(H+150)),'white'); D=ImageDraw.Draw(I); R='#E02020'; b=[-30,30,-20,30,62,119]
L=[(None,0,0,0,"Customer's picture",''),(st(bag,fl),0,4,b,'Old sticks: thin neck,','printed standing = weak'),(st(bare,fl,*[N(n) for n in('s1','s2','s3','s45')]),0,4,b,'NEW sticks: same front,','neck stronger, printed lying'),
 (st(N('s1',(0,9,0)),N('s2'),N('s3',(0,-9,0))),-38,16,[-34,14,-24,22,68,118],'Glue stick 1, 2 and 3 together,','flat on flat'),(st(bare,fl,N('s1',(0,0,24)),N('s2',(0,0,24)),N('s3',(0,0,24)),N('s45',(0,0,24))),-25,24,[-36,40,-24,26,58,142],'Old ones off at the blue floor.','New ones straight down, black foot'),(st(bare,fl,*[N(n) for n in('s1','s2','s3','s45')]),-32,22,[-34,36,-24,26,58,120],'Done: the feet hide inside','the rim of the bag')]
for i,(s,y,e,bb,a1,a2) in enumerate(L):
    X=(i%3)*W; Y=(i//3)*(H+150)
    if s is None: K=.2313; a=Image.open('projects/golf_manager_200/input/customer_art.jpg').convert('RGB'); w=60.; h=w*H/(W-16); zc=90.5; I.paste(a.crop((round(976-30.5/K),round(819-(zc+h/2)/K),round(976+29.5/K),round(819-(zc-h/2)/K))).resize((W-16,H),3),(X+8,Y+146))
    else: I.paste(s.shot(y,bb,W-16,H,elev=e,margin=.03),(X+8,Y+146))
    if i>2: D.ellipse((X+14,Y+30,X+94,Y+110),fill=R); D.text((X+54,Y+70),str(i-2),font=f(54),fill='white',anchor='mm')
    for j,t in enumerate((a1,a2)): D.text((X+(108 if i>2 else 24),Y+22+48*j),t,font=f(38),fill='black')
    D.rectangle((X+3,Y+3,X+W-3,Y+H+146),outline='#BBBBBB',width=3)
I.save(sys.argv[1],quality=90); print(I.size)
