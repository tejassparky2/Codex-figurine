"""ankles.py : her thin ankles made strong from behind (strong_ankles.py wants the floor at z 0)"""
import subprocess, sys, numpy as np
D='projects/couple_remote_bag/heads/w/'; z=dict(np.load(D+'woman.npz')); d=z['v'][:,2].min(); z['v']=z['v']-[0,0,d]; np.savez(D+'woman0.npz',**z); r=subprocess.run([sys.executable,'scripts/auto/strong_ankles.py',D+'woman0.npz',D+'woman_a.npz','--target','140','--top','22'],capture_output=True,text=True); print(r.stdout.strip().splitlines()[-1]); z=dict(np.load(D+'woman_a.npz')); np.savez(D+'woman.npz',v=z['v']+[0,0,d],f=z['f'],l=z['l'])
