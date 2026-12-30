"""sim3d.py numbers | video OUT.mp4 : owner 30 Dec "Simulate how much and how many it boobles in 3d".
Each head = rigid body with 6 ways to move on the real coiled wire (coil_fe.py: 6 x 6 stiffness, weight, inertia, gravity).  One tap for all: the finger that gave HIS head the 5.4 mm measured in the owner's video.
The neck stops the head (room measured in the parts: lean_room.py, touch_where.py), a hit takes about half of the speed.
Loss per swing: now = measured in his video (him 7.8 %, her 19 %), new = like the clay heads of the YouTube video (3.8 %)."""
import sys,math,subprocess; A=sys.argv[1:]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import runpy,numpy as np,seat; from scipy.linalg import eigh; import numba
ROOM={('HIM',0):(15,17,17,17),('HER',0):(15,9,9,9),('HIM',1):(20,14,24,14),('HER',1):(15,15,15,15),('TEST',0):(14,14,14,14)}      # degrees free: front, back, viewer left, viewer right (HER new = the new head)
@numba.njit(cache=True)
def run6(iM,K,C,v0,rm,kc,cc,dt,n,ev):
    x=np.zeros(6); v=v0.copy(); o=np.zeros((n//ev+1,6)); hit=0; was=False
    for i in range(n):
        if i%ev==0: o[i//ev]=x
        f=-K@x-C@v; a=math.hypot(x[3],x[4])
        if a>1e-6:
            fr,sd=x[3]/a,x[4]/a; lf=rm[0] if fr>0 else rm[1]; ls=rm[3] if sd>0 else rm[2]; lim=1/math.sqrt((fr/lf)**2+(sd/ls)**2)
            if a>lim:
                r=v[3]*fr+v[4]*sd; T=kc*(a-lim)+(cc*r if r>0 else .25*cc*r); T=max(T,0.); f[3]-=T*fr; f[4]-=T*sd
                if not was: hit+=1
                was=True
            else: was=False
        v+=dt*(iM@f); x+=dt*v
    return o,hit
import coil_fe as C,twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H=g['heads'](); SE=1+t.SEAT+t.FH+.7+t.LD; KEY={'HIM':'m','HER':'w'}; FPS=240
sk=lambda v:np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
class Head:
    def __init__(s,n,d,N,L,OD,sh,loss,mid):
        (M,cm,J),top,zt=H[n]; s.n=n; s.top=np.array([cm[0],cm[1],top[2]-sh]) if mid else np.array(top,float); h=(cm-s.top)*1e-3; K=C.top_stiffness(d,N,L,OD); W=M*9.81; m=np.zeros((6,6)); m[:3,:3]=M*np.eye(3); m[:3,3:]=-M*sk(h); m[3:,:3]=M*sk(h); m[3:,3:]=np.asarray(J)*1e-6-M*sk(h)@sk(h)
        for a in(0,1): sg=1 if a==1 else -1; K[3+a,3+a]-=W*h[2]+2*W*L/15; K[a,a]-=1.2*W/L; K[a,4-a]+=sg*W/10; K[4-a,a]+=sg*W/10
        s.K,s.m=(K+K.T)/2,(m+m.T)/2; w,s.V=eigh(s.K,s.m); s.w=np.sqrt(np.maximum(w,1e-6)); s.z=-math.log(1-loss)/2/math.pi; s.room=np.radians(ROOM[n,int(mid)]).astype(float); s.pt=np.array([cm[0],cm[1],zt]); s.face=np.array([cm[0],cm[1],cm[2]+4.])
    def tap(s,p,dr,T=30):
        r=(s.pt+[0,-6,-6]-s.top)*1e-3; F=np.r_[dr,np.cross(r,dr)]*p; iM=np.linalg.inv(s.m); Cd=s.m@s.V@np.diag(2*s.z*s.w)@s.V.T@s.m; k0=s.K[3,3]; dt=1/(FPS*50); s.o,s.hit=run6(iM,s.K,Cd,iM@F,s.room,80*k0,.35*2*math.sqrt(80*k0*s.m[3,3]),dt,int(T/dt),50); return s
    def q(s,tm): i=int(round(tm*FPS)); return s.o[min(max(i,0),len(s.o)-1)] if tm>0 else np.zeros(6)      # metres, radians at the top of the spring
    def move(s,x,q): a=np.linalg.norm(q[3:]); k=sk(q[3:]/a) if a>1e-9 else np.zeros((3,3)); R=np.eye(3)+math.sin(a)*k+(1-math.cos(a))*k@k; return (np.asarray(x)-s.top)@R.T+s.top+q[:3]*1e3,R
DR=np.array([.93,.36,0]); OLD=lambda n:Head(n,.66e-3,3.9 if n=='TEST' else 3.8,.0189 if n=='TEST' else .0183,9.5e-3,0,{'HIM':.078,'HER':.19,'TEST':.028}[n],False); NEW=lambda n,N=7,d=.46e-3:Head(n,d,N,t.FREE*1e-3,7.55e-3,SE,.038,True)
def pp(X): d=[np.ptp(X[:,:2]@[math.cos(c),math.sin(c)]) for c in np.linspace(0,math.pi,18,endpoint=False)]; return max(d)      # widest way, whatever the direction
def stats(h):
    F=h.w[0]/2/math.pi; n0=int(FPS/F*1.1); X=np.array([h.move(h.pt,q)[0] for q in h.o]); Y=np.array([h.move(h.face,q)[0] for q in h.o[:n0]]); a=np.array([pp(X[i:i+n0]) for i in range(0,len(X)-n0,24)]); lo=lambda lim:(next((i for i,v in enumerate(a) if v<lim),len(a))*24)/FPS; half,vis=lo(a[0]/2),lo(1.)
    return dict(per_s=F,top_mm=a[0],face_mm=pp(Y),tilt=max(np.degrees(np.linalg.norm(q[3:5])) for q in h.o[:n0]),half_s=half,half_n=half*F,end_s=vis,end_n=vis*F,hits=h.hit)
P0=1e-3; P0*=5.4/stats(OLD('HIM').tap(P0,DR))['face_mm']                         # his real finger
if __name__=='__main__' and A[0]=='numbers':
    print(f'tap {P0*1e3:.2f} mNs'); 
    for lab,h in([(f'NEW  soft tap {n}',NEW(n)) for n in('HIM','HER')]+[('NOW  '+n,OLD(n)) for n in('TEST','HIM','HER')]+[('NEW  '+n,NEW(n)) for n in('HIM','HER')]+[(f'NEW {N} rings {d*1e3:.2f} {n}',NEW(n,N,d)) for n in('HIM','HER') for N,d in((7,.44e-3),(7,.48e-3),(8,.46e-3))]): s=stats(h.tap(P0*(.28 if 'soft' in lab else 1),DR)); print(f"{lab:26s} {s['per_s']:4.1f} a second | top {s['top_mm']:4.1f} mm side to side, face {s['face_mm']:4.1f}, tips {s['tilt']:4.1f} deg | half after {s['half_n']:4.0f} swings = {s['half_s']:4.1f} s | under 1 mm after {s['end_n']:4.0f} swings = {s['end_s']:4.1f} s | touches the neck {s['hits']} times")
