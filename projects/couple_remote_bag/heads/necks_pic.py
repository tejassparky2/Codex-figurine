"""necks_pic.py : the printed necks ARE the necks of the figurine: size compared, and shown in the two bodies with and without heads -> renders/Necks-in-the-bodies.jpg"""
import sys, runpy; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, quick_render as Q, pics, seat
from PIL import Image, ImageDraw
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); tag,F=g['tag'],g['F']
def man(p): z=np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
for k,n in (('w','her'),('m','him')):
    a=man(f'projects/couple_remote_bag/heads/a1/w/p_neck_{n}.npz'); b=man(pics.D+k+'_neck.npz'); A,B=a.bounding_box(),b.bounding_box(); b=b.translate((A[0]-B[0],A[1]-B[1],A[2]-B[2])); print(n,'printed',[round(A[i+3]-A[i],2) for i in range(3)],'figurine',[round(B[i+3]-B[i],2) for i in range(3)],'different volume mm3',round((a-b).volume()+(b-a).volume(),3))
pics.pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#35C46A','#B9BDC4']
def scene(heads):
    P=[]
    for k in 'wm':
        P.append(pics.L(k+'_body')); v,f,l=pics.L(k+'_neck'); P.append((v,f,l if heads else np.full(len(l),5)))
        if heads: P.append(pics.L(k+'_head'))
    return pics.studio(pics.join(P))
W,H=1000,1300; box=(-46,48,-20,24,30,150); o=Image.new('RGB',(2*W+20,H+110),'white'); d=ImageDraw.Draw(o)
for i,h in enumerate((0,1)): o.paste(scene(h).shot(0,box,W,H,margin=.02,elev=8,fast=True),(i*(W+20),110)); d.text((i*(W+20)+W/2,55),('Your 2 printed necks (green)','With the heads on')[i],font=F(50),fill='black',anchor='mm')
o.save('projects/couple_remote_bag/renders/Necks-in-the-bodies.jpg',quality=93)
