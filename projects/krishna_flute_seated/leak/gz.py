"""clay | paint with a numbered 1 mm grid (offsets from the centre, screen x / up).  gz.py MODEL(p labels) OUT cols x,y,z,half,yaw,el ..."""
import sys,numpy as np,cv2; R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=z["l"].astype(int); l=np.array([1,3,5,0,2,4])[l] if "k" in sys.argv[3] else l; H=['#C9A227','#E6BAA8','#FFE14D','#26262C','#00B51B','#FFFFFF']; g=rv.Look(V,F,np.zeros(len(F),int),["#D0D0D0"]); p=rv.Look(V,F,l,H); cols=int(sys.argv[3].strip("k")); px=920; T=[]
for a in sys.argv[4:]:
    x,y,q,hw,yw,el=(list(map(float,a.split(",")))+[0])[:6]
    for k in (g,p):
        im=np.asarray(k.shot(np.array([x,y,q]),hw,yw,el,px,mode="lit")[0])[...,:3].copy(); st=1 if hw<14 else 2
        for t in np.arange(-int(hw),hw,st):
            i=int((t+hw)/(2*hw)*px); cv2.line(im,(i,0),(i,px),(0,120,200),1); cv2.line(im,(0,px-i),(px,px-i),(0,120,200),1); cv2.putText(im,f"{t:.0f}",(i+2,12),0,.45,(200,0,0),1); cv2.putText(im,f"{t:.0f}",(2,px-i-2),0,.45,(200,0,0),1)
        T.append(im)
T+=[np.full_like(T[0],255)]*(-len(T)%cols); cv2.imwrite(sys.argv[2],np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)])[...,::-1],[1,90])
