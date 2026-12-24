"""slide.py : can the ring turn all the way round through the loop?  finer places at the corners of its straight part"""
import sys, itertools; sys.path.insert(0,'projects/keychain_aeternum'); import key as k
box=k.M.cube((30,20,12)).translate((-15,15,-1)); bd=(k.silver+k.black+k.red)^box; rg=k.rr+k.rb
for a in (8,12,16,20,25,30,45,90,180,270,340):
    q=rg.translate((0,-k.YR,0)).rotate((0,0,a)).translate((0,k.YR,0)); best=(9e9,)
    for dx,dy,dz,t in itertools.product((0,.5,-.5),(.3,.6,.9,1.2),(.7,.85,1.0),(0,)):
        v=(q.translate((dx,dy,dz))^bd).volume()
        if v<best[0]: best=(round(v,2),dx,dy,dz)
        if v<.02: break
    print('ring turned',a,'deg: overlap',best)
