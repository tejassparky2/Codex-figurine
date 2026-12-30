"""swing8.py : does it swing like the YouTube heads for EVERY likely error, not only for the drawing?  TRUE weights (weigh.py), screw pins under the balance point (pins8.py), room of the real parts (scan9.py).
120 random builds per head: wire 0.44-0.48, 5.5-7.5 moving rings, spring 13-15 mm open, weight +-6 %, balance point +-0.4 mm, pins set 0.5 mm beside, spring 3 deg crooked (1 sigma of the last three: half of that)."""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,rest8 as r8,pins8 as p8,seat,json
ROOM={'w':dict(zip(('f','b','l','r','fl','fr','bl','br'),(10,9.7,10.6,9.4,11.9,9.7,9.4,9.4))),'m':dict(zip(('f','b','l','r','fl','fr','bl','br'),(13.8,16.2,15.6,16.6,14.4,15.3,15.9,16.2)))}
ANG={'f':0,'fr':45,'r':90,'br':135,'b':180,'bl':225,'l':270,'fl':315}
def room(k,fr,sd): a=math.degrees(math.atan2(sd,fr))%360; A=sorted((v,ROOM[k][n]) for n,v in ANG.items()); A.append((360,A[0][1])); return float(np.interp(a,[q[0] for q in A],[q[1] for q in A]))
if __name__=='__main__':
    rng=np.random.default_rng(1)
    for k,n in(('w','HER'),('m','HIM')):
        R=[]; 
        for i in range(120):
            H=r8.head(k,rng.uniform(.94,1.06),np.r_[rng.normal(0,.2,2),rng.normal(0,.6)]); e=np.array(p8.OFF[k])+rng.normal(0,.25,2); r=r8.rest(H,e,0,(1,0),d=round(rng.uniform(.44,.48),3)*1e-3,N=round(rng.uniform(5.5,7.5)*4)/4,L0=round(rng.uniform(12.7,14.7)*2)/2*1e-3,bz=p8.BHK[k]+.92,own=rng.normal(0,1.5,2),k=k); R.append((r['lean'],room(k,r['fr'],r['sd'])-r['lean'],r['f'][0],r['f'][1],r['sag']))
        R=np.array(R); q=lambda c,p:np.percentile(R[:,c],p); print(f"{n}: head leans at rest: middle {q(0,50):.1f}, 95 % under {q(0,95):.1f} deg | free from there: worst 5 % {q(1,5):.1f} deg, touches at rest in {np.mean(R[:,1]<=0)*100:.1f} % | swings a second {q(2,5):.1f}-{q(3,95):.1f} (middle {q(2,50):.1f}) | in the video's 2.4-4.2: {np.mean((R[:,2]>2.4)&(R[:,3]<4.2))*100:.0f} % | falls over: {np.mean(R[:,2]<=.5)*100:.0f} %")
    # one tap: how far, how long
    sys.argv=['x','none']; import sim3d as S; from scipy.linalg import eigh
    for k,n in(('w','HER'),('m','HIM')):
        for N in(6,7):
            M,cm,J=r8.head(k); x,y,zt,_=seat.SEATS[k]; c=zt+seat.FREE-1; h=S.Head.__new__(S.Head); h.n=n; h.top=np.array([cm[0],cm[1],c-p8.BHK[k]-.92]); r=(cm-h.top)*1e-3; W=M*9.81; L=(13.7e-3-W/r8.ax(.46e-3,N,7.55e-3)); K=S.C.top_stiffness(.46e-3,N,L,7.55e-3); sk=S.sk; m=np.zeros((6,6)); m[:3,:3]=M*np.eye(3); m[:3,3:]=-M*sk(r); m[3:,:3]=M*sk(r); m[3:,3:]=J-M*sk(r)@sk(r)
            for a in(0,1): sg=1 if a==1 else -1; K[3+a,3+a]-=W*r[2]+2*W*L/15; K[a,a]-=1.2*W/L; K[a,4-a]+=sg*W/10; K[4-a,a]+=sg*W/10
            h.K,h.m=(K+K.T)/2,(m+m.T)/2; w,h.V=eigh(h.K,h.m); h.w=np.sqrt(np.maximum(w,1e-6)); h.z=-math.log(1-.038)/2/math.pi; rm=ROOM[k]; h.room=np.radians([rm['f'],rm['b'],rm['l'],rm['r']]).astype(float); top=S.H[n][2]; h.pt=np.array([cm[0],cm[1],top]); h.face=np.array([cm[0],cm[1],cm[2]+4.])
            for tp in(.6,1): q=S.stats(h.tap(S.P0*tp,S.DR)); print(f"{n} {N} rings, {'soft tap' if tp<1 else 'his tap'}: {q['per_s']:.1f} a second, top moves {q['top_mm']:.0f} mm, tips {q['tilt']:.0f} deg, touches {q['hits']} times, still moving after {q['end_s']:.0f} s")
