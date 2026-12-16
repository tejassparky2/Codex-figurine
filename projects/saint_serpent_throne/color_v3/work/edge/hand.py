"""hand.py OUT saint.npz [mode] : the raised hand from 6 sides"""
import sys; out=sys.argv[1]; sp=sys.argv[2]
src=open("edge/look.py",encoding="utf8").read().split("S = {")[0].replace('out, sp, cp = sys.argv[1:4]','cp="edge/c4.npz"'); exec(src)
c=np.array((-17.,-26,80)); V1=[(0,0),(30,0),(-40,0),(60,0),(-80,0),(0,-40),(0,50),(150,10)]
if len(sys.argv)>3: lk=rv.Look(A[0],A[1],A[2],pal.PREVIEW_HEX)
t=[]
for y,e in V1:
    for m in ("grey","lit")[:2 if y==0 and e==0 else 1]: t.append(rv.label(lk.shot(c,11,y,e,600,mode=m)[0],f"yaw {y} el {e}"))
rv.grid(t,5).save(out,quality=92)
