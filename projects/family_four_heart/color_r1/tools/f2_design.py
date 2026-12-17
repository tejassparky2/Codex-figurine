"""family_four faces (from birthday_dad_three_men f2_design.py): designed eyes (opening from the CLAY eyeball, iris where the texture has it, catchlight upper right as the art,
upper lash), brows from the texture (dad grey), glasses rim from the clay relief.  Writes work/f2_shapes.npz + work/f2_design.jpg.
Method = kurta_boy_pixar clay_eye.py, on an orthographic front camera per head.  usage: f2_design.py IN.npz"""
import sys, json, numpy as np, cv2; from common import *
from scipy import ndimage as ndi
from qa_az import render as RD
PPM=50; HALF=13.0
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); rgb=z["frgb"]
E=RD.EmbreeIds(V,F)
HD={"boy":dict(c=HD["boy"],eyes=[(-3.8,-.9),(6.5,-3.2)],brow=1,rim=True,bb=[(-8,1,3.2,6.2),(4.2,11.5,-.5,4.3)]),
    "dad":dict(c=HD["dad"],eyes=[(-6.4,.4),(7.0,-.8)],brow=1,rim=False,bb=[(-12.5,-1,4.6,9.6),(2.4,12.6,2.6,9)]),
    "mom":dict(c=HD["mom"],eyes=[(-6.3,1.2),(5.9,.5)],brow=1,rim=False,bb=[(-10.4,-2.6,4.9,9.6),(1,11.2,3.4,9.2)]),
    "girl":dict(c=HD["girl"],eyes=[(-5.4,-1.8),(2.4,.9)],brow=1,rim=False,bb=[(-8.6,-5.9,1.5,4.2),(-3.2,5,4.1,6.8)])}
TR={("girl",0):[(-7.4,-1.95),(-7.1,-1.05),(-6.4,-.3),(-5.6,0),(-5,.1),(-4.3,-.1),(-3.8,-.7),(-3.4,-1.5),(-3.3,-2.1),(-3.5,-2.8),(-4,-3.4),(-4.8,-3.8),(-5.6,-3.8),(-6.5,-3.5),(-7.15,-2.85)]}   # traced on the clay (work/gz.jpg)
disk=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*PPM)+1,)*2)
op=lambda m,r: cv2.morphologyEx(m.astype("u1"),cv2.MORPH_OPEN,disk(r))>0
cl=lambda m,r: cv2.morphologyEx(m.astype("u1"),cv2.MORPH_CLOSE,disk(r))>0
di=lambda m,r: cv2.dilate(m.astype("u1"),disk(r))>0
sdf=lambda m: (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/PPM
big=lambda m,p=None: (lambda lb: lb==(np.bincount(lb[m]).argmax() if p is None else lb[p]) )(ndi.label(m)[0]) if m.any() else m
out={}; dbgs=[]; rep={}
for nm,h in HD.items():
    c=np.array(h["c"],float); ids,fr=RD.ortho(E,None,RD.view_dir(0,0),c,HALF,HALF,PPM); n=ids.shape[0]
    X,Z=np.meshgrid((np.arange(n)+.5)/PPM-HALF, HALF-(np.arange(n)+.5)/PPM)
    ok=ids>=0; t=V[F[np.clip(ids,0,None)]]; a=t[...,0,:]; nn=np.cross(t[...,1,:]-a,t[...,2,:]-a); ny=np.where(np.abs(nn[...,1])<1e-9,1e-9,nn[...,1])
    y=a[...,1]-(nn[...,0]*(X+c[0]-a[...,0])+nn[...,2]*(Z+c[2]-a[...,2]))/ny; y[~ok]=np.nan; del t,a,nn
    col=np.where(ok[...,None],rgb[np.clip(ids,0,None)],255).astype("u1"); lab=cv2.cvtColor(col.astype(np.float32)/255,cv2.COLOR_RGB2LAB)
    lab=np.stack([cv2.medianBlur(lab[...,i].astype(np.float32),5) for i in range(3)],-1)
    sk=np.median(lab[(np.hypot(X,Z-5.5)<1.5)],0); dE=np.linalg.norm(lab-sk,axis=-1); rp={"skin":sk.round(0).tolist()}
    rim=np.zeros_like(ok); keep=rim.copy(); core_=rim.copy()
    if h["rim"]:
        yh=np.nan_to_num(-y,nan=np.nanmin(-y)).astype(np.float32); s_=yh[::2,::2]; k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(.95*PPM/2)+1,)*2)
        rel=cv2.resize(s_-cv2.morphologyEx(s_,cv2.MORPH_OPEN,k),(n,n)); blu=(lab[...,2]<8)&(lab[...,1]<22)&(lab[...,0]>24)&(lab[...,0]<60)
        blu=op(blu,.2); lb_,_k=ndi.label(cl(blu,.3)); sz=np.bincount(lb_.ravel())/PPM**2; sz[0]=0; blu=(sz[lb_]>4)        # the irises / lashes are not blue blobs of 4 mm2
        poly=np.array([(-2.2,3.15),(-1,2.65),(0,2.0),(.6,1.25),(1.15,.45),(.5,-.2),(.1,.9),(-.6,1.7),(-2.2,2.4)]); pm=np.zeros(X.shape,"u1"); cv2.fillPoly(pm,[np.c_[(poly[:,0]+HALF)*PPM,(HALF-poly[:,1])*PPM].round().astype(np.int32)],1); blu|=pm>0   # nose-side corner, skin in the texture: traced on the clay
        rim=cl(blu|(di(blu,.35)&(lab[...,0]>33)&(rel>.25)&op(rel>.25,.15)),.35); rim=op(rim,.2); keep=di(rim,.15); core_=rim.copy(); np.save(W+"rel.npy",rel)
    SO=np.full(X.shape,-9.); SI=SO.copy(); SC=SO.copy(); SL=SO.copy()
    for j,(ex,ez) in enumerate(h["eyes"]):
        near=(np.abs(X-ex)<4.3)&(np.abs(Z-ez)<3.3)&~di(keep,.02)
        tex=near&((lab[...,0]>82)|(lab[...,0]<45)); tex=ndi.binary_fill_holes(cl(tex,.12)); tex=big(op(tex,.35))
        core=cv2.erode(tex.astype("u1"),disk(.4))>0; use=core&np.isfinite(y); Q=np.stack([X,np.nan_to_num(y),Z],-1)
        for it in range(8):
            P=Q[use]; A=np.c_[2*P,np.ones(len(P))]; s=np.linalg.lstsq(A,(P**2).sum(1),rcond=None)[0]; cen=s[:3]; Rr=np.sqrt(s[3]+(cen**2).sum())
            res=np.linalg.norm(Q-cen,axis=-1)-Rr; use=core&(np.abs(res)<max(.05,2.5*np.sqrt(np.mean(res[use]**2))))
        g=ndi.gaussian_gradient_magnitude(res,.05*PPM)*PPM
        for tr,tg in ((.16,.7),(.2,1.1),(.25,1.6),(.35,9)):         # small / turned eyes (girl) need a wider band
            ball=near&(np.abs(res)<tr)&(g<tg)&np.isfinite(y)&di(tex,.35); ball=ndi.binary_fill_holes(op(ball,.2)); ball=big(ball) if ball.any() else ball
            if ball.sum()>.8*tex.sum(): break
        print(nm,j,"tex mm2",round(tex.sum()/PPM**2,1),"clay mm2",round(ball.sum()/PPM**2,1),"band",tr,"R",round(float(Rr),2))
        if (nm,j) in TR:
            pm=np.zeros(X.shape,"u1"); poly=np.array(TR[nm,j]); cv2.fillPoly(pm,[np.c_[(poly[:,0]+HALF)*PPM,(HALF-poly[:,1])*PPM].round().astype(np.int32)],1); ball=pm>0
        # clay opening, per column top and bottom, smoothed
        cols=np.where(ball.any(0))[0]; top=np.array([Z[np.where(ball[:,q])[0][0],q] for q in cols]); bot=np.array([Z[np.where(ball[:,q])[0][-1],q] for q in cols])
        top=ndi.gaussian_filter1d(ndi.median_filter(top,int(.5*PPM),mode="nearest"),.3*PPM,mode="nearest"); bot=ndi.gaussian_filter1d(ndi.median_filter(bot,int(.5*PPM),mode="nearest"),.3*PPM,mode="nearest")
        T=np.interp(X[0],X[0][cols],top,left=-99,right=-99); B=np.interp(X[0],X[0][cols],bot,left=99,right=99)
        o=big(op((Z<T)&(Z>B),.15)); so=ndi.gaussian_filter(sdf(o),.1*PPM); o=so>0
        dark=o&(lab[...,0]<45); dark=big(op(dark,.3)); e=dark^ndi.binary_erosion(dark); far=sdf(o)>.35; px,pz=X[e&far],Z[e&far]
        for it in range(5):
            A=np.c_[2*px,2*pz,np.ones(len(px))]; s=np.linalg.lstsq(A,px**2+pz**2,rcond=None)[0]; ir0=np.sqrt(s[2]+s[0]**2+s[1]**2); rr=np.abs(np.hypot(px-s[0],pz-s[1])-ir0); kk=rr<max(.08,2*rr.std()); px,pz=px[kk],pz[kk]
        ix,iz=s[0]+(.18 if False else 0),s[1]; hgt=(T-B)[(T>-50)].max(); ir=max(.5*hgt,ir0)
        if (nm,j)==('girl',0): ix,iz,ir=-4.95,-1.75,1.6      # far eye, read off the texture
        si=ir-np.hypot(X-ix,Z-iz); cr=.30*ir; sc=cr-np.hypot(X-(ix+.42*ir),Z-(iz+.42*ir))
        # lash along the upper edge; taper to 0 at the nose corner
        cc=np.where(o.any(0))[0]; tx=X[0][cc]; tz=np.array([Z[np.where(o[:,q])[0][0],q] for q in cc]); ds=np.r_[0,np.cumsum(np.hypot(np.diff(tx),np.diff(tz)))]; u=ds/ds[-1]
        u=(1-u) if j==0 else u                                  # 0 = nose corner
        w=np.interp(u,[0,.22,.4,.5,.7,.9,1] if (nm,j)==('girl',0) else [0,.04,.2,.4,.7,.9,1],[0,0,.36,.5,.72,.74,.5]); w=ndi.gaussian_filter1d(w,len(w)*.04)   # heavier to the outer corner, as the clay lash
        mk=np.zeros(X.shape,bool); pr=np.c_[tx,tz][::2]; pw=w[::2]
        from scipy.spatial import cKDTree
        reg=di(o,1.0)&~o; ii=np.where(reg); d,q=cKDTree(pr).query(np.c_[X[ii],Z[ii]]); sl=np.full(X.shape,-9.); sl[ii]=pw[q]-d
        comb=(lab[...,0]<40)&(np.hypot(lab[...,1],lab[...,2])<38)&di(o,1.15)&~o&(Z>iz-.25*ir)&~di(keep,.02); comb=op(cl(comb,.06),.07); comb&=(X<ix-.2) if j==0 else (X>ix+.2); comb=ndi.binary_fill_holes(cl(comb,.12)); comb&=ndi.binary_propagation(comb&di(o,.5),mask=comb)
        low=Z<np.interp(X[0],tx,tz)[None]-.02; inr=(X>tx[0])&(X<tx[-1]); sl[inr&low&~o]=-9
        sl[o]=-.001
        sl=ndi.gaussian_filter(np.clip(np.where(o,.3,sl),-.6,.6),.04*PPM)   # runs under the opening so no skin hairline is left between them
        ir_=(si>0)&o; up=Z>iz+.15*ir; U=ir_|(di(o,.5)&~o&up&(np.abs(X-ix)<.8*ir)); fill=cl(U,.16)&up&~ir_; si=np.where(fill,np.maximum(si,.06),si)   # no white sliver between iris and upper lid
        wh=o&~(si>0); thin=wh&~op(wh,.24); ns=(X>ix) if j==0 else (X<ix); thin=((thin&~ns&(Z>iz-.2*ir))|(wh&~op(wh,.33)&ns))&di(si>0,.5); si=np.where(thin,np.maximum(si,.15),si)                     # white hooks under 0.5 mm do not print
        lb_,k_=ndi.label(o&~(si>0)&ns)
        for q in range(1,k_+1):
            if (lb_==q).sum()/PPM**2<1.3: si=np.where(lb_==q,np.maximum(si,.15),si)      # nose-side white nib
        si=ndi.gaussian_filter(np.clip(si,-1,1),.03*PPM)
        SO=np.maximum(SO,so); SI=np.where(so>-.3,np.maximum(SI,si),SI); SC=np.where(so>-.3,np.maximum(SC,sc),SC); SL=np.maximum(SL,np.where(di(o,1.1),sl,-9))
        rp["eye"+"RL"[j]]=dict(open_wh=[round(float(np.ptp(tx)),2),round(float(hgt),2)],iris=[round(float(ix),2),round(float(iz),2),round(float(ir),2)],tex_r=round(float(ir0),2),sphere_r=round(float(Rr),2))
    # brows
    L0=lab[...,0]; m=(dE>(30 if h["brow"]==1 else 22))&((L0<42) if h["brow"]==1 else (np.hypot(lab[...,1],lab[...,2])<42)); m&=~core_&~di(SO>0,.6)
    BR=np.zeros_like(ok); yh=np.nan_to_num(-y,nan=np.nanmin(-y)).astype(np.float32); s_=yh[::2,::2]; k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(1.5*PPM/2)+1,)*2)
    rb=cv2.resize(s_-cv2.morphologyEx(s_,cv2.MORPH_OPEN,k),(n,n)); pad=(rb>(.1 if nm=="girl" else .16))&~di(keep,.05)&~di(SO>0,.75)    # sculpted brow pad
    for (x0,x1,z0,z1) in h["bb"]:
        hl=(X<np.interp(-Z,[-10,-6.5,-4.9,-3.6],[7.2,9.05,9.95,10.65])) if nm=='mom' else True
        q=m&hl&(X>x0)&(X<x1)&(Z>z0)&(Z<z1); q=op(cl(q,.2),.22); q=big(q) if q.any() else q; pq=op(pad&hl&(X>x0-.6)&(X<x1+.6)&(Z>z0-.6)&(Z<z1+.4)&((lab[...,0]>30)|di(q,.3)),.15)&di(q,.9 if nm!='girl' else 2.2); print(nm,'brow tex',round(q.sum()/PPM**2,1),'clay',round(pq.sum()/PPM**2,1)); q=op(cl(q|pq,.15),.2); q=big(q) if q.any() else q; BR|=ndi.binary_fill_holes(q)
    if nm=="girl":      # near brow traced on the clay (eyegrid.jpg): relief there merges with the forehead
        pm=np.zeros(X.shape,"u1"); poly=np.array([(-2.1,4.6),(-2.15,5.4),(-.9,6.05),(.8,6.2),(2.4,5.9),(3.9,5.4),(5.0,4.75),(3.6,4.85),(2,5.1),(.4,5.2),(-.8,4.95),(-1.6,4.5)]); cv2.fillPoly(pm,[np.c_[(poly[:,0]+HALF)*PPM,(HALF-poly[:,1])*PPM].round().astype(np.int32)],1); BR&=X<-4; BR|=pm>0
    sb=ndi.gaussian_filter(np.clip(sdf(BR),-1.5,1.5),.18*PPM)
    sr=ndi.gaussian_filter(np.clip(sdf(rim),-1,1),.12*PPM) if rim.any() else np.full(X.shape,-9.)
    rp["brow_mm2"]=round((sb>0).sum()/PPM**2,1); rep[nm]=rp; print(nm,json.dumps(rp))
    for k_,s_ in (("O",SO),("I",SI),("C",SC),("L",SL),("B",sb),("G",sr),("K",keep.astype(float))): out[nm+"_"+k_]=s_.astype(np.float32)
    out[nm+"_y"]=y.astype(np.float32); out[nm+"_c"]=c
    P=np.array([[230,186,168],[20,20,22],[244,244,242],[1,56,123]],"u1"); sh=np.clip(.45+.55*np.abs(np.gradient(ndi.gaussian_filter(np.nan_to_num(y),2))[1]*0+1),0,1)
    d_=np.zeros(X.shape,int); d_[sb>0]=h["brow"]; d_[SL>0]=1; d_[SO>0]=2; d_[(SO>0)&(SI>0)]=1; d_[(SO>0)&(SI>0)&(SC>0)]=2; d_[sr>0]=3; ov=col.copy()
    for s_,q in ((SO,(0,255,0)),(SI,(0,255,255)),(SC,(255,0,255)),(SL,(255,0,0)),(sb,(0,0,255)),(sr,(255,0,255))): b=(s_>0); ov[ndi.binary_dilation(b^ndi.binary_erosion(b))]=q
    hs=ndi.gaussian_filter(np.nan_to_num(y,nan=0),1.2); gz,gx=np.gradient(hs); gr=np.clip(150+gx*260-gz*160,30,255).astype("u1"); gr=np.repeat(gr[...,None],3,-1)
    for s_,q in ((SO,(0,200,0)),(SL,(255,0,0)),(sb,(0,0,255)),(sr,(255,0,255))): b=(s_>0); gr[ndi.binary_dilation(b^ndi.binary_erosion(b))]=q
    dbgs.append(np.hstack([gr,ov,P[d_]]))
np.savez(W+"f2_shapes.npz",ppm=PPM,half=HALF,**out); json.dump(rep,open(W+"f2_design.json","w"),indent=1)
cv2.imwrite(W+"f2_design.jpg",np.vstack(dbgs)[::2,::2,::-1])
