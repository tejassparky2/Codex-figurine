import sys,numpy as np; sys.path[:0]=[".","tools","../../../../scripts"]; import rv,pal
z=np.load(sys.argv[1]); lk=rv.Look(z["v"].astype(float),z["f"],z["l"].astype(int),pal.PREVIEW_HEX); o=[]
for y,md in ((0,"lit"),(30,"lit"),(60,"lit"),(90,"lit"),(120,"lit"),(-30,"lit"),(60,"grey"),(90,"grey")): o.append(rv.label(lk.shot(np.array((-22.,-3,88)),15,y,5,700,mode=md)[0],f"yaw {y}"))
rv.grid(o,4).save(sys.argv[2],quality=90)
