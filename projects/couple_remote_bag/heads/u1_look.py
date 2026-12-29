"""u1_look.py : the two heads exactly as in the print file, from all sides -> u1/look.jpg (own check), renders/Heads-print-file.jpg (for the owner)"""
import sys; sys.path[:0]=['scripts']
import numpy as np, quick_render as Q
from PIL import Image
z=np.load('projects/couple_remote_bag/heads/u1/t0/n.npz'); Q.shine(.35); s=Q.Studio(z['v'].astype('f4'),z['f'].astype(np.int64),z['l'].astype(int),['#E6BAA8','#0E0E10','#FFFFFF','#BB1E10'],-1)
V=[(0,5),(30,5),(60,5),(90,5),(120,5),(150,5),(180,5),(-30,5),(-60,5),(-90,5),(-120,5),(0,-35),(180,-35),(0,-75),(0,50),(180,50)]; o=Image.new('RGB',(2400,1960),'white')
for i,(y,e) in enumerate(V): o.paste(s.shot(y,None,600,490,margin=.03,elev=e,fast=True),((i%4)*600,(i//4)*490))
o.save('projects/couple_remote_bag/heads/u1/look.jpg',quality=92); f=s.shot(0,None,1800,1300,margin=.04,elev=6); f.save('projects/couple_remote_bag/renders/Heads-print-file.jpg',quality=94)
