"""softer.py : both heads "wobble very little" (owner 30 Dec 16:15).  Calculated against his video (test 8.7, HIM 12.2, HER 8.2 swings a second): ONE spring, wire 0.66 mm, all 3.8 rings free, fits all three (8.7 / 11.9 / 8.4), so the springs are fine; the balance point is the difference (+6 / -2 / -9 mm from the top of the spring).  Same tap = same impulse at the top of the head.  The rows with 2.8 rings are my first, WRONG idea (a ring lost in the glue)."""
import sys,math,runpy,io,contextlib; sys.argv=['x','.10']
with contextlib.redirect_stdout(io.StringIO()): g=runpy.run_path('projects/couple_remote_bag/heads/wobble_check.py')
import numpy as np; from scipy.linalg import eigh
E,G=206e9,79e9; seat,T,P,Q,body=g['seat'],g['T'],g['P'],g['Q'],g['body']
def K(d,N,L,OD=9.5e-3): D=OD-d; I=math.pi*d**4/64; EI=2*E*I*L/(math.pi*N*D*(1+E/(2*G))); GA=8*E*I*L/(math.pi*N*D**3); return np.linalg.inv(np.array([[L**3/3/EI+L/GA,L*L/2/EI],[L*L/2/EI,L/EI]]))
def run(M,cm,J,top,ztop,d,N,L,OD=9.5e-3,ax=1):               # ax 1 = side to side seen from the front
    h=(cm-top)[2]*1e-3; H=(ztop-top[2])*1e-3; m=np.array([[M,M*h],[M*h,J[1,1]*1e-6+M*h*h]]); k=K(d,N,L,OD); W=M*9.81; k[1,1]-=W*h; k-=W/L*np.array([[1.2,-L/10],[-L/10,2*L*L/15]]); w,v=eigh(k,m); f=np.sqrt(np.maximum(w,0))/2/math.pi; j=np.array([1.,H]); p=2e-3
    a=[p*(v[:,i]@j)*np.array([v[0,i],v[1,i]])/math.sqrt(max(w[i],1e-9)) for i in(0,1)]; tip=[abs(q@j)*2e3 for q in a]; r=np.linalg.solve(k,[0,W*(cm-top)[0]*1e-3]); return f[0],tip[0],math.degrees(abs(a[0][1])),math.degrees(r[1]),w[0]>0
def heads():
    t=T(Q+'wobble/w/p_head.npz'); import trimesh; t.apply_transform(trimesh.transformations.rotation_matrix(math.pi,[1,0,0])); t.apply_translation(-t.bounds[0]); c=t.bounds.mean(0); o={'TEST':(body([t]),np.array([c[0],c[1],12.5]),t.bounds[1][2])}
    for n,k,fi in(('HIM','m',.5),('HER','w',.10)): x,y,zt,_=seat.SEATS[k]; g['body'].__globals__['FILL']=fi; h=T(Q+f'heads/w/{k}_head.npz'); o[n]=(body([h,P(x,y,zt)]),np.array([x,y,zt+seat.FREE]),h.bounds[1][2])
    return o
if __name__=='__main__':
    H=heads(); show=lambda n,t,*a,**k: (lambda r: print(f'{n:5s}{t:46s} {r[0]:5.1f} swings/s  top moves {r[1]:5.1f} mm  tips {r[2]:4.1f} deg  rests {r[3]:+.1f} deg{"" if r[4] else "  FALLS OVER"}'))(run(*H[n][0],H[n][1],H[n][2],*a,**k))
    for n in H: print(n,f'{H[n][0][0]*1e3:.1f} g, balance {H[n][0][1][2]-H[n][1][2]:+.1f} mm')
    for d in(.55e-3,.6e-3): show('TEST',f'wire {d*1e3:.2f}, 3.9 rings, 18.9 mm',d,3.9,.0189)
    for N in(3.8,3.3,2.8,2.4): show('HIM',f'wire 0.60, {N} rings, 18.3 mm',.6e-3,N,.0183*(.5+.5*N/3.8))
    for up in(0,3,5,8): L=.0183*(.5+.5*2.8/3.8)+up*1e-3; show('HIM',f'now 2.8 rings, pulled {up} mm longer',.6e-3,2.8,L); show('HER',f'now 2.8 rings, pulled {up} mm longer',.6e-3,2.8,L)
    for N,L,d in((5,.020,.55e-3),(6,.024,.55e-3),(7,.027,.55e-3),(4,.020,.4e-3)):
        for n in('HIM','HER'): show(n,f'NEW spring 9 wide, wire {d*1e3:.2f}, {N} rings, {L*1e3:.0f} mm',d,N,L,OD=9e-3)
