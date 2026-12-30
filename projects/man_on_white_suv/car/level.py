"""level.py : thin parts that stand on a lower edge which slopes a little (side windows 1.1 deg, tail lights 0.6 deg) are turned in their own plane until that edge lies flat on the plate.  Shape unchanged.
Before (30 Dec, found by the layer pictures): the windows stood on 8 mm of 153, the lamps on 8 mm of 21, the rest of the edge began on layer 2 over nothing.  r_red.npz -> r_red2.npz, b_black.npz -> b_black3.npz"""
import numpy as np,trimesh; W='projects/man_on_white_suv/car/w/'
def level(src,out,big):
    z=np.load(W+src); v,f,l=z['v'].astype(float).copy(),z['f'],z['l']; m=trimesh.Trimesh(v,f,process=True); C=[c for c in m.split(only_watertight=False) if big(np.ptp(c.vertices,axis=0))]
    for c in C:
        lo,hi=c.bounds; s=((v>lo-.3)&(v<hi+.3)).all(1); p,_=trimesh.sample.sample_surface(c,200000,seed=1); k=np.linspace(lo[0],hi[0],61); x=(k[1:]+k[:-1])/2; h=np.array([np.percentile(p[(p[:,0]>=a)&(p[:,0]<=b),2],.4) for a,b in zip(k,k[1:])])-lo[2]
        best=max(((np.abs(h-(a*(x-lo[0])+b))<.03).sum(),a,b) for a in np.linspace(-.04,.04,321) for b in np.linspace(-.2,3.2,137)); t=np.arctan(best[1]); o=np.array([(lo[0]+hi[0])/2,0,0]); q=v[s]-o; q=np.stack([q[:,0]*np.cos(t)+q[:,2]*np.sin(t),q[:,1],-q[:,0]*np.sin(t)+q[:,2]*np.cos(t)],1); q[:,2]-=np.percentile(q[:,2],0); v[s]=q+o
        d=trimesh.Trimesh(v,f,process=False); a=d.area_faces*(np.isin(f,np.flatnonzero(s)).all(1)); g=a[(d.face_normals[:,2]<-.95)&(d.triangles_center[:,2]<.06)].sum(); print(out,'part',np.ptp(c.vertices,axis=0).round(1),'turned %.2f deg'%np.degrees(t),'| edge flat on the plate now %.0f mm2'%g)
    np.savez(W+out,v=v,f=f,l=l)
level('r_red.npz','r_red2.npz',lambda e:e[0]>20); level('b_black.npz','b_black3.npz',lambda e:e[0]>140 and e[2]>20)
