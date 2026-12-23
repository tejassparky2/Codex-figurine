import sys, numpy as np; sys.path.insert(0,'scripts'); import npz_store, quick_render as Q
from PIL import Image, ImageDraw, ImageFont
z=np.load('projects/coder_six_arms_order55/intake/mesh.npz'); V,F=z['v'].astype(np.float32),z['f'].astype(np.int64); c=z['rgb'].astype(float); c=(c*255 if c.max()<=1 else c)[:,:3]; c=c[F].mean(1) if len(c)==len(V) else c
P=['#E8A878','#141414','#F4F3F0','#86ACEE','#16205C','#5A5A60','#D81E1E','#128552','#1E90E8','#B5503C','#8A5A44']; T=np.array([[int(h[i:i+2],16) for i in(1,3,5)] for h in P],float)
T[0]=(248,158,82); T[3]=(140,175,255); T[4]=(16,20,80); T[6]=(250,10,10)       # what the texture really has
l=((c[:,None]-T[None])**2).sum(2).argmin(1); P[9]=P[10]=P[0]
S=Q.Studio(V,F,l,P,-1); C=Q.Studio(V,F,np.zeros(len(F),int),['#C9C9C6'],-1); ft=ImageFont.truetype('arialbd.ttf',30); W,H=760,900
o=Image.new('RGB',(4*W,2*H+90),'white'); d=ImageDraw.Draw(o)
for k,(t,y) in enumerate((('Front',0),('His right side',60),('Back',180),('His left side',-60))):
    o.paste(S.shot(y,None,W,H,fast=False),(k*W,45)); o.paste(C.shot(y,None,W,H,fast=False),(k*W,H+90)); d.text((k*W+20,6),t,fill='black',font=ft)
o.save('projects/coder_six_arms_order55/Order55-Coder-3D-model-v1.jpg',quality=92); print(o.size)
