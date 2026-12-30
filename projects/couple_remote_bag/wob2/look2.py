"""look2.py OUT : her new body and head from 6 sides, together as they will stand (his body beside, faint check of leaks)"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/couple_remote_bag/wob2']; import quick_render as Q,wob2 as q; from PIL import Image,ImageDraw,ImageFont
PAL=['#E6BAA8','#17171A','#FFFFFF','#01387B','#BB1D11']; L=lambda n:(lambda z:(z['v'].astype(float),z['f'],z['l'].astype(int)))(np.load(q.O+n+'.npz')); b=L('w_body'); h=L('w_head'); h=(h[0]-[q.HO['w'][0],q.HO['w'][1],0],h[1],h[2])
def st(G): V=np.vstack([g[0] for g in G]); c=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+c[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
A,B=st([b,h]),st([b]); W,H=560,760; I=Image.new('RGB',(4*W,2*H),'white'); full=[-56,4,-26,24,0,118]; top=[-44,2,-22,22,52,84]
for i,(s,yw,el,bx) in enumerate(((A,0,3,full),(A,40,3,full),(A,90,3,full),(A,180,3,full),(B,0,8,top),(B,-35,20,top),(B,180,10,[-44,2,-22,22,44,84]),(B,20,60,top))): I.paste(s.shot(yw,bx,W-6,H-6,elev=el,margin=.02),((i%4)*W+3,(i//4)*H+3))
I.save(sys.argv[1],quality=90); print(I.size)
