"""pic_brace.py : customer's picture | front with the back plate | from behind, plate held off and glued on"""
import sys; sys.path[:0]=['scripts']; import numpy as np,quick_render as Q; from PIL import Image,ImageDraw,ImageFont; J='projects/golf_manager_200/'; A=J+'parts/a/'
C=['#01387B','#8D4931','#A9B1B5','#E8B923','#17171A','#4C2C21']
def st(off):
    P=[]; 
    for f,o,mp in((J+'parts/b/bag.npz',(0,0,4.35),[0,1,2,3]),(J+'parts/b/foot.npz',(0,0,0),[4]*8),(A+'flags_3d.npz',(0,0,0),[3,5]),(A+'brace_up.npz',(0,off or 0,0),[3])):
        if off is None and 'brace' in f: continue
        z=np.load(f); P.append((z['v'].astype(float)+o,z['f'].astype(int),np.array(mp)[z['l'].astype(int)]))
    n=np.cumsum([0]+[len(p[0]) for p in P]); return Q.Studio(np.vstack([p[0] for p in P]).astype('f4'),np.vstack([p[1]+n[i] for i,p in enumerate(P)]),np.concatenate([p[2] for p in P]),C,3)
Q.shine(.3); F=ImageFont.truetype('arialbd.ttf',38); I=Image.new('RGB',(3000,1180),'white'); D=ImageDraw.Draw(I); bx=[-30,88,-20,20,62,180]; S0=st(None); S1=st(0); S2=st(26)
for i,(t,s,y,e) in enumerate((('Front without the plate',S0,0,4),('Front with the plate',S1,0,4),('From behind: push it on here',S2,215,14))):
    b=bx if i<2 else [-45,60,-20,60,62,180]; I.paste(s.shot(y,b,990,1090,elev=e,margin=.02),(i*1000+5,85)); D.text((i*1000+500,44),t,font=F,fill='black',anchor='mm')
I.save(J+'renders/Golf-flags-back-plate.jpg',quality=92)
