"""customer_pic.py MESH OUT LIP : whole couple + her face big, plain white, soft light, no writing (goes to the customer)"""
import sys; sys.path[:0]=['scripts']
import numpy as np, quick_render as Q, npz_store
from PIL import Image
Q.shine(.35); Q.whiten(); z=np.load(sys.argv[1]); s=Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1D11',sys.argv[3]],-1); a=s.shot(0,None,1150,1500,margin=.02,elev=4); b=s.shot(4,[-43,-1,-40,40,74,119],1150,1500,margin=.0,elev=3); o=Image.new('RGB',(2320,1500),'white'); o.paste(a,(0,0)); o.paste(b,(1170,0)); o.save(sys.argv[2],quality=94); print(o.size)
