"""hold.py : owner 30 Dec "But won't head come off?" -> what pulls at the head, and what the pin joint holds (low glue figures on purpose)"""
import math
d,OD,N,G=.46,7.55,7,79000.; D=OD-d; k=G*d**4/(8*D**3*N); F=lambda tau:math.pi*d**3*tau/(8*D)
print(f'spring: {k:.2f} N per mm, stays too long from {F(800):.1f}-{F(1000):.1f} N ({F(900)/9.81*1000:.0f} g), then {F(900)/k:.0f} mm pulled')
for n,m in(('HIM',13.4),('HER',16.)): print(n,'weight',round(m*9.81e-3,2),'N; hand shake 3 g',round(3*m*9.81e-3,1),'N; parcel drop 100 g, head loose',round(100*m*9.81e-3),'N')
bond=3*math.pi*6.6*.5
for t in(1.,2.,5.): print(f'glue {t} MPa (steel wire in plastic): 3 rings hold {bond*t:.0f} N = {bond*t/9.81:.1f} kg; pin foot 53 mm2 holds {53*t:.0f} N')
lip=.15; strain=lip/ (6.6/2); print(f'no glue, only the lip: one ring opens by {2*lip:.1f} mm on a {6.6} mm ring; push-off about {3*8*(math.pi*d**4/64)*206000*2*lip/(D**3)*.6:.2f} N -> the lip alone does NOT hold a pull')
