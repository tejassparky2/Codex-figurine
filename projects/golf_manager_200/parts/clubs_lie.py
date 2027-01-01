"""clubs_lie.py : the five golf sticks again, STRONG (owner 2 Jan 2027 "Gulf stick were too week they just snapping off": two necks broke: 3.6 mm round = 10 mm2, printed standing, so the layers lie across the neck).
Same front as before (outline, face, grooves of clubs.py).  Four flat pieces that print LYING on their backs without support: the layers run along the neck, neck 3.6 x 4.3 mm or deeper: stick 1, 2, 3 (glued face to face = the left block) and 4 + 5 on one foot.  The feet are black and hidden inside the rim of the bag; under them is room for a stub of 0.5 mm of the old sticks.
-> parts/c/s1,s2,s3,s45.npz (bag frame, z 0 = green; label 7 silver, 1 black), f*.npz (lying)"""
import os,numpy as np,manifold3d as mf; np.seterr(all='ignore'); J='projects/golf_manager_200/parts/'; M=mf.Manifold; CS=mf.CrossSection; os.makedirs(J+'c',exist_ok=True); NZ=mf.FillRule.NonZero
src=open(J+'clubs.py',encoding='utf-8').read().split('# strength, hidden')[0]; ns={}; exec(src,ns); O=ns['O']; C=ns['C']
z=np.load(J+'a/bag_up.npz'); bag=M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); w=np.load(J+'b/clubs.npz'); W=[M(mf.Mesh(w['v'].astype(np.float32),w['f'][w['l']==i].astype(np.uint32))) for i in range(5)]
FL=75.58; TOP=77.7; AIR=.3; box=lambda x0,y0,z0,x1,y1,z1:M.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))
# free floor inside the rim once the old sticks are off: the rim is an oval, so the hull of the hole is that oval
q=[np.asarray(c) for c in bag.slice(FL+1.).to_polygons()]; q=[c for c in q if .5*np.sum(c[:,0]*np.roll(c[:,1],-1)-c[:,1]*np.roll(c[:,0],-1))<-200][0]; oval=CS.hull_points([tuple(p) for p in q]).offset(-AIR-.1,mf.JoinType.Round); print('free floor',np.round(oval.bounds(),1),'%.0f mm2'%oval.area())
in_rim=M.extrude(oval,TOP-FL).translate((0,0,FL)); y0=[c[3] for c in C]; yb=[7.2,2.75,-1.75,2.2,2.2]
def stick(i,plane):
    m=O[i].trim_by_plane((0,0,1),FL); top=m.trim_by_plane((0,-1,0),-y0[i]); s0=m.rotate((90,0,0)).slice(y0[i]); run=lambda c,a,b:M.extrude(c,b-a+.01).translate((0,0,a-.01)).rotate((-90,0,0)); hb=min(y0[i]+2.6,plane)      # front half as before, then straight back; the head ends 2.6 mm behind its middle
    st=top+run(s0,y0[i],hb)
    if plane>hb+.01: st=st+run(s0^CS([[(-99,-85.),(99,-85.),(99,-60.),(-99,-60.)]],NZ),hb,plane)+M.batch_boolean([run(s0.offset(-k*.1,mf.JoinType.Round),hb+k*.1,min(hb+k*.1+.1,plane)) for k in range(int(round((plane-hb)/.1)))],mf.OpType.Add)      # shaft to the plate, head with a 45 degree back like a real iron
    for j,zt in {0:((1,89.5),(2,88.)),1:((2,88.),)}.get(i,()): st=st+run((O[j].trim_by_plane((0,0,1),FL).rotate((90,0,0)).slice(y0[j])^CS([[(-18.5,-zt),(99,-zt),(99,-60.),(-18.5,-60.)]],NZ)).offset(-.1,mf.JoinType.Round),(2.95,-1.55)[i],plane)      # filled behind the shafts in front of it (not seen from the front): more glue face, wider and stronger
    return st
def rimsec(h,o):      # the rim (and strap) at this height without the old sticks, grown by o
    c=bag.slice(h)
    for q_ in W: c=c-q_.slice(h).offset(.08,mf.JoinType.Round)
    return CS.compose([d for d in c.decompose() if d.area()>.3]).simplify(.02).offset(o,mf.JoinType.Round).simplify(.02)
LV=np.arange(FL+.12,TOP+2.4,.2); lay=lambda o:M.batch_boolean([M.extrude(rimsec(h,o),.21+.3*(h==LV[0])).translate((0,0,h-.1-.3*(h==LV[0]))) for h in LV if not rimsec(h,o).is_empty()],mf.OpType.Add); body=lay(0.); rim=lay(AIR)
def piece(ids,f):
    plane=yb[ids[0]]; st=M.batch_boolean([stick(i,plane) for i in ids],mf.OpType.Add); low=(st^box(-30,-30,FL-1,30,30,TOP))^in_rim; foot=in_rim^box(f[0],f[2],FL,f[1],plane,TOP); stub=M.batch_boolean([M.extrude(W[i].slice(FL+.6).offset(.3,mf.JoinType.Round),.55).translate((0,0,FL-.05)) for i in range(5)],mf.OpType.Add)
    sil=(st.trim_by_plane((0,0,1),TOP)+low)-stub; blk=(foot-low)-stub-rim; sil=sil-rim; whole=(sil+blk); return max(whole.decompose(),key=lambda c:c.volume()),sil,blk
P={'s1':piece([0],(-14,1.,2.95)),'s2':piece([1],(-14,1.,-1.55)),'s3':piece([2],(-14,1.,-10.4)),'s45':piece([3,4],(1.3,15,-10.4))}; TR=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
def arr(m): u=m.to_mesh(); return np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(int)
for k,(w_,a,b) in P.items():
    V,F_,L,n=[],[],[],0
    for m,c in((a,7),(b,1)): v,f=arr(m); V.append(v); F_.append(f+n); L.append(np.full(len(f),c)); n+=len(v)
    v=np.vstack(V); f=np.vstack(F_); np.savez(J+'c/%s.npz'%k,v=v,f=f,l=np.concatenate(L)); q=v@TR.T; q[:,2]-=q[:,2].min(); np.savez(J+'c/%s.npz'%k.replace('s','f',1),v=q,f=f,l=np.concatenate(L)); lie=w_.transform(np.c_[TR,[0,0,-q[:,2].min()]]) if False else w_.rotate((90,0,0)); bb=w_.bounding_box()
    print(k,'one piece %.0f of %.0f mm3'%(w_.volume(),a.volume()+b.volume()),'glue on the floor %.0f mm2'%w_.slice(FL+.02).area(),'flat on the plate %.0f mm2'%w_.rotate((90,0,0)).slice(bb[4]-.05).area(),'box',np.round(bb,1))
allp={k:p[0] for k,p in P.items()}; fl=np.load(J+'a/flags_3d.npz'); fg=M(mf.Mesh(fl['v'].astype(np.float32),fl['f'][fl['l']==0].astype(np.uint32))); K=list(allp)
for i,k in enumerate(K): print(k,'overlap bag %.3f rim gap %.2f'%((allp[k]^body).volume(),allp[k].min_gap(body,3)),'| poles %.3f gap %.2f'%((allp[k]^fg).volume(),allp[k].min_gap(fg,3)),'| others',[(j,round((allp[k]^allp[j]).volume(),3),round(allp[k].min_gap(allp[j],3),2)) for j in K[:i] if allp[k].min_gap(allp[j],3)<2])
for i,k in((0,'s1'),(1,'s2'),(2,'s3'),(3,'s45'),(4,'s45')):
    hs=np.arange(TOP+.3,TOP+22,.5); old_=[O[i].slice(h).area() for h in hs]; x0,x1=O[i].bounding_box()[0]-.2,O[i].bounding_box()[3]+.2; nw=[(allp[k].slice(h)^CS([[(x0,-20),(x1,-20),(x1,20),(x0,20)]],NZ)).area() for h in hs]; g=[(a,b) for a,b in zip(old_,nw) if a>1]; print('stick',i+1,'least section old %.1f -> new %.1f mm2'%(min(a for a,b in g),min(b for a,b in g)))
