import numpy as np
import r1i_lib as RL
from r1i_lib import hc
from h_common import r1e, rv, ffcam
who="groom"; z=hc.load(who, RL.WORK/"groom_i5.npz"); fr=np.load(RL.WORK/"groom_i5_frame.npy")
z=dict(z); L=z["l"].copy(); L[fr & (L==1)]=3; z["l"]=L
o,eu,ev,en,_=hc.frame(who)
c=ffcam.cam(o,eu,ev,en,(1.5,1.6),2.0,600,yaw=0,elev=0,fov_deg=4.0)
c2=ffcam.cam(o,eu,ev,en,(-1.5,1.6),2.0,600,yaw=0,elev=0,fov_deg=4.0)
lk=hc.look(z)
r1e.row([rv.label(ffcam.shot(lk,c,mode="flat"),"frame mask = gold (L inner)"),rv.label(ffcam.shot(lk,c2,mode="flat"),"frame mask = gold (R inner)"),rv.label(ffcam.shot(lk,c,mode="grey"),"grey")]).save("work/diag_frame_mask.png")
