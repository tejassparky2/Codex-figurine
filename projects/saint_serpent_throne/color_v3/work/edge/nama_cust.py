import sys, numpy as np; sys.path[:0]=[".","tools","../../../../scripts"]; import rv, pal
z=np.load("gluesim/cust2.npz"); lk=rv.Look(z["v"].astype(float),z["f"],np.load("gluesim/cust2_l.npy").astype(int),pal.PREVIEW_HEX); from PIL import Image
a=lk.shot(np.array((-13.,-14,92)),23,22,4,1400,mode="lit")[0]; b=lk.shot(np.array((-21.,-8,89)),15,60,8,1400,mode="lit")[0]
s=Image.new("RGB",(2840,1400),"white"); s.paste(a,(0,0)); s.paste(b,(1440,0)); s.save("../renders/v2/saint_namam_closeup.jpg",quality=94)
