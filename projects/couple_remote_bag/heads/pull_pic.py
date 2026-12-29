"""pull_pic.py : pull the GLUED spring by hand -> renders/Test-pull-by-hand.jpg"""
import sys, runpy; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, manifold3d as mf, seat
g=runpy.run_path('projects/couple_remote_bag/heads/test_steps.py'); M,coil,arrow,shot,card,tag,hold,dk,F=[g[k] for k in ('M','coil','arrow','shot','card','tag','hold','dk','F')]
lie=lambda P:[(np.c_[v[:,2],v[:,1],-v[:,0]],f,l) for v,f,l in P]                  # axis lies to the right
P=lie([M(hold,0),coil(-seat.DEEP,1.05,1.75),M(dk,2,(0,0,.02))]); e=max(v[:,0].max() for v,_,_ in P)
P+=[arrow((-6,0,0),(-1,0,0),9,.9),arrow((e+2,0,0),(1,0,0),9,.9)]
W,H=1500,1050; o,d=card(shot(P,[-16,e+12,-7,7,-13,13],W,H-160,yaw=18,elev=14),7,'YES, pull. But pull the GLUED one:\n5 times, until it is about 4 cm long',W,H,top=160)
tag(d,300,870,'One hand holds\nthe HOLDER'); tag(d,1200,870,'Other hand pulls\nthe LAST RING'); o.save('projects/couple_remote_bag/renders/Test-pull-by-hand.jpg',quality=93)
