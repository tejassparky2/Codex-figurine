"""coil_fe.py : second, independent check of the wobble numbers (owner 30 Dec "1.3cm small ring makes wobbles like video? Please do deep research").
The spring as its real coiled wire: 3D beam elements along the helix, foot clamped, the head as a rigid body on the top ring.  Checked against the three heads measured in his video, then the 13 mm spring."""
import sys,runpy,math; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import numpy as np; from scipy.linalg import eigh
E,G,RHO=206e9,79e9,7850.
def top_stiffness(d,N,L,OD,per=36):                          # 6x6 stiffness felt at the middle of the top ring
    R=(OD-d)/2; n=max(8,int(N*per)); s=np.linspace(0,1,n+1); a=2*math.pi*N*s; X=np.c_[R*np.cos(a),R*np.sin(a),L*s]; A=math.pi*d*d/4; I=math.pi*d**4/64; J=2*I; K=np.zeros((6*(n+1),)*2)
    for i in range(n):
        v=X[i+1]-X[i]; l=np.linalg.norm(v); x=v/l; y=np.cross([0,0,1.],x); y/=np.linalg.norm(y); z=np.cross(x,y); T=np.kron(np.eye(4),np.array([x,y,z])); k=np.zeros((12,12)); ea,gj,b=E*A/l,G*J/l,E*I
        for p,q,w in((0,6,ea),(3,9,gj)): k[p,p]+=w; k[q,q]+=w; k[p,q]-=w; k[q,p]-=w
        for (u1,r1,u2,r2,sg) in((1,5,7,11,1),(2,4,8,10,-1)):
            m=b*np.array([[12/l**3,sg*6/l**2,-12/l**3,sg*6/l**2],[sg*6/l**2,4/l,-sg*6/l**2,2/l],[-12/l**3,-sg*6/l**2,12/l**3,-sg*6/l**2],[sg*6/l**2,2/l,-sg*6/l**2,4/l]]); ix=[u1,r1,u2,r2]; k[np.ix_(ix,ix)]+=m
        g=slice(6*i,6*i+12); K[g,g]+=T.T@k@T
    f=np.arange(6,6*(n+1)-6); t=np.arange(6*(n+1)-6,6*(n+1)); S=K[np.ix_(t,t)]-K[np.ix_(t,f)]@np.linalg.solve(K[np.ix_(f,f)],K[np.ix_(f,t)]); r=np.array([0,0,L])-X[-1]; C=np.array([[0,-r[2],r[1]],[r[2],0,-r[0]],[-r[1],r[0],0]]); B=np.eye(6); B[:3,3:]=C; return B.T@S@B      # moved from the wire end to the middle axis
def freqs(M,cm,J,top,d,N,L,OD):
    h=(np.asarray(cm)-top)*1e-3; K=top_stiffness(d,N,L,OD); W=M*9.81; q=lambda v:np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); m=np.zeros((6,6)); m[:3,:3]=M*np.eye(3); m[:3,3:]=-M*q(h); m[3:,:3]=M*q(h); m[3:,3:]=np.asarray(J)*1e-6-M*q(h)@q(h)
    for a in(0,1): K[3+a,3+a]-=W*h[2]; sg=1 if a==1 else -1; K[a,a]-=1.2*W/L; K[a,4-a]+=sg*W/10; K[4-a,a]+=sg*W/10; K[4-a,4-a]-=2*W*L/15
    w=eigh((K+K.T)/2,(m+m.T)/2,eigvals_only=True); return np.sign(w)*np.sqrt(np.abs(w))/2/math.pi
if __name__=='__main__':
    import twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H,run=g['heads'](),g['run']; se=1+t.SEAT+t.FH+.7+t.LD
    print('CHECK on the measured heads (old spring, wire 0.66, 3.8 rings):')
    for n,m,N,L in(('TEST',8.7,3.9,.0189),('HIM',12.2,3.8,.0183),('HER',8.2,3.8,.0183)): b,tp,z=H[n]; f=freqs(*b,tp,.66e-3,N,L,9.5e-3); print(f'  {n}: measured {m} | coil model {f[0]:.1f} and {f[1]:.1f} (two directions) | short formula {run(*b,tp,z,.66e-3,N,L)[0]:.1f}')
    print('NEW 13 mm spring (12.5 mm free, wire 0.46, 7.55 wide):')
    for N in(4.7,6,7,8,9):
        for d in((.44e-3,.46e-3,.48e-3) if N==8 else(.46e-3,)): print(f'  {N} rings, wire {d*1e3:.2f}: '+' | '.join(f'{n} {f[0]:.1f} / {f[1]:.1f} a second' for n in('HIM','HER') for f in[freqs(*H[n][0],H[n][1]-[-1.5 if n=="HIM" else 1.5,-1.2 if n=="HIM" else -2.4,se],d,N,t.FREE*1e-3,7.55e-3)]))
