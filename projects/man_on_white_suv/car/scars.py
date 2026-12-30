"""scars.py : where the print supports of the two car halves touched, mapped into the car, and which glued part lies on such a rough place (within 1 mm)."""
import re,glob,numpy as np,sys; from scipy.spatial import cKDTree
J='projects/man_on_white_suv/'; W=J+'car/w/'; S=J+'car/sim/'; TRIM=dict(rear=1.25,front=.42); OUT={}
for k,g,c,dx,dy in (('rear',J+'ready/car/s_rear/re/plate_1.gcode',128,0,15),('front',J+'ready/car/s_f3/plate_1.gcode',135,5,30)):
    V=[np.load(f)['v'] for f in glob.glob(W+f'h_{k}_*.npz')]; lo=np.min([v.min(0) for v in V],0); hi=np.max([v.max(0) for v in V],0); off=np.array([(lo[0]+hi[0])/2+dx-c,(lo[1]+hi[1])/2+dy-c,lo[2]+TRIM[k]]); ft='';z=x=y=0.;Q=[]
    for l in open(g,errors='ignore'):
        if l[:1]==';':
            if l.startswith((';TYPE:','; FEATURE:')): ft=l.split(':',1)[1].strip().lower()
            elif l.startswith((';Z:','; Z_HEIGHT:')): z=float(l.split(':')[1])
        elif l[:3] in('G0 ','G1 '):
            p=dict(re.findall(r'([XYE])(-?[\d.]+)',l)); nx,ny=float(p.get('X',x)),float(p.get('Y',y))
            if ft.startswith('support') and float(p.get('E',0))>0 and z>.5: n=max(1,int(np.hypot(nx-x,ny-y)/.6)); t=np.linspace(0,1,n+1)[:,None]; Q.append(np.c_[(1-t)*[x,y]+t*[nx,ny],np.full(n+1,z)])
            x,y=nx,ny
    Q=np.vstack(Q)+off; b=np.load(S+k+'.npz'); T=b['v'][b['f']]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1); r=np.random.default_rng(0); i=r.choice(len(T),600000,p=a/a.sum()); u=r.random((len(i),2)); s=u.sum(1)>1; u[s]=1-u[s]; X=T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]); N=(n/a[:,None])[i]; d,_=cKDTree(Q).query(X,distance_upper_bound=.55,workers=-1); h=np.isfinite(d); w=a.sum()/2/len(i); OUT[k]=X[h]; print(k,'touched by supports: %.0f mm2 (looking down %.0f)'%(h.sum()*w,(h&(N[:,2]<-.3)).sum()*w)); np.save(S+f'scar_{k}.npy',X[h])
    for f in sorted(glob.glob(S+'*.npz')):
        m=re.split(r'[\\/]',f)[-1][:-4]
        if m in('front','rear','lo'): continue
        z_=np.load(f); T2=z_['v'][z_['f']]; a2=np.linalg.norm(np.cross(T2[:,1]-T2[:,0],T2[:,2]-T2[:,0]),axis=1); j=r.choice(len(T2),150000,p=a2/a2.sum()); u=r.random((len(j),2)); s=u.sum(1)>1; u[s]=1-u[s]; Y=T2[j,0]+u[:,:1]*(T2[j,1]-T2[j,0])+u[:,1:]*(T2[j,2]-T2[j,0]); dd,_=cKDTree(Y).query(X[h],distance_upper_bound=1.,workers=-1); q=np.isfinite(dd)
        if q.sum()*w>2: print('   %-10s lies on %.0f mm2 of support marks, gap there %.2f-%.2f mm, at'%(m,q.sum()*w,*np.percentile(dd[q],(5,95))),X[h][q].min(0).round(),X[h][q].max(0).round())
