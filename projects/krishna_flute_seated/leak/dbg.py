import sys; sys.path.insert(0,"leak"); from tr import *
M=Mesh("leak/f1.npz"); c=np.array([38,-20,7.]); ids,f=RD.ortho(RD.EmbreeIds(M.V,M.F),None,RD.view_dir(-20,0),c,6,6,40); C=M.C
for x,y in [(3.45,3),(3.6,1.2),(4.4,-3),(4.35,-3.1),(5,0),(3,0)]:
    i=ids[int((6-y)*40),int((x+6)*40)]; print(x,y,i,M.L[i],C[i].round(2),"proj",(RD.project(f,C[i][None])[0]/40-[6,6]).round(2),"depth",((C[i]-c)@f["d"]).round(2))
P=np.array([[40,220,220],[130,160,230],[20,20,20],[255,255,255],[50,220,255],[30,160,30]]); P=np.array([[168,186,230],[20,20,20],[255,255,255],[39,162,201],[77,225,255],[27,181,0]],np.uint8)
ids,f=RD.ortho(RD.EmbreeIds(M.V,M.F),None,RD.view_dir(-20,0),c,6,6,80); im=P[M.L[np.clip(ids,0,None)]]; im[ids<0]=245
n=M.nrm()[np.clip(ids,0,None)]; s=(.6+.4*np.abs(n@np.array([.3,-.5,.8])))[...,None]; cv2.imwrite("leak/d.jpg",(im*s).clip(0,255).astype("u1"))
