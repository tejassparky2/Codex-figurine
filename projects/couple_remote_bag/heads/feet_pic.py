import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import pics
from PIL import Image
s=pics.studio(pics.join([pics.L('w_body'),pics.L('m_body')])); I=[s.shot(y,b,800,620,elev=e,margin=.02,fast=True) for y,e,b in ((0,4,[-42,56,-30,30,0,40]),(180,4,[-42,56,-30,30,0,40]),(90,4,[-42,-2,-30,30,0,40]),(0,-55,[-42,56,-30,30,0,20]))]; o=Image.new('RGB',(1600,1240)); [o.paste(i,(k%2*800,k//2*620)) for k,i in enumerate(I)]; o.save(pics.D+'p_feet.jpg',quality=92)
