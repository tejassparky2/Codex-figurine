"""touch.py GCODE PROJECT.3mf OUT.jpg : where the supports touch the part (support or interface directly under a down-facing triangle), painted red on the part."""
import re,sys,zipfile,numpy as np; sys.path[:0]=['scripts','scripts/qa']; from scipy.spatial import cKDTree; import quick_render as Q; from PIL import Image,ImageDraw
g,p,out=sys.argv[1:4]; z=zipfile.ZipFile(p); s=z.read([n for n in z.namelist() if n.startswith('3D/Objects/')][0]).decode(); it=[float(x) for x in re.search(r'<item[^>]*transform="([^"]+)"',z.read('3D/3dmodel.model').decode()).group(1).split()][9:12]
V=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s),float)+it; T=np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"',s),int)
P=[];typ='';x=y=0.;zz=0.
for l in open(g,errors='ignore'):
    if l.startswith('; FEATURE:'): typ=l[10:].strip()
    elif l.startswith('; Z_HEIGHT:'): zz=float(l[11:])
    elif l.startswith('G1'):
        m={k:float(v) for k,v in re.findall(r'([XYE])(-?[\d.]+)',l.split(';')[0])}; nx,ny=m.get('X',x),m.get('Y',y)
        if m.get('E',0)>0 and typ.startswith('Support'):
            n=max(2,int(np.hypot(nx-x,ny-y)/.2)); t=np.linspace(0,1,n); P.append(np.c_[x+(nx-x)*t,y+(ny-y)*t,np.full(n,zz)])
        x,y=nx,ny
P=np.concatenate(P); t=V[T]; c=t.mean(1); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); A=np.linalg.norm(n,axis=1)/2; n/=2*A[:,None]+1e-12
K=cKDTree(P[:,:2]); hit=np.zeros(len(T),bool)
for i in np.flatnonzero(n[:,2]<-.15):
    q=P[K.query_ball_point(c[i,:2],.35)]; d=c[i,2]-q[:,2]; hit[i]=len(q)>0 and ((d>-.05)&(d<.34)).any()
print('touched mm2, both arms:',round(A[hit].sum(),1),' of down-facing',round(A[n[:,2]<-.15].sum(),1))
k=c[:,0]<c[:,0].mean(); u,i=np.unique(T[k].ravel(),return_inverse=True); v=V[u]; f=i.reshape(-1,3); v=v-[v[:,0].mean(),v[:,1].mean(),v[:,2].min()]
S=Q.Studio(v.astype('f4'),f,hit[k].astype(int),['#DEA485','#E01010'],-1); o=Image.new('RGB',(4*480,2*480),'white')
for j,(a,e) in enumerate(((0,-80),(180,-60),(90,-30),(-90,-30),(0,80),(0,20),(180,20),(90,20))): o.paste(S.shot(a,None,480,480,elev=e,fast=True),(j%4*480,j//4*480)); ImageDraw.Draw(o).text((j%4*480+6,j//4*480+4),f'yaw {a} elev {e}',fill='blue')
o.save(out,quality=92); np.savez(out[:-4]+'.npz',hit=hit[k])
