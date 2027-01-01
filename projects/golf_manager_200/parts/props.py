"""props.py : trophy cup + plate, red flag, basket + handle, balls, club lying on a flat back: sizes read off the customer's picture, every piece prints without support and glues flat.  All pieces z up, flat side on z 0.
-> parts/a/pr_<name>.npz ; pr_all.npz = everything on its place on the base (labels = scene.py colours)"""
import sys,json; sys.path[:0]=['scripts']; import numpy as np,manifold3d as mf; J='projects/golf_manager_200/'; A=J+'parts/a/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(96); pl=json.load(open(A+'place.json')); T=pl['top']-pl['deep']; NZ=mf.FillRule.NonZero
def curve(P,n=10):      # smooth line through points (Catmull-Rom)
    P=np.array(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for i in range(1,len(Q)-2):
        for t in np.linspace(0,1,n,endpoint=False): a,b,c,d=Q[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack([o,P[-1]])
def lathe(prof): return M.revolve(CS([np.array(prof)],NZ),96)
def tube(P,r):
    P=np.array(P,float); B=[M.sphere(r,24).translate(tuple(p)) for p in P]; return M.batch_boolean([M.batch_hull([a,b]) for a,b in zip(B,B[1:])],mf.OpType.Add)
# trophy cup: outside grows at 45 degrees or steeper, handles start on the cup and go out upwards
out=curve([(6.1,1.5),(4.6,2.8),(3.1,5.4),(2.7,7.4)],8).tolist()+[(3.5,8.4),(3.5,9.2),(2.9,9.8)]+curve([(3.3,10.2),(5.6,12.4),(7.5,15.6),(8.2,19.5),(8.5,24.6)],8).tolist(); prof=[(0,0),(6.1,0)]+out+[(9.1,25.3),(9.1,27.4),(8.6,27.9),(7.5,27.9)]+curve([(7.0,24.5),(6.7,19.8),(5.3,16.4),(3.0,14.3)],8).tolist()+[(0,13.6)]; cup=lathe(prof)
h=curve([(6.9,14.6),(9.4,16.9),(12.6,20.0),(14.6,23.4),(14.4,26.3),(12.2,27.0),(10.2,25.8),(8.6,24.6)],7); hn=tube(np.c_[h[:,0],0*h[:,0],h[:,1]],1.25); curl=M.batch_hull([M.sphere(1.7,48).translate((8.1,0,16.)),M.sphere(.7,24).translate((5.0,0,12.2))]); side=hn+curl; core=lathe([(0,13.6)]+[(3.0,14.3)]+[(5.3,16.4),(6.7,19.8),(7.0,24.5),(7.5,28.5),(0,28.5)]); cup=cup+((side+side.mirror((1,0,0)))-core); cup=cup.trim_by_plane((0,0,1),0)
def rr(w,d,r): return CS.batch_hull([CS.circle(r,48).translate((x*(w/2-r),y*(d/2-r))) for x in(-1,1) for y in(-1,1)])
plaque=M.extrude(rr(14.,6.,.5),1.3)
# red flag lying: closed sleeve with the pole's own D shape, 1 mm back wall flat on the plate; the pole is pushed through it from below, up to the ball
r=2.15; BW=1.0; D=lambda q:CS.circle(q,96)+CS([[(-q,-r),(q,-r),(q,0),(-q,0)]],NZ); SL=16.4; hol=M.extrude(D(r),SL+4).translate((0,0,-2)); sl=(M.extrude(CS.circle(3.35,96)+CS([[(-3.35,-r-BW),(3.35,-r-BW),(3.35,0),(-3.35,0)]],NZ),SL)-hol).rotate((90,0,0)).translate((0,0,r+BW))      # x across, y down the pole 0..-SL, z up from the plate
f=CS([np.vstack([curve([(2.6,-.6),(6,-.7),(10,-2.6),(15,-5.6),(20.4,-7.7)],8),curve([(20.6,-8.9),(15,-11.6),(10,-14.6),(6,-15.7),(2.6,-15.8)],8)])[::-1]],NZ).offset(.5,mf.JoinType.Round).offset(-.1); flag=sl+(M.extrude(f,2.2)-hol.rotate((90,0,0)).translate((0,0,r+BW))); flag=flag.trim_by_plane((0,0,1),0)      # the round outside must not reach under the flat back
# basket: wall 1.6, 12 x 3 windows, two inner posts with a square hole for the handle; balls + core in one white piece
rb,rt,H=9.2,12.2,19.4; w=1.6; body=lathe([(0,0),(rb,0),(rt,H-3.4),(rt+.9,H-2.4),(rt+.9,H-.6),(rt+.4,H),(rt-w,H),(rt-w-.3,H-3.),(rb-w,1.4),(0,1.4)]); win=[]
for k,(z0,z1) in enumerate(((2.2,5.0),(6.4,9.6),(11.,14.4))):
    for i in range(12): a=i*30.; hw=(.5*np.radians(30)*(rb+(rt-rb)*z0/H)-.85); c_=hw-.6; win.append(M.hull_points([(s_*x,y,z) for s_ in(-1,1) for x,z in((hw,z0),(hw,z1-c_),(.6,z1)) for y in(-20,-6.5)]).rotate((0,0,a)))      # top corners at 45 degrees: only 1.2 mm of flat roof, nothing hangs
hx=9.1; post=lambda s:(M.cube((5.4,5.6,H-.8)).translate((s*(hx-.6)-2.7,-2.8,.6))^M.cylinder(H,rb-.4,rt-.4)); body=body-(M.batch_boolean(win,mf.OpType.Add)-M.cube((60,5.2,40)).translate((-30,-2.6,0))); body=body+post(1)+post(-1); q=3.6; slot=sum((M.cube((q+.3,q+.3,20)).translate((s*(hx-.35)-(q+.3)/2,-(q+.3)/2,H-7.6)) for s in(1,-1)),M()); body=body-slot; body=body.trim_by_plane((0,0,1),0)
ro=hx-.35; leg=7.4; t=np.linspace(0,np.pi,49); arc=np.c_[ro*np.cos(t),12.2*np.sin(t)]; line=np.vstack([[(ro,-leg)],arc,[(-ro,-leg)]]); hc=CS()
for a,b in zip(line,line[1:]): hc+=CS.batch_hull([CS.circle(q/2,32).translate(tuple(a)),CS.circle(q/2,32).translate(tuple(b))])
handle=M.extrude(hc,q).trim_by_plane((0,1,0),-leg)      # flat, 3.6 mm thick (thinner failed the strength check: the arch stands free over 23 mm); its legs go 7.4 mm down the posts; the outside wall beside them is 0.8 mm or more
inn=lathe([(0,1.55),(rb-w-.25,1.55),(rt-w-.55,H-3.),(rt-w-.25,H-1.2),(0,H-1.2)]); cut=M.cube((6.4,6.2,60)).translate((hx-.6-3.2,-3.1,0))+M.cube((6.4,6.2,60)).translate((-hx+.6-3.2,-3.1,0)); rb_=3.7; ball=lambda x,y,z:M.sphere(rb_,72).translate((x,y,z)); zc=H-.4; pile=sum((ball(5.0*np.cos(a),5.0*np.sin(a),zc) for a in np.radians((-90,-20,200,90))),M())+ball(0,.6,zc+4.1)+ball(-3.4,4.1,zc+.4)+ball(3.4,4.1,zc+.4); pile+=M.cylinder(2.5,2.62).translate((0,.6,18.))      # under the top ball: it started in the air between the others
posts=(M.cube((4.4,4.4,60)).translate((ro-2.2,-2.2,0))+M.cube((4.4,4.4,60)).translate((-ro-2.2,-2.2,0))); balls=(inn-cut)+(pile.trim_by_plane((0,0,1),H-1.3)-posts-cut.trim_by_plane((0,0,-1),-(H+.15))); balls=balls.translate((0,0,-1.55))
R=4.05; one=M.sphere(R,96).translate((0,0,np.sqrt(R*R-2.9**2))).trim_by_plane((0,0,1),0)+M.cylinder(.75,3.45)      # loose ball, flat foot as wide as its pocket in the base allows (3.6 mm, 0.6 deep): 38 mm2 flat.  A green ring around it gave 90 mm2 but its rim hung in the air on the plate: rejected
# club: lies on its back; from the middle plane back its own outline goes straight down = no hang
z=np.load(J+'parts/w/club.npz'); ld=lambda k:M(mf.Mesh(z['v'].astype(np.float32),z['f'][z['l']==k].astype(np.uint32))); yc,yb=-10.75,-8.7; cl={}
for k in(7,1):
    m=ld(k).rotate((90,0,0)); u=m.translate((0,0,-0.)); b=m.bounding_box(); m2=m.rotate((0,0,0)); zf=lambda y:-y      # (x,y,z)->(x,-z,y): turn so that the back (+y) looks down
    m=ld(k).transform(np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0]],float)); zb,zc_=-yb,-yc; top=m.trim_by_plane((0,0,1),zc_); sil=m.trim_by_plane((0,0,1),zb).project().simplify(.01); cl[k]=(top+M.extrude(sil,zc_-zb+.01).translate((0,0,zb))).translate((0,0,-zb))
    if k==1: cl[k]=cl[k].trim_by_plane((0,-1,0),-70.)+m.trim_by_plane((0,1,0),69.99).trim_by_plane((0,0,1),9.1).translate((0,0,-zb))      # inside the hand: round grip with the back cut flat = the hole in the hand
print('club back to front',{k:np.round(m.bounding_box(),1).tolist() for k,m in cl.items()})
def arr(m,k=0): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); return np.asarray(u.vert_properties)[:,:3].astype(float),f,np.full(len(f),k)
def save(n,L): c=np.cumsum([0]+[len(a[0]) for a in L]); np.savez(A+n+'.npz',v=np.vstack([a[0] for a in L]),f=np.vstack([a[1]+c[i] for i,a in enumerate(L)]),l=np.concatenate([a[2] for a in L]))
parts=dict(cup=(cup,5),plaque=(plaque,5),redflag=(flag,10),basket=(body,8),handle=(handle,8),balls=(balls,2),ball=(one,2)); [save('pr_'+n,[arr(m,k)]) for n,(m,k) in parts.items()]; save('pr_club',[arr(cl[7],7),arr(cl[1],1)])
for n,(m,k) in parts.items(): b=np.array(m.bounding_box()); print('%-8s %5.2f cm3 %d piece, %s mm, flat on the plate %.0f mm2'%(n,m.volume()/1000,len(m.decompose()),np.round(b[3:]-b[:3],1),m.slice(.05).area()))
tx,ty=pl['trophy']; bx,by=pl['basket']; fx,fy=pl['flag']; th=11.; POLE=66-13+pl['top']      # top of the pole's bar
up=lambda m:m.rotate((90,0,0)); P=[arr(cup.translate((tx,ty,T+th-.6)),5),arr(up(plaque).translate((tx,ty-7.8,T+6.9)),5),arr(body.translate((bx,by,T)),8),arr(balls.translate((bx,by,T+1.5)),2),arr(up(handle).translate((bx,by+q/2,T+H)),8)]+[arr(one.translate((x,y,T)),2) for x,y in pl['balls']]
pole=np.load(A+'gold_rod.npz') if False else None
bar=lambda r_,L:M.extrude(CS([[(-r_+.2,0),(r_-.2,0),(r_,.2)]+[(r_*np.cos(a),r_+r_*np.sin(a)) for a in np.linspace(0,np.pi,40)]+[(-r_,.2)]],NZ),L).rotate((90,0,0)); rod=bar(2.0,66)+M.sphere(2.7).translate((0,1.,2.7)).trim_by_plane((0,0,1),2.7)+M.cylinder(2.701,2.7).translate((0,1.,0)); zt=pl['top']-13+66.1
P+=[arr(up(rod).translate((fx,fy+2.0,zt)),5),arr(up(flag).translate((fx,fy+2.0+BW+.15,zt-2.2)),10)]; save('pr_all',P)
save('pr_basket_glued',[arr(body+lathe([(0,1.3),(rb-w+.1,1.3),(rt-w-.2,H-3.),(rt-w-.05,H-1.2),(0,H-1.2)])+balls.translate((0,0,1.55))+up(handle).translate((0,q/2,H)),8)])      # as it stands on the base after gluing, for the strength check
