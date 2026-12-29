"""apart.py [mm] : owner 29 Dec (red loop between her head and his raised arm): "Still his hand won't stop her head?"  Moves her away from him in the front picture (with base) and in the back picture,
then leans both heads in the picture until something touches.  150 mm = 1285 px of the 1024 px wide picture."""
import cv2, numpy as np, sys
J='projects/couple_remote_bag/art/'; NAME=sys.argv[2] if len(sys.argv)>2 else 'wobble'; TR='tripo' if NAME=='wobble' else 'tripo_long'; mm=150/1285.; S_=float(sys.argv[1]) if len(sys.argv)>1 else 6.0; o=cv2.imread(J+NAME+'_final.png'); k=o.shape[1]/1024; dx=int(round(S_/mm*k))
cut=cv2.imread(J+NAME+'_cut.png',-1); n,L=cv2.connectedComponents((cut[...,3]>40).astype('u1')); at=lambda x,y:L[int(y*k),int(x*k)]; wom=L==at(300,750); man=L==at(700,700); H,W=wom.shape
if L[int(750*k),int(300*k)]==L[int(700*k),int(700*k)]:      # still one piece (her hair near his sleeve): the free lane between them
    a_=(cut[...,3]>40).astype('u1'); n,L=cv2.connectedComponents(cv2.erode(a_,np.ones((5,5),'u1'))); wom,man=L==at(300,750),L==at(700,700); dw,dm=(cv2.distanceTransform((~q).astype('u1'),cv2.DIST_L2,5) for q in (wom,man)); near=(a_>0)&(np.minimum(dw,dm)<6); wom,man=near&(dw<=dm),near&(dm<dw)
yy=np.arange(H)[:,None]/k
# 1. clean base without shoes: top edge drawn as one smooth curve, colour by depth under the edge; then stretched to the left by the same distance
both=cv2.dilate((wom|man).astype('u1'),np.ones((int(9*k)|1,)*2,'u1'))>0; dark=(o.max(2)<130)&~both&np.broadcast_to(yy>1225,wom.shape)
y0,y1=int(1225*k),H; xs=np.arange(W); has=dark[y0:y1].any(0); free=has&~both[y0:int(1300*k)].any(0); top=np.where(has,dark[y0:y1].argmax(0)+y0,0).astype(float); xa,xb=np.flatnonzero(has)[[0,-1]]
top[xa:xb+1]=np.interp(np.arange(xa,xb+1),np.flatnonzero(free),top[free]); mid=(xs>xa+60*k)&(xs<xb-60*k); fit=np.polynomial.Polynomial.fit(xs[free&mid],top[free&mid],4); fill=mid&~free; top[fill]=fit(xs[fill]); top[mid]=cv2.GaussianBlur(top[None].astype('f4'),(0,0),14*k)[0][mid]; top=np.round(top)
base=np.full_like(o,255); D_=np.arange(H)[:,None]-top[None]; inside=(D_>=0)&(xs>=xa)&(xs<=xb); base[:]=o; base[(yy<1225).repeat(W,1)]=255; ab=(D_<0)&(xs>=xa)&(xs<=xb)&(yy>1225)&mid[None]&~both; base[ab]=255; good=inside&~both
depth=int(95*k); prof=np.stack([np.median(o[good&(D_>=q)&(D_<q+1)&mid[None]],0) if (good&(D_>=q)&(D_<q+1)&mid[None]).any() else [32,34,34] for q in range(depth)]); prof=cv2.GaussianBlur(prof.astype('f4'),(1,0) if 0 else (1,31),6)
q=both&(yy>1225); base[q&~inside]=255; ii=q&inside&(D_<depth); base[ii]=prof[D_[ii].astype(int)]; soft=cv2.GaussianBlur(base,(0,0),2.5*k); ed=cv2.dilate(ii.astype('u1'),np.ones((int(7*k)|1,)*2,'u1'))>0; ed&=inside&(D_>3*k); base[ed]=soft[ed]
RGT=int(24*k); sx=(xb-xa+dx)/(xb-xa); A=np.float32([[sx,0,xb*(1-sx)+RGT],[0,1,0]]); bg=cv2.warpAffine(base,A,(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
cv2.imwrite(J+NAME+'_bg.png',cv2.resize(bg,(1024,1535),interpolation=3))
# 2. him and her on it
out=bg.astype('f4'); gr=np.full_like(out,214)
for who,sh_ in ((man,RGT),(wom,RGT-dx)):
    al=np.where(cv2.dilate(who.astype('u1'),np.ones((7,7),'u1'))>0,cut[...,3]/255.,0).astype('f4'); M_=np.float32([[1,0,sh_],[0,1,0]]); al=cv2.warpAffine(al,M_,(W,H))[...,None]; w=cv2.warpAffine(o,M_,(W,H),borderValue=(255,255,255)); out=out*(1-al)+w*al; gr=gr*(1-al)+w*al
out=out.clip(0,255).astype('u1'); cv2.imwrite(J+TR+'_front.png',gr.clip(0,255).astype('u1')); cv2.imwrite(J+NAME+'_apart.png',out); cv2.imwrite(J+NAME+'_apart_1024.png',cv2.resize(out,(1024,1535),interpolation=3)); print('base wider by %.1f mm, %.0f %%'%(dx/k*mm,(sx-1)*100))
# 3. lean test in the picture
f=1024/W; g=lambda a:cv2.resize(a.astype('u1'),(1024,1535),interpolation=0)>0; W1,M1=g(wom),g(man); Y,X=np.mgrid[:1535,:1024]
hw=W1&(Y<662)&(X>160)&~((X<152+ (Y-600)*0)&(Y>600)); hw&=~((Y>598)&(X<164)); hm=M1&(X>585)&(Y<511); SEAM=650; GAP_=int(3.5/mm)
if NAME=='long': hw=W1&(Y<SEAM)&~((X<176)&(Y>598)&(X<150+(Y-600)*.35))
lo=lambda a:cv2.erode(a.astype('u1'),np.ones((3,3),'u1'))>0
def lean(head,rest,piv,name,shift=0):
    res=[]
    for s in (1,-1):
        for a in np.arange(.5,25.5,.5):
            R=cv2.getRotationMatrix2D((piv[0],piv[1]),-s*a,1); R[0,2]+=s*a/10*1.2/mm-shift; q=cv2.warpAffine(head.astype('u1'),R,(1024,1535),flags=0)>0      # the spring also lets the head move sideways: 1.2 mm at 10 deg
            if (q&rest).sum()>12: break
        else: a=25
        res.append(a)
    print(name,'can lean',res[0],'deg to the right,',res[1],'deg to the left (picture)')
sp=int(round(S_/mm)); bodyw=W1&~hw&~((Y>640)&(Y<680)&(X>300)&(X<385))&~((NAME=='long')&(Y<SEAM+GAP_)&(X>155+(Y-600)*.35)&~((Y>672)&(X>215)&(X<470))); bodym=M1&~hm&~((Y>505)&(Y<560)&(X>640)&(X<760))
for s,nme in ((0,'before'),(sp,'after ')):
    bw=np.roll(bodyw,-s,1); hw2=np.roll(hw,-s,1); lean(hw2,lo(bw|M1),(342-s,672),nme+' her head'); lean(hm,lo(bodym|np.roll(W1,-s,1)),(702,520),nme+' his head')
    d=cv2.distanceTransform((~M1).astype('u1'),cv2.DIST_L2,5); print('   ',nme,'smallest gap her head to him %.1f mm'%(d[hw2].min()*mm))
# 4. back picture: everything on her side of the free lane between the two moves to the right
import os
if not os.path.exists(J+NAME+'_back_gpt1.png'): print('no back picture yet'); sys.exit()
b=cv2.resize(cv2.imread(J+NAME+'_back_gpt1.png'),(1024,1535)); lab=cv2.cvtColor(b,cv2.COLOR_BGR2LAB).astype(int); c0=np.median(lab[1400:1500].reshape(-1,3),0); fg=(np.abs(lab-c0).max(2)>14).astype('u1'); n,Lb,St,_=cv2.connectedComponentsWithStats(fg); i1,i2=sorted(range(1,n),key=lambda i:-St[i,4])[:2]
hi,wo=(i1,i2) if St[i1,0]<St[i2,0] else (i2,i1); lane=np.full(1535,np.nan)
for y in range(1200):
    m_,w_=np.flatnonzero(Lb[y]==hi),np.flatnonzero(Lb[y]==wo)
    if len(w_): lane[y]=w_[0]-5
lane[1225:]=531; ok=~np.isnan(lane); lane=np.interp(np.arange(1535),np.flatnonzero(ok),lane[ok]).round().astype(int); out=b.copy()
out=cv2.copyMakeBorder(b,0,0,0,sp,cv2.BORDER_REPLICATE); bgc=cv2.GaussianBlur(np.stack([b[y,max(lane[y]-3,0):lane[y]].mean(0) for y in range(1535)])[:,None].astype('f4'),(1,61),0)
for y in range(St[wo,1]-3,1535):
    l=lane[y]; out[y,l+sp:]=b[y,l:]; out[y,l:l+sp]=bgc[y]
out=out[:,sp//2:sp//2+1024]      # both stay inside the picture
cv2.imwrite(J+NAME+'_back_apart.png',out)
S='C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/rc_ap.jpg'; a=cv2.imread(J+NAME+'_apart_1024.png'); s=cv2.resize(a[1200:1340,90:690],(1470,343),interpolation=3); T=cv2.resize(np.hstack([a,out]),None,fx=.72,fy=.72,interpolation=3); z=np.full((343,T.shape[1],3),255,'u1'); z[:,:1470]=s; cv2.imwrite(S,np.vstack([T,z]))
