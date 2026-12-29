"""all_views.py : the couple as it will print, heads on, from 12 sides (level, from above, from below) + her head alone; for the last look at leaks and holes -> heads/w/av_1.jpg, av_2.jpg"""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q, pics
from PIL import Image
pics.pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#FF00FF','#B9BDC4']; Q.shine(.35)
A=[pics.L(k+n) for k in 'wm' for n in ('_body','_neck','_head')]; s=pics.studio(pics.join(A)); h=pics.studio(pics.L('w_head'))
def sheet(S,V,W,H,box,out): o=Image.new('RGB',(4*W,(len(V)+3)//4*H),'white'); [o.paste(S.shot(y,box,W,H,margin=.03,elev=e,fast=True),((i%4)*W,(i//4)*H)) for i,(y,e) in enumerate(V)]; o.save(out,quality=92)
sheet(s,[(0,5),(45,5),(90,5),(135,5),(180,5),(-135,5),(-90,5),(-45,5),(0,-30),(180,-30),(30,45),(-150,45)],520,620,None,pics.D+'av_1.jpg')
sheet(h,[(0,5),(45,5),(90,5),(135,5),(180,5),(-135,5),(-90,5),(-45,5),(0,-40),(120,-40),(-120,-40),(0,60)],520,620,None,pics.D+'av_2.jpg')
