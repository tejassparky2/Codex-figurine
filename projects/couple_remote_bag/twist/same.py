"""same.py : owner 30 Dec "I want same wobble as that purple prototype" -> how many free rings of the 8 x 44.5 spring give his and her head the swing of the purple head (8.7 a second, calculated 19 mm at the top for one tap)?  Lock distances of twist.py."""
import sys,runpy; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H,run=g['heads'](),g['run']
def r(n,d,N,L,OD,sh): b,p,z=H[n]; return run(*b,p-[0,0,sh],z,d,N,L,OD=OD)
q=r('TEST',.66e-3,3.9,.0189,9.5e-3,0); print(f'PURPLE {q[0]:.1f}/s top {q[1]:.0f} mm tips {q[2]:.0f} deg'); s=1+t.SEAT+t.FH+.7+t.LD; print('free spring',round(t.FREE,1),'mm, pivot lower by',round(s,1))
for d in(.62e-3,.66e-3,.70e-3,.73e-3): print(f'wire {d*1e3:.2f}: '+' | '.join(f'{N} rings: '+', '.join(f'{n} {a[0]:.1f}/s {a[1]:.0f} mm' for n in('HIM','HER') for a in[r(n,d,N,t.FREE*1e-3,8e-3,s)]) for N in(6,8,10,12,14) if N*d*1e3<t.FREE-1))
print('SLOW like the clay bobbleheads of his YouTube link (measured 2.7 swings a second):')
for d in(.40e-3,.45e-3,.50e-3): print(f'wire {d*1e3:.2f}: '+' | '.join(f'{N} rings: '+', '.join(f'{n} {a[0]:.1f}/s {a[1]:.0f} mm rests {a[3]:+.0f}{"" if a[4] else " FALLS"}' for n in('HIM','HER') for a in[r(n,d,N,t.FREE*1e-3,8e-3,s)]) for N in(8,10,12)))
