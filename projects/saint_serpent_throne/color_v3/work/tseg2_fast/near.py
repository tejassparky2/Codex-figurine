import sys,numpy as np; sys.path[:0]=['scripts']; import fragile_gate as fg
from pathlib import Path
B=Path('projects/saint_serpent_throne/color_v3/work/tseg2_fast'); V=np.load('projects/saint_serpent_throne/color_v3/work/tseg2/f_saint.npz')['v'].astype(float); r=np.radians(-70); R=np.array([[1,0,0],[0,np.cos(r),-np.sin(r)],[0,np.sin(r),np.cos(r)]])
for n in sys.argv[1:]:
    U=B/('slice_'+n); conv=fg.gcode_to_model(U,V); P=[]
    for t,zc,p in fg.parse_gcode(U/'plate_1.gcode'):
        if t.lower().startswith('support'):
            q=np.array(p[1:])[:,:2]
            for i in range(len(q)-1):
                k=max(2,int(np.hypot(*(q[i+1]-q[i]))/.3)+1); P.append(conv(np.c_[np.linspace(q[i],q[i+1],k),np.full(k,zc)]))
    d=np.vstack(P)@R.T-R@np.array([7.5,-19.5,48.9]); s=d[(d[:,2]<.12)&(d[:,2]>-.7)]; print(n,'nearest support %.2f mm sideways'%np.hypot(s[:,0],s[:,1]).min())
