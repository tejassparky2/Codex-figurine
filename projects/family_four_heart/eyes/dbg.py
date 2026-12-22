from lash import *
exec(open("eyes/boy.py").read().split("for nm,view")[0].replace("from lash import *",""))
view=(-30,-15,88,0); top=[(-1.6,1.5),(-1.6,2.88),(-1,2.95),(-.4,2.93),(.3,2.75),(1.0,2.3),(1.47,1.75),(1.77,1.2),(1.93,.7),(1.98,.2),(1.93,-.25),(1.72,-.75),(1.4,-1.6),(-.6,-2.6),(-3.6,-.5)]
W=View(M,view); P=np.r_[spl(top[1:-3],False),np.array(top[-3:]+top[:1])]; im=ndi.gaussian_filter(W.sd(P),2)
w,V=flat(M,W,im,lambda x,z:(x>-.1)&(z>-.85)&(z<3.3)); mv=np.linalg.norm(V-M.V,axis=1)
i=np.flatnonzero(np.linalg.norm(M.C-W.c,axis=1)<9); q=W.xy(M.C[i]); n=(np.abs(q[:,0]-2.25)<.12)&(np.abs(q[:,1]+.05)<.12); n2=i[n]; s=np.zeros(len(M.F),bool); s[w]=1
for k in n2[:40]: print(M.C[k].round(2),"dep",W.dep(M.C[k:k+1]).round(2),"sd",W.at(im,M.C[k:k+1]).round(2),"in",s[k],"move",mv[M.F[k]].round(2))
