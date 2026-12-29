import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, pics
from PIL import Image
s=pics.studio(pics.L('w_body')); I=[s.shot(y,[-38,-4,-14,22,44,84],700,900,margin=-.02,elev=e,fast=True) for y,e in ((180,0),(140,10),(220,10),(180,50))]; h=pics.studio(pics.L('w_head')); I+=[h.shot(y,None,700,900,elev=e,fast=True) for y,e in ((0,-15),(0,-60),(60,-30),(180,0))]
o=Image.new('RGB',(2800,1800)); [o.paste(i,(k%4*700,k//4*900)) for k,i in enumerate(I)]; o.save(pics.D+'r_w.jpg',quality=92)
