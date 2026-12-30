"""wedge.py : HER OLD HEAD can stay: a head pin whose foot is a wedge.  The soft spring bends by her weight (balance point 2.85 mm behind / left of the spring); a pin that is tilted by the same angle the other way and stands off centre keeps her head upright at rest.
Plane through spring and balance point: rest state = elastic spring (coil_fe) + weight at the real place of the balance point.  Prints the angle for wire 0.44-0.48 and 6-7 moving rings, and how far she stands off upright with each of the wedges."""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x','none']; import coil_fe as C,pins as p,numpy as np
W=16.2e-3*9.81; OFF=math.hypot(1.51,2.42); LP=p.BASE+1.4; HCM=-9.+1+LP      # balance point: beside the spring, and over the plane of the moving part's top (mm; old top = holder seat, 1 mm disc)
def rest(d,N,wed,e):                                     # -> head off upright (deg, + = back), its move (mm)
    L=p.MOVE*1e-3; K6=C.top_stiffness(d,N,L,7.55e-3); K=np.array([[K6[0,0],K6[0,4]],[K6[4,0],K6[4,4]]]); K-=W/L*np.array([[1.2,-L/10],[-L/10,2*L*L/15]]); s=th=0.
    for _ in range(200):
        a=th-math.radians(wed); cx=(OFF-e)*math.cos(a)+(HCM)*math.sin(a)+LP*math.sin(math.radians(wed)); q=np.linalg.solve(K,[0,W*cx*1e-3]); s,th=.5*s+.5*q[0],.5*th+.5*q[1]
    return math.degrees(th)-wed,s*1e3,math.degrees(th)
if __name__=='__main__':
    for e in(0.,1.6):
        for wed in(0,4,6,8,10,12): print(f'pin {e} mm off centre, wedge {wed:2d} deg: head stands',' | '.join(f'{N} rings {d*1e3:.2f}: {rest(d,N,wed,e)[0]:+5.1f}' for N in(6,7) for d in(.44e-3,.46e-3,.48e-3)),'deg from upright')
