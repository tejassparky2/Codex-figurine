"""Printed kurta boy (upright READY file) against the pockets of both bases + balance.  Run from the repo root."""
import sys, json, zipfile, re, numpy as np, cv2
K="projects/kurta_boy_pixar/"; z=zipfile.ZipFile(K+"models/print_ready/KurtaBoy-150mm-U1-upright-READY.3mf"); best=None
for n in z.namelist():
    if n.endswith(".model"):
        b=z.read(n); v=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),dtype=float); t=np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',b),dtype=np.int64)
        if len(t) and (best is None or len(t)>len(best[1])): best=(v,t)
V,F=best; P=np.load(K+"ready_r2/kurta_soled.npz"); PV,PF=P["v"].astype(float),P["f"].astype(np.int64); print("size diff mm",np.abs(np.ptp(V,0)-np.ptp(PV,0)).max().round(4)); V=V-V.min(0)+PV.min(0)
def ras(V,F,lo,hw):
    m=V[F][:,:,2].max(1)<V[:,2].min()+.05; im=np.zeros((hw[1],hw[0]),np.uint8)
    for q in ((V[F[m]][:,:,:2]-lo)*10).round().astype(np.int32): cv2.fillConvexPoly(im,q,1)
    return im>0
lo=PV.min(0)[:2]-3; hw=((np.ptp(PV,0)[:2]+6)*10).astype(int); A,B=ras(PV,PF,lo,hw),ras(V,F,lo,hw); print("soles mm2",A.sum()/100,B.sum()/100,"IoU",round((A&B).sum()/(A|B).sum(),3))
a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; w=np.einsum("ij,ij->i",a,np.cross(b,c))/6; g=((a+b+c)/4*w[:,None]).sum(0)/w.sum()
for d in ("base_text","base_plain","base_36"):
    fit=json.load(open(K+d+"/fit.json")); info=json.load(open(K+d+"/KurtaBoy-base.base.json")); h=cv2.convexHull(np.array([q for c in fit["contact"] for q in c],np.float32)); o=np.array(info["figure_offset_mm"]); print(d,"centre of mass inside soles' outline by %.1f mm"%cv2.pointPolygonTest(h,(float(g[0]),float(g[1])),True),"| on base x,y",(g[:2]+o[:2]).round(1),"base",info["base_mm"],"| figure box on base",(PV.min(0)[:2]+o[:2]).round(1),(PV.max(0)[:2]+o[:2]).round(1))
