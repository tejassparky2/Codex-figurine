import sys,numpy as np; sys.path[:0]=[".","tools","../../../../scripts"]; import rv,pal
out=sys.argv[1]; o=[]; H=list(pal.PREVIEW_HEX); H[0]="#B8806A"
for p in sys.argv[2:]:
    z=np.load(p); lk=rv.Look(z["v"].astype(float),z["f"],z["l"].astype(int),H)
    for y,e in ((0,0),(22,4),(38,6),(60,5),(80,5),(38,50),(100,10),(38,-30)): o.append(rv.label(lk.shot(np.array((-11.5,-17,84)),8,y,e,640,mode="lit")[0],f"{p} {y} {e}"))
rv.grid(o,4).save(out,quality=92)
