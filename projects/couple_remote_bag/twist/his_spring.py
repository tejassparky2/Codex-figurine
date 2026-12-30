"""his_spring.py : owner 30 Dec photo "Expanded" (8 x 28.5 pulled open far too much).  Read from the photo: wire/width = 40/643 -> 0.50 mm at 8 mm wide (blur: 0.47-0.50), rings 3.9 mm apart.  Second photo beside the tape: 18 gaps in 72 mm = 4.0 mm a ring, width 117 px at 165 px a cm = 7.1 mm -> the spring is ~7.2 mm wide, wire ~0.45.  What do they give in the lock, how far may one ring be pulled?"""
import sys,runpy,math; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H,run=g['heads'](),g['run']; s=1+t.SEAT+t.FH+.7+t.LD
for d,OD in((.43e-3,7.2e-3),(.45e-3,7.2e-3),(.48e-3,7.5e-3)):
    for N in(3,4,5,6,8,10): print(f'wire {d*1e3:.2f} {N:>4} moving rings: '+', '.join(f'{n} {a[0]:.1f}/s lean {a[3]:+.1f}{"" if a[4] else " FALLS"}' for n in('HIM','HER') for a in[run(*H[n][0],H[n][1]-[-1.2 if n=="HIM" else 1.2,0,s],H[n][2],d,N,t.FREE*1e-3,OD=OD)]))
D,d=6.75,.45
for tau in(800,1000): print(f'one ring opens {math.pi*D*D*tau/(79000*d):.1f} mm and still comes back (limit {tau} MPa)')
