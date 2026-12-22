"""cuts.py OUT.png MOM.npz BOYARM.npz : cross-sections of both joints (mom yellow, boy's new arm red, boy orange, dad brown, dark = air), 40 px/mm"""
import sys,numpy as np, arm_pieces as A
from PIL import Image, ImageDraw
def load(f): z=np.load(f); return z['v'].astype(float),z['f'].astype(np.int64)
S={'mom':(load(sys.argv[2]),(235,200,60)),'arm':(load(sys.argv[3]),(220,60,60)),'boy':(tuple(np.asarray(q) for q in A.PARTS['boy'][:2]),(250,160,60)),'dad':(tuple(np.asarray(q) for q in A.PARTS['dad'][:2]),(120,80,60))}
G=A.G; T=[]
def cut(box,ax,vals,parts,t):
    g=A.Grid(box); o={k:g.inside(S[k][0][0].astype(float),S[k][0][1].astype(np.int64)) for k in parts}
    for v in vals:
        i=int(round((v-box[2*ax])/G)); im=None
        for k in parts:
            m=np.take(o[k],i,axis=ax); im=np.zeros(m.shape+(3,),'u1')+30 if im is None else im; im[m]=S[k][1]
        im=np.flipud(im.transpose(1,0,2)); I=Image.fromarray(im).resize((int(im.shape[1]*G*28),int(im.shape[0]*G*28)),0); ImageDraw.Draw(I).text((4,4),f'{t} {"xyz"[ax]}={v}',fill=(255,255,255)); T.append(I)
cut((-20,6,8,27,68,92),0,(-15,-10,-6,-4,-1,3),('dad','mom'),'mom'); cut((-20,6,8,27,68,92),2,(76,78,80,82),('dad','mom'),'mom')
cut((-38,-4,0,24,56,78),2,(62,64,66,68,70),('dad','boy','arm'),'boy'); cut((-38,-4,0,24,56,78),0,(-34,-32,-30,-28,-24),('dad','boy','arm'),'boy')
W=2000;x=y=h=0;pos=[]
for I in T:
    if x+I.width>W: x=0;y+=h+8;h=0
    pos.append((x,y));x+=I.width+8;h=max(h,I.height)
o=Image.new('RGB',(W,y+h),'white')
for I,p in zip(T,pos): o.paste(I,p)
o.save(sys.argv[1]); print(o.size)
