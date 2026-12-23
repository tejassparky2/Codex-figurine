"""pics_ready.py a|b : the PRINT pieces put together (v2, minimum split: man with the tile, 3 hand pieces, one base with books, mug and text) in the spool colours.  a = front + four sides, b = close-ups"""
import sys, numpy as np; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; import quick_render as Q; from shapes import COL; from PIL import Image, ImageDraw, ImageFont
J='projects/coder_six_arms_order55/ready/'; O='projects/coder_six_arms_order55/'; HEX=['#E6BAA8','#0E0E10','#FFFFFF','#7FB2E5','#01387B','#8C979D','#BB1D11','#0F7A4A','#1E8FD8','#FFCC33','#F1B3C0']; V,F,L=[],[],[]; n=0
def put(v,f,l):
    global n; v=v.astype(float); V.append(v); F.append(f.astype(np.int64)+n); L.append(l.astype(int)); n+=len(v)
z=np.load(J+'m3.npz'); l=z['l'].astype(int).copy(); l[l==5]=7; put(z['v']-np.array([0,0,1.]),z['f'],l)      # v2: the tile is part of him
for k in ('console','tablet','bag'):
    z=np.load(J+f'fit/{k}.npz'); v=z['v'].copy()
    v[:,2]-=1.
    v=v[z['f']].reshape(-1,3); put(v,np.arange(len(v)).reshape(-1,3),z['l'])
for c in ('black','white','jeans','yellow','green','pink','red'): z=np.load(J+f'p/e_{c}.npz'); v=z['v'][z['f']].reshape(-1,3)-np.array([0,12.,14.]); put(v,np.arange(len(v)).reshape(-1,3),np.full(len(v)//3,COL.index(c)))
S=Q.Studio(np.vstack(V),np.vstack(F),np.concatenate(L),HEX,-1); ft=ImageFont.truetype('arialbd.ttf',34)
def sheet(T,out,c):
    w,h=T[0][1].size; o=Image.new('RGB',(c*w,-(-len(T)//c)*(h+56)),'white'); d=ImageDraw.Draw(o)
    for i,(m,im) in enumerate(T): o.paste(im,(i%c*w,i//c*(h+56)+56)); d.text((i%c*w+18,i//c*(h+56)+8),m,fill='black',font=ft)
    o.save(out,quality=93); print(out,o.size)
box=lambda p,q: [p[0]-q,p[0]+q,p[1]-q,p[1]+q,p[2]-q,p[2]+q]
if sys.argv[1]=='a': sheet([(n_,S.shot(y,None,900,1000,elev=5)) for n_,y in (('Front',0),('His right',60),('Back',180),('His left',-60))],O+'Order55-Coder-PRINT-4sides.jpg',4)
else: sheet([(n_,S.shot(y,box(p,q),760,760,margin=.0,elev=e,fast=False)) for n_,y,e,p,q in (('Face',0,0,(0,-20,117),34),('Laptop',0,12,(0,-25,40),26),('Game console',0,0,(-41,10,103),21),('ChatGPT tile',0,0,(43,12,104),17),('Code screen',0,0,(-47,4,73),20),("Lay's",0,0,(50,5,71),20),('Books',0,8,(-46,-36,11),21),('Mug',0,6,(50,-36,9),17),('Base text',0,4,(0,-80,-7),50))],O+'Order55-Coder-PRINT-closeups.jpg',3)
