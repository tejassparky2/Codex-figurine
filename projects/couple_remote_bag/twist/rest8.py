"""rest8.py : rest and swing of both PRINTED heads with their TRUE weight (weigh.py: every plastic line of the print file) on the thin spring, in 3D (coil_fe: the coiled wire), incl. how far the spring sinks under the head.
head(k) = weight, balance point, inertia with holder, cone cap, lock disc, new pin, glue.  rest(...) = lean (deg) and shift of the head at rest; f = swings a second."""
import sys,json,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np,seat; from scipy.linalg import eigh
import coil_fe as C
T=json.load(open('projects/couple_remote_bag/twist/w/true_heads.json')); sk=lambda v:np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
def head(k,scale=1.,dc=(0,0,0)):
    x,y,zt,_=seat.SEATS[k]; c=zt+seat.FREE; g=T[k]['g']*scale; cm=np.array(T[k]['cm'])+dc; J=np.array(T[k]['J'])*scale
    for m,z in((.52,c+1.7),(.35,c+5.),(.11,c-.5),(.30,c-1.8),(.15,c)):                              # holder, cone cap, lock disc, new pin, glue + rings
        p=np.array([x,y,z]); M=g+m; n=(cm*g+p*m)/M; a,b=cm-n,p-n; J=J+g*(a@a*np.eye(3)-np.outer(a,a))+m*(b@b*np.eye(3)-np.outer(b,b)); g,cm=M,n
    return g*1e-3,cm,J*1e-6*1e-3*1e0                                    # kg, mm, kg m2 (J came in g mm2)
ax=lambda d,N,OD:C.G*d**4/(8*(OD-d)**3*N)
_K={}
def K6(d,N,L,OD):
    q=(round(d*1e6),round(N,2),round(L*1e5),round(OD*1e5))
    if q not in _K: _K[q]=C.top_stiffness(d,N,L,OD,per=20)
    return _K[q]
def rest(H,e,tilt,tdir,d=.46e-3,N=6.5,L0=14e-3,OD=7.55e-3,bz=2.,own=(0.,0.),k='w'):
    """e = where the pin stands in the head beside the hole middle (mm x,y), tilt deg leaning so that the head turns AGAINST tdir (unit x,y), bz = spring top to the old plate in the head (mm), own = the spring's own lean (deg about x, y)"""
    M,cm,J=H; x,y,zt,_=seat.SEATS[k]; W=M*9.81; L=L0-W/ax(d,N,OD); K=K6(d,N,L,OD); c=zt+seat.FREE-1
    r0=np.array([cm[0]-x-e[0],cm[1]-y-e[1],cm[2]-c+bz])*1e-3                      # balance point seen from the top of the spring, head upright
    t=np.radians(tilt)*np.array([-tdir[1],tdir[0],0.])                               # rotation that a lean towards tdir would be; the pin takes it back
    u=np.zeros(3); th=np.zeros(3); Kg=K.copy()
    for a in(0,1): sg=1 if a==1 else -1; Kg[a,a]-=1.2*W/L; Kg[a,4-a]+=sg*W/10; Kg[4-a,a]+=sg*W/10; Kg[4-a,4-a]-=2*W*L/15
    ow=np.radians(np.array([own[0],own[1],0.])); rot=np.zeros(3)
    for _ in range(80):
        rot=th-t+ow; a=np.linalg.norm(rot); q=sk(rot/a) if a>1e-9 else np.zeros((3,3)); R=np.eye(3)+math.sin(a)*q+(1-math.cos(a))*q@q; r=R@r0; m=np.array([-r[1]*W,r[0]*W,0.]); s=np.linalg.solve(Kg,np.r_[0,0,0,m]); u,th=.5*u+.5*s[:3],.5*th+.5*s[3:]
    h=r0; m6=np.zeros((6,6)); m6[:3,:3]=M*np.eye(3); m6[:3,3:]=-M*sk(h); m6[3:,:3]=M*sk(h); m6[3:,3:]=J-M*sk(h)@sk(h); Kd=Kg.copy()
    for a in(3,4): Kd[a,a]-=W*h[2]
    w=eigh((Kd+Kd.T)/2,(m6+m6.T)/2,eigvals_only=True); f=np.sign(w)*np.sqrt(abs(w))/2/math.pi
    return dict(fr=math.degrees(rot[0]),sd=math.degrees(rot[1]),lean=math.degrees(np.hypot(*rot[:2])),shift=(u[:2]*1e3),L=L*1e3,f=f[:3],sag=W/ax(d,N,OD)*1e3)      # fr + = tips to the front (face down), sd + = to the viewer right
if __name__=='__main__':
    for k,n in(('w','HER'),('m','HIM')):
        H=head(k); x,y,zt,_=seat.SEATS[k]; o=H[1][:2]-[x,y]; print(n,'weight %.1f g, balance point beside the hole middle'%(H[0]*1e3),o.round(2),'= %.2f mm'%np.hypot(*o),', over the old plate %.1f mm'%(H[1][2]-(zt+seat.FREE-1)))
        u=o/np.hypot(*o)
        for nm,e,tl in(('normal pin in the middle',(0,0),0),('pin right under the balance point',tuple(o),0))+((('v7 tilted pin 2 dots',(-.848,1.36),7),) if k=='w' else (('v7 pin his',(1.2,1.0),0),)):
            for N in(5.5,6.5,7.5): r=rest(H,e,tl,u if 'v7' not in nm or k=='m' else np.array([-.53,.85]),N=N,k=k); print(f"   {nm}, {N} moving rings: front {r['fr']:+.1f} right {r['sd']:+.1f} deg, shift {r['shift'].round(1)}, spring sinks {r['sag']:.1f}, swings {r['f'].round(1)}")
