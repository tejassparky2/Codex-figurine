"""small hand repairs seen from one view: retouch.py IN OUT spec.json
spec = [{"view":[x,y,z,yaw,el],"half":5,"poly":[[x,z],...] (mm, numbers of the gz.py grid),"to":1,"from":[0],"deep":0.35}]: the faces you SEE inside the outline (within `deep` mm of the front surface) get the colour; mesh cut along the outline, shape unchanged"""
from lash import *; import json
class VE(View):
    def __init__(s,M,v,hw,ppm=60):
        s.c=np.array(v[:3],float); s.hw=hw; s.ppm=ppm; s.ids,s.f=RD.ortho(RD.EmbreeIds(M.V,M.F),None,RD.view_dir(v[3],v[4]),s.c,hw,hw,ppm); ok=s.ids>=0; C=M.C[np.clip(s.ids,0,None)]; D=np.where(ok,(C-s.c)@s.f["d"],np.nan); s.front=D
M=Mesh(sys.argv[1])
for q in json.load(open(sys.argv[3])):
    W=VE(M,q["view"],q["half"]); im=ndi.gaussian_filter(W.sd(np.array(q["poly"],float)),1.); F0=W.front; bad=np.isnan(F0); F0=np.where(bad,np.nanmedian(F0),F0); k=q.get("deep",.35)
    def near(X): return np.abs(W.dep(X)-W.at(F0,X,0))<k
    m=np.linalg.norm(M.V-W.c,axis=1)<W.hw*1.6; sv=np.full(len(M.V),np.nan); X=M.V[m]; t=W.at(im,X); t[(np.abs(t)>.3)|~near(X)]=np.nan; sv[m]=t; M.cut(sv); C=M.C; i=np.flatnonzero((np.linalg.norm(C-W.c,axis=1)<W.hw*1.6)&np.isin(M.L,q.get("from",[0]))); X=C[i]; g=i[(W.at(im,X)>0)&near(X)]; print(q.get("name",""),"mm2",M.A[g].sum().round(2)); M.L[g]=q["to"]
M.specks(.05,zone=lambda C:np.ones(len(C),bool)) if False else None
M.save(sys.argv[2])
