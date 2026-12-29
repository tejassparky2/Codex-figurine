"""her_face.py IN OUT : customer 29 Dec 20:36 "This looks very off. The girl looks nothing like the pictures".  Measured against the approved picture:
thinner lash line (the sculpted ridge was all black), slimmer brows without the raised slug, bags under the eyes and the smile folds taken down, the mouth outline ready for a lip colour (label 5, 'lips')."""
import sys, json, subprocess; sys.path[:0]=['scripts','scripts/auto','scripts/qa']
import numpy as np, npz_store, face_trace as FT, clay_smooth as CS
from spot_fix import ray, PX
from scipy import ndimage as ndi
import cv2
S='projects/couple_remote_bag/color_r1/'; W=S+'work/'; src,out=sys.argv[1:3]; PAL=open(S+'pal.txt').read().strip()
# 1 eyes: thin lash line, wing at the outer corner, nothing black above it
d=json.load(open(S+'eyes2.json')); d={k:d[k] for k in ('eWL','eWR')}
d['eWL'].update(lash=[.62,.46,.30],clear=1.15,keep_lash=False); d['eWR'].update(lash=[.30,.46,.62],clear=1.15,keep_lash=False); json.dump(d,open(S+'eyes3.json','w'))
subprocess.run([sys.executable,'scripts/auto/eye_cut.py',src,S+'s2',S+'eyes3.json',W+'_h0.npz','--pal',PAL],check=True)
z=dict(np.load(W+'_h0.npz')); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(np.int16); prot=z['protect'].astype(bool); K=np.load(S+'f1/points.npz'); M=json.load(open(S+'f1/views.json'))
P=lambda n,pts:[K[n+'_p'][int(y),int(x)] for x,y in pts]
def field(n,poly,up=4):                                # signed distance (mm) to a polygon drawn on a panel, - inside, for vertices that lie on the panel's visible surface
    m=M[n]; ppm=PX*up/(2*m['half']); G=PX*up; dv,r,u=ray(m['yaw'],m['elev']); u=u if u[2]>=0 else -u; at=np.array(m['at']); dep=cv2.resize(((K[n+'_p']-at)@dv).astype(np.float32),(G,G)); im=np.zeros((G,G),np.uint8); cv2.fillPoly(im,[np.round(np.array(poly,float)*up*16).astype(np.int32)],1,shift=4); im=im>0
    sd=ndi.gaussian_filter((ndi.distance_transform_edt(~im)-ndi.distance_transform_edt(im))/ppm,.03*ppm)
    def f(X,tol): q=X-at; x=(q@r/m['half']+1)/2*G-.5; y=(1-q@u/m['half'])/2*G-.5; t=q@dv; ok=(x>1)&(x<G-2)&(y>1)&(y<G-2); s=np.full(len(X),np.nan); k=np.flatnonzero(ok); k=k[np.abs(t[k]-ndi.map_coordinates(dep,[y[k],x[k]],order=1))<tol]; s[k]=ndi.map_coordinates(sd,[y[k],x[k]],order=1); return s
    return f
from scipy.interpolate import splprep,splev
def smooth(p,n=300,closed=False): t,_=splprep(np.array(p,float).T,s=len(p)*1.5,k=3); return np.stack(splev(np.linspace(0,1,n),t),1)
def paint(n,poly,lab,only,tol=.35):
    global V,F,L,prot
    f=field(n,poly); s=f(V,tol); s[np.abs(s)>.6]=np.nan; V,F,(L,prot),_=FT.cut_split(V,F,s,[L,prot]); c=V[F].mean(1); q=f(c,tol); m=(q<0)&np.isin(L,only); L[m]=lab; print('  painted',lab,int(m.sum()),'faces')
# 2 brows: 0.17 mm off each long side, then the clay slug flat
def comp(at):                                          # the black patch at this place only (never the hair beside it)
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    c=V[F].mean(1); q=np.flatnonzero((np.linalg.norm(c-at,axis=1)<7)&(L==1)); f=F[q]; n=len(V); g=sp.coo_matrix((np.ones(3*len(q)),(np.repeat(np.arange(len(q)),3),f.ravel())),(len(q),n)).tocsr(); k,lab=connected_components(g@g.T,False); i=np.linalg.norm(c[q]-at,axis=1).argmin(); return q[lab==lab[i]]
def slim(at,by):
    global V,F,L,prot
    c=V[F].mean(1); near=np.flatnonzero(np.linalg.norm(c-at,axis=1)<7); b=comp(at); vs=np.unique(F[b]); o=np.unique(F[near[L[near]==0]]); from scipy.spatial import cKDTree
    edge=np.intersect1d(vs,o); s=np.full(len(V),np.nan); s[vs]=by-cKDTree(V[edge]).query(V[vs])[0]; V,F,(L,prot),_=FT.cut_split(V,F,s,[L,prot]); c=V[F].mean(1); near=comp(at); dd=cKDTree(V[edge] if len(edge) else V[:1]).query(c[near])[0]; g=near[dd<by]; L[g]=0; print('  brow slimmer:',len(g),'faces')
brow=[(np.array([-31.8,-15.1,96.8]),[(20,95),(60,45),(140,18),(240,8),(330,2)]),(np.array([-20.3,-16.2,99.2]),None)]
c=V[F].mean(1)
for at in (np.array([-31.8,-15.1,96.8]),np.array([-20.3,-16.2,99.2])): slim(at,.24)
def brow_line(at):
    q=V[F[comp(at)]].mean(1); x=q[:,0]; b=np.linspace(np.percentile(x,3),np.percentile(x,97),7); return [q[np.abs(x-t)<.4].mean(0) for t in b]
for at in (np.array([-31.8,-15.1,96.8]),np.array([-20.3,-16.2,99.2])):
    try: V=CS.smooth_along(V,F,brow_line(at),r=1.0,feather=.8,wave=4.5)
    except Exception as e: print('brow clay',e)
# 3 bags under the eyes, smile folds (taken down, not away)
for n,p,r,fe,wv,k in (('eyeL',[(130,345),(185,385),(270,396),(350,370),(420,318)],.8,.8,4.5,.85),('eyeR',[(75,362),(140,390),(230,400),(320,384),(400,335)],.8,.8,4.5,.85),('foldL',[(318,300),(290,350),(262,400),(243,450)],.95,1.0,7.,.7),('foldR',[(110,300),(160,326),(212,364),(243,425),(250,480)],.95,1.0,7.,.7),('mouth',[(60,400),(140,440),(230,460),(330,455),(420,430)],.9,1.2,5.,.5)):
    V1=CS.smooth_along(V,F,P(n,p),r=r,feather=fe,wave=wv); V=V+k*(V1-V)
# 4 lips
upt=smooth([(12,283),(60,243),(130,216),(200,203),(262,186),(330,160),(400,155),(465,165),(505,175)]); upb=smooth([(505,182),(440,215),(330,250),(230,275),(120,285),(40,284),(12,285)]); lot=smooth([(14,284),(60,284),(120,290),(200,290),(300,275),(400,240),(470,205),(503,180)]); lob=smooth([(503,182),(488,240),(455,300),(400,352),(320,395),(235,408),(150,390),(80,350),(35,308),(14,287)])
paint('mouth',np.vstack([upt,upb]),5,[0]); paint('mouth',np.vstack([lot,lob]),5,[0])
# 5 black bits left on the old lash ridge, white or lip crumbs: the colour round them
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); kk=e[:,0]*len(V)+e[:,1]; fi=np.tile(np.arange(len(F)),3); o=np.argsort(kk,kind='stable'); a,b=fi[o[0::2]],fi[o[1::2]]
for rnd in range(8):
    s=L[a]==L[b]; N,cc=connected_components(sp.coo_matrix((np.ones(s.sum()),(a[s],b[s])),(len(F),len(F))),False); Sz=np.bincount(cc,A); C=V[F].mean(1); lim=np.where((C[:,1]<-9)&(C[:,2]>78)&(C[:,2]<104)&(C[:,0]<-10),.5,.05); m=Sz[cc]<lim
    if not m.any(): break
    w=np.zeros((N,7)); q=~s; np.add.at(w,(cc[a[q]],L[b[q]]),1); np.add.at(w,(cc[b[q]],L[a[q]]),1); L[m]=w.argmax(1)[cc[m]]
print('  crumb rounds',rnd,'patches',N,'black patches on her face',[round(float(x),1) for x in Sz[np.unique(cc[(L==1)&(C[:,1]<-9)&(C[:,2]>78)&(C[:,2]<104)&(C[:,0]<-10)])]])
z.update(v=V.astype(np.float32),f=F.astype(np.int32),l=L,protect=prot); z={k:z[k] for k in ('v','f','l','protect')}; np.savez(out,**z)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u=np.unique(e[:,0]*len(V)+e[:,1],return_counts=True)[1]; print('open edges',(u!=2).sum(),'faces',len(F))
