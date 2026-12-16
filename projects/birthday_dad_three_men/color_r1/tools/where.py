import numpy as np,trimesh
d=np.load('projects/birthday_dad_three_men/color_r1/work/final_r1.npz'); print({k:(d[k].shape,d[k].dtype) for k in d.files})
v,f=d['v'],d['f']; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); a=np.linalg.norm(n,axis=1)/2; nz=n[:,2]/(2*a+1e-12); c=v[f].mean(1)
for h in (.05,.2,.5,.8,1,1.5,3): m=(c[:,2]<h)&(nz<-.5); print(h, round(a[m].sum(),1), round((a[m]*-nz[m]).sum(),1))
