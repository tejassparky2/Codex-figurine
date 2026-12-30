"""way_in.py NAME : does the man (man_seat_NAME.npz) slide onto the finished car, along which way, and how much air is left at rest?"""
import sys,json,numpy as np,manifold3d as mf; J='projects/man_on_white_suv/'; n='_'+sys.argv[1]; Q=json.load(open(J+f'seat{n}.json')); T=np.array([0,Q['ty'],Q['tz']])
z=np.load(J+f'color_r1/work/man_seat{n}.npz'); m=mf.Manifold(mf.Mesh((z['v']+T).astype(np.float32),z['f'].astype(np.uint32))); C=mf.Manifold.batch_boolean([(lambda c:mf.Manifold(mf.Mesh(c['v'].astype(np.float32),c['f'].astype(np.uint32)))^mf.Manifold.cube((90,75,130)).translate((-45,-20,0)))(np.load(J+f'car/w/c_{k}.npz')) for k in ('white','black','silver','orange')],mf.OpType.Add)
print('at rest %.3f mm3'%(m^C).volume(),'air %.2f mm'%m.min_gap(C,1.))
for a in (0,20,40,60,80,90): d=np.array([0,-np.sin(np.radians(a)),np.cos(np.radians(a))]); print('lifted off, %2d deg to the front:'%a,[round((m.translate(tuple(d*s))^C).volume(),1) for s in (.3,1,2,4,8,16)])
