"""spring_seen.py : from which side is a piece of the spring still visible?  Counts spring pixels round both necks from 24 directions x 3 heights, heads standing straight."""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, pics
from PIL import Image
M=pics.couple(); s=pics.studio(M); T=[]
for k,b in (('HER',[-34,-8,-12,16,68,94]),('HIM',[14,42,-10,20,86,116])):
    for e in (-20,0,20):
        r=[]
        for y in range(-180,180,15): q=np.asarray(s.shot(y,b,500,500,1,elev=e,margin=.02,flat=True))[...,0]; r.append((q==6).sum()*(30/500)**2)
        print(k,'elev',e,' '.join(f'{y}:{v:.0f}' for y,v in zip(range(-180,180,15),r) if v>.3) or 'nothing seen')
I=[s.shot(y,b,600,600,elev=e,margin=.02,fast=True) for y,e,b in ((-60,0,[-34,-8,-12,16,68,94]),(-90,0,[-34,-8,-12,16,68,94]),(60,0,[-34,-8,-12,16,68,94]),(90,0,[-34,-8,-12,16,68,94]),(-30,0,[-34,-8,-12,16,68,94]))]; o=Image.new('RGB',(3000,600)); [o.paste(i,(k*600,0)) for k,i in enumerate(I)]; o.save(pics.D+'p_seen.jpg',quality=92)
