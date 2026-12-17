"""last crumbs: stole spikes at the knee, belt crease in the middle of the back, green hairline at his right side"""
import sys; sys.path.insert(0,"leak"); from tr import *
M=Mesh("leak/f1.npz"); SK,BK,WH,GO,YE,GR=range(6)
M.poly((38,-20,7,-20),[(3.72,5.9),(3.74,4),(3.76,2.2),(3.96,1.6),(4.08,.9),(4.2,0),(4.28,-1),(4.38,-1.9),(4.7,-2.1),(5.0,-2.62),(5.42,-3.15),(5.2,-4),(3,-4),(2.5,5.9)],[GR],YE,dep=1.8)
l=[(-3.6,-.54),(-3,-.58),(2.5,-.9),(3,-.93)]; v=(-1,30,34,180); M.poly(v,l+[(x,z-1.3) for x,z in l[::-1]],[GR],YE,dep=.8); M.poly(v,l+[(x,z+.9) for x,z in l[::-1]],[YE],GR,dep=.8)
M.poly((-10,25,34,95),[(1.6,-1.0),(5.6,-1.0),(5.6,-1.42),(1.6,-1.42)],[GR],YE); M.specks(.3,zone=lambda C:C[:,2]<72)
M.save("leak/final0.npz")
