"""face_compare.py MESH OUT : her face from the approved picture beside the model, same size, soft studio light"""
import sys; sys.path[:0]=['scripts']
import cv2, numpy as np, quick_render as Q, npz_store
from PIL import Image
A=cv2.cvtColor(cv2.imread('projects/couple_remote_bag/approved/couple_front.png'),cv2.COLOR_BGR2RGB); Q.shine(.35); Q.whiten(); pal='#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11'.split(','); z=np.load(sys.argv[1]); s=Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),pal,-1); W=1000
a=A[800:1480,330:1010]; a=cv2.resize(a,(W,W),interpolation=cv2.INTER_CUBIC); h=float(sys.argv[3]) if len(sys.argv)>3 else 0
I=[Image.fromarray(a),s.shot(0,[-41,-5,-40,40,78+h,114+h],W,W,margin=.0,elev=3),s.shot(-25,[-41,-5,-40,40,78+h,114+h],W,W,margin=.0,elev=3)]
o=Image.new('RGB',(3*W+40,W),'white'); [o.paste(i,(k*(W+20),0)) for k,i in enumerate(I)]; o.save(sys.argv[2],quality=93); print(o.size)
