"""pic_back.py : order 55 v5 all glued together (man n4, three pieces with pins, base v4), seen from behind, in the spool colours"""
import sys, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5']; from h1_palms import *; import quick_render as Q; from shapes import COL; from PIL import ImageFont
J='projects/coder_six_arms_order55/ready/'; HEX=['#E6BAA8','#0E0E10','#FFFFFF','#7FB2E5','#01387B','#8C979D','#BB1D11','#0F7A4A','#1E8FD8','#FFCC33','#F1B3C0']; V_,F_,L_=[],[],[]; n=0
def put(v,f,l):
    global n; V_.append(v.astype(float)); F_.append(f.astype(np.int64)+n); L_.append(l.astype(int)); n+=len(v)
z=np.load(J+'v5/n4.npz'); l=z['l'].astype(int).copy(); l[l==5]=7; put(z['v']-np.array([0,0,1.]),z['f'],l)
for k in ('console','tablet','bag'):
    R,t=B.pose(k); t=t-[0,0,3.]; q=np.load(J+f'v5/p/{k}.npz'); v=(q['v']@R.T+t)[q['f']].reshape(-1,3); put(v,np.arange(len(v)).reshape(-1,3),q['l'])
for c in ('black','white','jeans','yellow','green','pink','red'): q=np.load(J+f'p/e_{c}.npz'); v=q['v'][q['f']].reshape(-1,3)-np.array([0,12.,14.]); put(v,np.arange(len(v)).reshape(-1,3),np.full(len(v)//3,COL.index(c)))
S=Q.Studio(np.vstack(V_),np.vstack(F_),np.concatenate(L_),HEX,-1); ft=ImageFont.truetype('arialbd.ttf',38)
if 'fb' in sys.argv:          # front and back side by side
    A=[S.shot(y,None,1200,1300,elev=4) for y in (0,180)]; o=Image.new('RGB',(2420,1370),'white'); d=ImageDraw.Draw(o)
    for i,(im,n_) in enumerate(zip(A,('Front','Back'))): o.paste(im,(i*1220,70)); d.text((i*1220+24,14),n_,fill='black',font=ft)
    o.save('projects/coder_six_arms_order55/Order55-Coder-r6-front-back.jpg',quality=93); print(o.size); sys.exit()
a=S.shot(180,None,1300,1400,elev=4); w,h=a.size; o=Image.new('RGB',(w+650,h+60),'white'); d=ImageDraw.Draw(o); o.paste(a,(0,60)); d.text((24,10),'Back, everything glued',fill='black',font=ft)
for i,(y,n_) in enumerate(((135,'Back, one side'),(-135,'Back, other side'))): b=S.shot(y,None,640,700,elev=4); o.paste(b,(w+10,60+i*700)); d.text((w+24,64+i*700),n_,fill='black',font=ImageFont.truetype('arialbd.ttf',28))
o.save('projects/coder_six_arms_order55/Order55-Coder-r5-back-glued.jpg',quality=92); print(o.size)
