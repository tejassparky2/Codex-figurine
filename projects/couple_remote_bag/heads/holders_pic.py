import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q
from PIL import Image, ImageDraw, ImageFont
D='projects/couple_remote_bag/heads/a1/w/'; V,F,n=[],[],0
for k in ('neck_her','neck_him','plug1','plug2','plug3','disc1','disc2','disc3','disc4','disc5','disc6','block'): z=np.load(D+f'p_{k}.npz'); V.append(z['v']); F.append(z['f']+n); n+=len(z['v'])
v,f=np.vstack(V),np.vstack(F); Q.whiten(); s=Q.Studio(v.astype('f4'),f.astype('i8'),np.zeros(len(f),int),['#E6BAA8'],-1); W,H=1700,1150; a=s.shot(18,None,W,H,margin=.12,elev=42); o=Image.new('RGB',(W,H+80),'white'); o.paste(a,(0,80)); d=ImageDraw.Draw(o); d.text((30,18),'Wobble-Holders-A1: the real small parts for the couple, printed standing like this',fill='black',font=ImageFont.truetype('arialbd.ttf',38)); o.save('projects/couple_remote_bag/heads/a1/Wobble-Holders-picture.jpg',quality=93)
