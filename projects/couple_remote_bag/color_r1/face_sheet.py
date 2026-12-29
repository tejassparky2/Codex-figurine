import sys; sys.path[:0]=['scripts']
import cv2, numpy as np, quick_render as Q, npz_store
from PIL import Image, ImageDraw, ImageFont
A=cv2.cvtColor(cv2.imread('projects/couple_remote_bag/approved/couple_front.png'),cv2.COLOR_BGR2RGB); lip=A[1290:1310,470:560].reshape(-1,3); print('lip colour in the picture',np.median(lip,0)); Q.shine(.35); Q.whiten(); W=900; f=ImageFont.truetype('arialbd.ttf',36); I=[('Picture',Image.fromarray(cv2.resize(A[800:1480,330:1010],(W,W),interpolation=cv2.INTER_CUBIC)))]
for a in sys.argv[2:]:
    t,p,lp=a.split('|'); z=np.load(p); s=Q.Studio(z['v'].astype('f4'),z['f'].astype('i8'),z['l'].astype(int),['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1D11',lp],-1); I.append((t,s.shot(0,[-41,-5,-40,40,78,114],W,W,margin=.0,elev=3)))
o=Image.new('RGB',(len(I)*W,W+60),'white'); d=ImageDraw.Draw(o)
for k,(t,i) in enumerate(I): o.paste(i,(k*W,60)); d.text((k*W+20,10),t,fill='black',font=f)
o.save(sys.argv[1],quality=93); print(o.size)
