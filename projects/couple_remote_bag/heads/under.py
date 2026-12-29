"""under.py : both heads from below and behind the jaw, close: the wall round the neck hole must be skin in front, hair colour behind -> heads/w/under.jpg"""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import pics, quick_render as Q
from PIL import Image
pics.pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10','#FF00FF','#B9BDC4']; Q.shine(.35); o=Image.new('RGB',(2400,2400),'white')
for r,(n,b) in enumerate((('w_head',(-36,-8,-14,10,74,90)),('m_head',(12,42,-10,18,90,108)))):
    s=pics.studio(pics.L(n)); [o.paste(s.shot(y,b,600,600,margin=.02,elev=e,fast=True),((i%4)*600,(r*2+i//4)*600)) for i,(y,e) in enumerate(((120,-40),(-120,-40),(0,-50),(0,-80),(75,-20),(-75,-20),(40,-30),(-40,-30)))]
o.save(pics.D+'under.jpg')
