"""plates.py : after `car.py --split`: the print plates of the car.  k_front_*, k_rear_* = halves standing on their wheels side; b_* = black plate (wheels, floor, rails, bumper, all glass standing on its lower edge) + silver rims; r_* red bits, g_* silver bits."""
import numpy as np,glob,os,trimesh,manifold3d as mf; TRIM=dict(rear=1.25,front=.42)
W='projects/man_on_white_suv/car/w/'; sv=lambda n,v,f: np.savez(W+n,v=v,f=f,l=np.zeros(len(f),int)); ld=lambda n:(lambda z:(z['v'],z['f']))(np.load(W+n))
def split(v,f): return [(np.asarray(q.vertices),np.asarray(q.faces)) for q in trimesh.Trimesh(v,f,process=False).split(only_watertight=False)]
def put(L,q,x,y): v,f=q; c=v-[(v[:,0].min()+v[:,0].max())/2-x,(v[:,1].min()+v[:,1].max())/2-y,v[:,2].min()]; L.append((c,f)); return np.ptp(c,0).round(1)
def cat(L,n):
    v,f,k=[],[],0
    for a,b in L: v.append(a); f.append(b+k); k+=len(a)
    v=np.concatenate(v); sv(n,v,np.concatenate(f)); print(n,len(L),'parts',v.min(0).round(0),v.max(0).round(0))
def rx(v,a): c,s=np.cos(a),np.sin(a); return np.stack([v[:,0],v[:,1]*c-v[:,2]*s,v[:,1]*s+v[:,2]*c],1)
def rz(v,a): c,s=np.cos(a),np.sin(a); return np.stack([v[:,0]*c-v[:,1]*s,v[:,0]*s+v[:,1]*c,v[:,2]],1)
def upright(v,f):                                    # glass: turn it round x until its face stands upright, on its lower edge
    t=v[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); m=np.abs(n[:,1])+np.abs(n[:,2]); s=np.sign(n[:,2]+1e-9); y,z=(np.abs(n[:,1])).sum(),(np.abs(n[:,2])).sum(); best=min(np.radians(np.arange(-80,81,1.)),key=lambda a:np.abs(rx(n,a)[:,2]).sum()); u=rx(v,best); return u,f,np.degrees(best)
for nm in ('front','rear'):
    A={os.path.basename(f)[-5]:np.load(f) for f in sorted(glob.glob(W+f'h_{nm}_*.npz'))}; V=[z['v'] for z in A.values()]; lo=np.min([v.min(0) for v in V],0); hi=np.max([v.max(0) for v in V],0); print(nm,(hi-lo).round(1),{c:round(abs(np.einsum('ij,ij->i',z['v'][z['f'][:,0]],np.cross(z['v'][z['f'][:,1]],z['v'][z['f'][:,2]])).sum()/6000),2) for c,z in A.items()})
    for c,z in A.items():                            # the belly is trimmed flat (rear 1.25, front 0.42 mm, unseen between the wheels): 3000 mm2 stand on the plate instead of 90 (30 Dec, rule holds-plate)
        t=mf.Manifold(mf.Mesh((z['v']-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2+(30 if nm=='front' else 15),lo[2]+TRIM[nm]]).astype(np.float32),z['f'].astype(np.uint32))).trim_by_plane((0,0,1),0.); t=mf.Manifold.compose([q for q in t.decompose() if q.volume()>.05]); u=t.to_mesh(); sv(f'k_{nm}_{c}.npz',np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(np.int64))
B,S=[],[]; wb,ws=ld('w_1.npz'),ld('w_2.npz'); WB=split(*wb); ym=(wb[0][:,1].min()+wb[0][:,1].max())/2
for q in WB:
    c=q[0].mean(0); s=1 if c[0]>0 else -1; r=0 if c[1]<ym else 1; T=lambda v:np.stack([-s*v[:,2],v[:,1],s*v[:,0]],1); zv=T(q[0]); o=np.array([(zv[:,0].min()+zv[:,0].max())/2,(zv[:,1].min()+zv[:,1].max())/2,zv[:,2].min()]); d=[-92+58*((s<0)+2*r),-95,0]; B.append((zv-o+d,q[1]))
    for e in split(*ws):
        g=e[0].mean(0)
        if (g[0]>0)==(s>0) and (g[1]>ym)==(r==1): S.append((T(e[0])-o+d,e[1]))
f=ld('u_floor.npz'); put(B,f,-66,-10)
for i,q in enumerate(split(*ld('u_rail.npz'))): v=q[0]; s=1 if v[:,0].mean()>0 else -1; put(B,(np.stack([s*v[:,2],v[:,1],-s*v[:,0]],1),q[1]),0+i*12,-10)
a=ld('u_apron.npz'); put(B,(np.stack([a[0][:,0],-a[0][:,2],a[0][:,1]],1),a[1]),72,38)
for i,q in enumerate(split(*ld('i_glass_side.npz'))): put(B,(rz(q[0],np.pi/2),q[1]),-40,62+i*18)
u,f,d=upright(*ld('i_glass_rear.npz')); print('rear glass turned %.0f deg'%d,put(B,(u,f),72,-18))
v,f=ld('i_emblem2.npz'); put(S,(rx(v,-np.pi/2),f),112,92)
cat(B,'b_black.npz'); cat(S,'b_silver.npz')
R=[]; x=-40
for n in ('i_lamps.npz',):
    for q in split(*ld(n)): s=np.ptp(q[0],0); put(R,q,x+s[0]/2,0); x+=s[0]+8      # standing as in the car: least hanging edge (measured in 6 positions)
cat(R,'r_red.npz')
# U1 front plate also takes the mirrors (their colours are there anyway), the silver bar and the emblem
E={0:[],1:[],2:[]}; ms={c:ld(f'm_{c}.npz') for c in (0,1,2)}
for s,yy in ((-1,-22),(1,6)):
    vv=np.concatenate([ms[c][0][ms[c][0][:,0]*s>0] for c in ms]); o=[(vv[:,0].min()+vv[:,0].max())/2+82,(vv[:,1].min()+vv[:,1].max())/2-yy,vv[:,2].min()]
    for c in ms:
        for q in split(*ms[c]):
            if q[0][:,0].mean()*s>0: E[c].append((q[0]-o,q[1]))
v,f=ld('i_bar.npz'); put(E[2],(rz(v,np.pi/2),f),-67,-35); v,f=ld('i_emblem.npz'); put(E[2],(rx(v,-np.pi/2),f),-82,30)
for c in E: cat(E[c],f'e_{c}.npz')
# support blockers: nothing grows on the visible nose, tail and flanks (their ledges carry themselves); supports stay in the wheel arches, under the floor and under the spoiler
def boxes(n,L):
    v,f,k=[],[],0
    for a in L: q=trimesh.creation.box(bounds=np.array(a,float)-[0,0,TRIM[n[2:-4]]]); v.append(np.asarray(q.vertices)); f.append(np.asarray(q.faces)+k); k+=len(v[-1])
    sv(n,np.concatenate(v),np.concatenate(f))
boxes('x_front.npz',[((-62,-106,8.5),(62,-80,58)),((-62,-79.9,38.5),(-46,48,62)),((46,-79.9,38.5),(62,48,62)),((-62,-106,62),(62,48,93))])      # above the belt line nothing (at 0.16 mm layers supports grew into the window pockets)
boxes('x_rear.npz',[((-62,35,1.5),(62,56,64)),((-62,-80,38.5),(-46,34.9,62)),((46,-80,38.5),(62,34.9,62)),((-62,-80,62),(-29.5,26.5,86)),((29.5,-80,62),(62,26.5,86))])
for f in glob.glob(W+'k_front_*.npz')+[W+'x_front.npz']+glob.glob(W+'e_?.npz'): z=np.load(f); v=z['v'].copy(); v[:,0]-=5; f2=z['f']; z.close(); np.savez(f,v=v,f=f2,l=np.zeros(len(f2),int))      # 5 mm to the left: nothing in the front-right corner of the U1 plate
