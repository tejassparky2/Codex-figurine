"""the four pieces apart, glue faces purple -> renders/ready/glue_guide.jpg"""
import sys; sys.path.insert(0,"projects/family_four_heart/color_r1/tools")
from common import *; import numpy as np, cv2, rv
D="C:/Users/tejas/Documents/figurines/projects/family_four_heart/"; C=["#E6BAA8","#202020","#F2F2F0","#5A3A2C","#F9A800","#C03028","#2F5FA8","#CDB08A","#7FB2E5","#8C979D","#F1B3C0","#B9A0E8"]
V=[];F=[];L=[];k=0
for n,dx in (("boy",-34),("dad",0),("mom",32),("girl",66)):
    z=np.load(D+f"ready/final/{n}.npz"); w=np.load(D+f"ready/w_{n}/{n}.npz"); l=w["l"].astype(int).copy(); c=z["cap"]&(z["v"][z["f"]][:,:,2].max(1)>.05); l[c]=11; v=z["v"]+[dx,0,0]; V.append(v);F.append(z["f"].astype(np.int64)+k);L.append(l);k+=len(v)
V=np.vstack(V); cx=(V[:,0].min()+V[:,0].max())/2; g=rv.Look(V,np.vstack(F),np.concatenate(L),C); o=[]
for t,yw in (("FRONT: Boy, Dad, Mom, Girl (purple = glue)",0),("BACK",180)):
    im=np.asarray(g.shot(np.array([cx,0,76]),108,yw,0,2000,mode="lit")[0])[...,:3].copy(); h=im.shape[0]; im=im[int(h*.1):int(h*.88)].copy(); cv2.putText(im,t,(30,50),0,1.4,(20,20,20),2,cv2.LINE_AA); o.append(im)
cv2.imwrite(D+"renders/ready/glue_guide.jpg",np.vstack(o)[...,::-1],[1,88])
