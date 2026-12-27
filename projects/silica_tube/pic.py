"""scene_a.npz = tube closed, tube open, lid with its face to the viewer; scene_b.npz = a 1 kg spool with the tube in its hole."""
import numpy as np, trimesh, manifold3d as mf
D='projects/silica_tube/'; j,l,b=[np.load(D+k+'.npz') for k in('jar','lid','both')]
rot=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
def scene(name,items):
    V,F,L,n=[],[],[],0
    for v,f,lab,M,t,floor in items:
        v=v@M.T
        if floor: v=v-[0,0,v[:,2].min()]
        V.append(v+np.array(t)); F.append(f+n); L.append(np.full(len(f),lab) if np.isscalar(lab) else lab); n+=len(v)
    np.savez(D+f'w/{name}.npz',v=np.concatenate(V),f=np.concatenate(F),l=np.concatenate(L))
I=np.eye(3); rng=np.random.default_rng(1); s=trimesh.creation.icosphere(1,1.5); BV,BF=[],[]
for i in range(420):
    r=17.2*np.sqrt(rng.random()); a=rng.random()*6.283; BV.append(s.vertices*rng.uniform(.75,1.05)+[r*np.cos(a),r*np.sin(a),46.5+rng.random()*3]); BF.append(s.faces+i*len(s.vertices))
scene('scene_a',[(b['v'],b['f'],b['l'],I,(-62,0,0),1),(j['v'],j['f'],0,I,(0,0,0),1),(np.concatenate(BV),np.concatenate(BF),2,I,(0,0,0),0),(l['v'],l['f'],1,rot(np.radians(-78)),(62,0,0),1)])
c=lambda r,h:mf.Manifold.cylinder(h,r,r,160); hub=c(40,66)-c(26,70).translate((0,0,-2)); fl=lambda z:(c(100,2.5)-c(26,9).translate((0,0,-2))-sum((c(11,9).translate((68*np.cos(a),68*np.sin(a),-2)) for a in np.arange(6)*np.pi/3),mf.Manifold())).translate((0,0,z))
sp=hub+fl(0)+fl(63.5); fil=sum((c(82+.5*(i%2),1.75).translate((0,0,2.6+i*1.74)) for i in range(35)),mf.Manifold())-c(39,80)
g=lambda m:(lambda u:(u.vert_properties[:,:3].astype(float),u.tri_verts.astype(np.int64)))(m.to_mesh())
M=rot(np.pi/2); up=[0,0,100.]; tv=(b['v']+[0,-2.8,8.]) 
scene('scene_b',[(*g(sp),0,M,up,0),(*g(fil),3,M,up,0),(tv,b['f'],b['l'],M,up,0)])
