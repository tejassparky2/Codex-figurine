import sys,numpy as np,math; sys.path[:0]=['scripts']
import change_reduce as CR
d=np.load('projects/krishna_flute_seated/ready4/new.npz'); V=d['v'].astype(float); F=d['f'].astype(np.int64); N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); a=np.linalg.norm(N,axis=1); N/=np.maximum(a,1e-12)[:,None]
rd=CR.IdRenderer(V,F,3072); D=[]
for el,k in ((-15,12),(0,20),(20,20),(45,14),(70,6)):
    for y in np.arange(k)*2*np.pi/k: D.append([math.sin(y)*math.cos(math.radians(el)),-math.cos(y)*math.cos(math.radians(el)),math.sin(math.radians(el))])
c=np.zeros(len(F),np.int32)
for v in np.array(D):
    m=np.zeros(len(F),bool); m[rd.ids(v)]=True; i=np.flatnonzero(m); c[i[np.abs(N[i]@v)>.2]]+=1
np.savez('projects/krishna_flute_seated/ready4/vis.npz',c=c,n=len(D)); print('views',len(D),'never seen',(c==0).mean().round(3),'area share never',(a[c==0].sum()/a.sum()).round(4))
