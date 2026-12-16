"""join.py IN : cut area of the index finger + thumb at every height (solid join?), 0.4 mm nozzle"""
import sys, numpy as np, manifold3d as M
z=np.load(sys.argv[1]); m=M.Manifold(M.Mesh(z["v"].astype(np.float32),z["f"].astype(np.uint32))); print(m.status())
for h in np.arange(80.5,88.6,0.25):
    o=[]
    for c in m.slice(float(h)).decompose():
        b=np.array(c.bounds()); x=(b[0]+b[2])/2; y=(b[1]+b[3])/2
        if -13<x<-6 and -22<y<-10: o.append("%.2f mm2 x %.1f..%.1f y %.1f..%.1f"%(c.area(),b[0],b[2],b[1],b[3]))
    print(round(h,2),o)
