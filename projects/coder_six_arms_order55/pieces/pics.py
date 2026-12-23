"""pics.py : the pictures for the owner: approved | made, four sides, close-ups"""
import sys, numpy as np; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from scene import load, HEX; import quick_render as Q; from PIL import Image, ImageDraw, ImageFont
V,F,L=load(); L=L.copy(); L[L==5]=1; S=Q.Studio(V,F,L,HEX,-1); ft=ImageFont.truetype('arialbd.ttf',34); O='projects/coder_six_arms_order55/'
def sheet(T,out,c):
    w,h=T[0][1].size; o=Image.new('RGB',(c*w,-(-len(T)//c)*(h+56)),'white'); d=ImageDraw.Draw(o)
    for i,(m,im) in enumerate(T): o.paste(im,(i%c*w,i//c*(h+56)+56)); d.text((i%c*w+18,i//c*(h+56)+8),m,fill='black',font=ft)
    o.save(out,quality=93); print(out,o.size)
a=Image.open(O+'approved/order55_look_customer_approved.png').convert('RGB'); a.thumbnail((1200,1300)); b=Image.new('RGB',(1200,1300),'white'); b.paste(a,((1200-a.width)//2,(1300-a.height)//2))
sheet([('Approved by the customer',b),('3D model in our colours',S.shot(0,None,1200,1300,elev=4))],O+'Order55-Coder-r4-front.jpg',2)
sheet([(n,S.shot(y,None,900,1000,elev=5)) for n,y in (('Front',0),('His right',60),('Back',180),('His left',-60))],O+'Order55-Coder-r4-4sides.jpg',4)
box=lambda p,q: [p[0]-q,p[0]+q,p[1]-q,p[1]+q,p[2]-q,p[2]+q]; T=[]
for n,y,e,p,q in (('Face',0,0,(0,-20,118),34),('Face from his right',35,0,(0,-10,118),34),('Face from his left',-35,0,(0,-10,118),34),('Game console',0,0,(-41,10,104),21),('ChatGPT tile',0,0,(43,12,105),17),('Code screen',0,0,(-47,4,74),20),("Lay's",0,0,(50,5,72),20),('Books',0,8,(-46,-36,12),21),('Mug',0,6,(50,-36,10),17),('Base text',0,4,(0,-80,-7),50)): T.append((n,S.shot(y,box(p,q),760,760,margin=.0,elev=e,fast=False)))
sheet(T,O+'Order55-Coder-r4-closeups.jpg',3)
