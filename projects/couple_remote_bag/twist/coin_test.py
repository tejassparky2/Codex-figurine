"""coin_test.py : owner 30 Dec "This much small springs wobbles like that video?" -> what the 10-ring spring does with his head, and a test for the table: two 10 rupee coins (7.71 g, 27 x 1.77 mm each) taped on top of the opened spring."""
import sys,runpy; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import numpy as np,twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H,run=g['heads'](),g['run']; s=1+t.SEAT+t.FH+.7+t.LD
for d in(.44e-3,.46e-3,.48e-3):
    for N in(7,8): print(f'wire {d*1e3:.2f}, {N} rings move: '+', '.join(f'{n} {a[0]:.1f}/s lean {a[3]:+.1f}{"" if a[4] else " FALLS"}' for n in('HIM','HER') for a in[run(*H[n][0],H[n][1]-[-1.2 if n=="HIM" else 1.2,0,s],H[n][2],d,N,t.FREE*1e-3,OD=7.55e-3)]))
for c in(1,2):
    M=c*7.71e-3; h=c*1.77; I=np.diag([M*(3*13.5**2+h*h)/12]*2+[M*13.5**2/2]); print(c,'coin(s):',[(f'wire {d*1e3:.2f}',round(float(a[0]),1),bool(a[4])) for d in(.44e-3,.46e-3,.48e-3) for a in[run(M,np.array([0,0,h/2]),I,np.zeros(3),h,d,9,.013,OD=7.55e-3)]],'| the old stiff spring:',round(float(run(M,np.array([0,0,h/2]),I,np.zeros(3),h,.66e-3,3.8,.0183)[0]),1))
