"""before | now pairs (paint only, no grid) + whole front: before_now.py OLD.npz NEW.npz OUT.jpg"""
import sys,numpy as np,cv2; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
H="#E6BAA8,#34343A,#F4F4F2,#8C979D,#8D4931".split(",")
def look(p): z=np.load(p); return rv.Look(z["v"].astype(float),z["f"].astype(np.int64),z["l"].astype(int),H)
A,B=look(sys.argv[1]),look(sys.argv[2]); px=760; rows=[]
for name,x,y,q,hw,yw,el in [("Left man: eyebrow, from above",-18,-13,131,5,-60,50),("Dad: eyebrow end, from the side",9,-16,126,4.5,-50,40),("Dad: jacket edge",6,-8,95,6,60,0),("Dad: cuff",-3.6,-15.9,69.5,6,-30,50),("Right man: inside the collar",30,-3,106,6,25,10),("All three faces",0,-15,124,44,0,0)]:
    r=[]
    for t,L in (("before",A),("now",B)):
        im=np.asarray(L.shot(np.array([x,y,q],float),hw,yw,el,px if hw<20 else px,mode="lit")[0])[...,:3].copy()
        if hw>20: im=im[130:630]
        cv2.rectangle(im,(0,0),(px,44),(255,255,255),-1); cv2.putText(im,f"{name}: {t}",(10,30),cv2.FONT_HERSHEY_SIMPLEX,.75,(20,20,20),2,cv2.LINE_AA); im[:,-3:]=255; r.append(im)
    row=np.hstack(r); row[-4:]=255; rows.append(row)
cv2.imwrite(sys.argv[3],np.vstack(rows)[...,::-1],[1,92])
