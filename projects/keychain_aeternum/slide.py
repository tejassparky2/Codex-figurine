import sys, numpy as np; sys.path.insert(0,'projects/keychain_aeternum'); import key as k
bd=k.silver+k.black+k.red; rg=k.rr+k.rb
for a in (12,25,45,90,180):
    q=rg.translate((0,-k.YR,0)).rotate((0,0,a)).translate((0,k.YR,0)); o=min((round((q.translate((0,dy,dz))^bd).volume(),2),dy,dz) for dy,dz in ((1.4,.85),(1.1,.85),(.8,.85),(1.6,.8),(.5,.85),(1.2,.95)))
    print('ring turned through the loop',a,'deg: overlap',o)
