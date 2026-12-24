"""h1_palms.py IN.npz OUT.npz : the back of the four raised hands becomes one plain palm (owner 2026-12-24, two circles: "When front has fingers back should he plan palm proportions to fingers").
Our back picture for Tripo had four fingers behind as well, so every hand had fingers on both sides.  Behind the piece: one smooth rounded shape (convex hull of the back half of the hand, edges rounded 1 mm),
running out into the wrist.  Only material is ADDED, only behind the plane of the piece; thumb, front fingers and the slot of the piece stay."""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces','projects/coder_six_arms_order55/ready']; import npz_store, body_print as B
from scipy import ndimage as ndi; from scipy.spatial import cKDTree; from skimage.measure import marching_cubes; from PIL import Image, ImageDraw
mk=lambda v,f: M.Manifold(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C'))); h=.2; sm=lambda t: (lambda u:u*u*(3-2*u))(np.clip(t,0,1))
def grid(loc,X,Y,Z):
    G=np.zeros((len(X),len(Y),len(Z)),bool)
    for i,zz in enumerate(Z):
        im=Image.new('L',(len(X)*4,len(Y)*4),0); d=ImageDraw.Draw(im)
        for p in sorted(loc.slice(float(zz)).to_polygons(),key=lambda p:-abs(np.sum(p[:,0]*np.roll(p[:,1],1)-p[:,1]*np.roll(p[:,0],1)))): a=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)); d.polygon([(float((x-X[0])/h*4+2),float((y-Y[0])/h*4+2)) for x,y in p],fill=255 if a>0 else 0)
        G[:,:,i]=np.asarray(im.resize((len(X),len(Y)),Image.BOX)).T>127
    return G
sd=lambda g: ndi.distance_transform_edt(~g)*h-ndi.distance_transform_edt(g)*h
# x from .. to of the hand itself (fingers + back of the hand, no wrist), lowest y over the floor of the slot; read off a depth map of the back half
HAND={'console':(-9.5,4.9,-4.6),'tile':(-5.2,8.6,-4.0),'tablet':(-9.4,4.4,-4.2),'bag':(-4.6,6.9,-3.0)}
if __name__=='__main__':
    z=np.load(sys.argv[1]); V,F,L0=z['v'],z['f'].astype(np.int64),z['l'].astype(int); man=mk(V,F); new=man
    for k,(x0,x1,y0) in HAND.items():
        R,t=B.pose(k); t=t-[0,0,2.]; q=np.load(f'projects/coder_six_arms_order55/ready/p/{k}.npz')['v']; T=float(q[:,2].max()); fl=-float(np.ptp(q[:,1]))/2-.45; zb=-.2 if k!='tile' else -.35; loc=man.translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)])
        X=np.arange(x0-6,x1+6,h); Y=np.arange(fl+y0-4,fl+8,h); Z=np.arange(-11,3,h); G=grid(loc,X,Y,Z); A=G.copy(); A[:,:,Z>zb-.1]=False; A[X<x0]=A[X>x1]=False; A[:,Y<fl+y0]=False; A[:,Y>fl+5.2]=False
        lab,n=ndi.label(A); A=lab==1+np.argmax(np.bincount(lab.ravel())[1:]); s=A&~ndi.binary_erosion(A); i,j,l=np.nonzero(s); P=np.c_[X[i],Y[j],Z[l]]
        if k=='bag':          # thin behind the cushion (1.6 mm, the other hands 3.4-3.8): rounded sections x, top, bottom, back, as full as the other palms
            an=np.radians(np.arange(0,181,15)); P=np.vstack([P]+[np.c_[np.full(13,x_),fl+(a_+b_)/2+(a_-b_)/2*np.cos(an),-.35+(c_+.35)*np.sin(an)] for x_,a_,b_,c_ in ((-3.6,3.9,-2.5,-2.3),(-1.5,4.4,-2.8,-3.3),(1.5,4.4,-2.8,-3.5),(4.,3.9,-2.5,-3.2),(5.8,3.2,-2.0,-2.7),(6.8,2.4,-1.3,-1.7))])
        hull=M.Manifold.hull_points(np.array(P,np.float32))
        # carried on 3 mm to the front, so that rounding does not eat the edge at the slot
        lay=P[P[:,2]>zb-.45]; hull=M.Manifold.hull_points(np.array(np.vstack([P,lay+[0,0,3.]]),np.float32)); U=grid(hull,X,Y,Z)
        phi=ndi.gaussian_filter(sd(U),.7/h); c0=float(np.percentile(phi[s&(Z<-1.)[None,None,:]],98)) if k!='bag' else .12; phi=phi-c0
        # runs out at the wrist side and under the hand: the new skin dives into the old one instead of ending in a step
        wx=(X-x1 if k in('console','tablet') else x0-X)[:,None,None]; phi=phi+1.2*sm((wx+2.6)/2.6)+1.0*sm((Z[None,None,:]+.9)/1.0)*(Y<fl)[None,:,None]
        phi[[0,-1]]=1; phi[:,[0,-1]]=1; phi[:,:,[0,-1]]=1; v,f,_,_=marching_cubes(phi,0,spacing=(h,)*3); m=mk(v+[X[0],Y[0],Z[0]],f[:,::-1]); m=m if m.volume()>0 else mk(v+[X[0],Y[0],Z[0]],f); m=max(m.decompose(),key=lambda p:p.volume())
        m=m-M.Manifold.cube((80,40,40)).translate((-40,fl,zb)); m=m.transform(np.c_[R,t]); print(k,'raised',round(c0,2),'mm, added',round((m-man).volume(),1),'mm3'); new=new+m
    # bag: the little finger's end behind and under the bag was torn by the cushion: cut away from x 5.0 on and closed with one rounded cap (section at 5.0 -> 58 % of it at 7.9)
    k='bag'; x0,x1,y0=HAND[k]; R,t=B.pose(k); t=t-[0,0,2.]; fl=-float(np.ptp(np.load(f'projects/coder_six_arms_order55/ready/p/{k}.npz')['v'][:,1]))/2-.45; T4=np.c_[R,t]; ZF=2.6; loc=new.translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)])
    X=np.arange(3.6,5.0,h); Y=np.arange(fl-6,fl+6,h); Z=np.arange(-8,ZF+.01,h); G=grid(loc,X,Y,Z); i,j,l=np.nonzero(G); P=np.c_[X[i],Y[j],Z[l]]; sec=P[P[:,0]>4.7]; c=np.array([0,fl+.3,.2]); cap=[]
    for x,q in ((6.4,.93),(7.4,.76),(8.0,.45)): e=(sec-[0,c[1],c[2]])*q+[0,c[1],c[2]]; e[:,0]=x; cap.append(e)
    cap=np.vstack([sec]+cap); lo=M.Manifold.hull_points(np.array(cap,np.float32))
    box=M.Manifold.cube((8,11.4,ZF+8)).translate((5.0,fl-6,-8)); slot=M.Manifold.cube((40,30,6.2)).translate((-20,fl,-.2)); lo=(lo.trim_by_plane((0,0,-1),-ZF))-slot; new=(new-box.transform(T4))+lo.refine_to_length(.3).transform(T4)
    pr=new.decompose(); print(new.status(),'parts',[round(p.volume(),2) for p in pr][:5],'volume',round(man.volume()),'->',round(new.volume())); new=max(pr,key=lambda p:p.volume()); g=new.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts).astype(np.int64)
    d,i=cKDTree(V[F].mean(1)).query(v[f].mean(1)); l=L0[i].copy(); C=v[f].mean(1); nw=d>.02; near=nw&(np.abs(C[:,0])>22)&(C[:,2]>45)
    for k in HAND: R,t=B.pose(k); t=t-[0,0,2.]; p=(C-t)@R; x0,x1,y0=HAND[k]; q=np.load(f'projects/coder_six_arms_order55/ready/p/{k}.npz')['v']; fl=-float(np.ptp(q[:,1]))/2-.45; l[near&(p[:,2]<(-.2 if k!='tile' else -.3))&(p[:,0]>x0-2)&(p[:,0]<x1+2)&(p[:,1]>fl+y0-2)&(p[:,1]<fl+6)&(p[:,2]>-9)&(l!=3)]=0          # the new palm is skin, never the green of the tile
    print('new faces',int(nw.sum()),'their colours',{int(c):int((l[nw]==c).sum()) for c in np.unique(l[nw])}); np.savez(sys.argv[2],v=v.astype(np.float32),f=f.astype(np.int32),l=l.astype(np.int16))
