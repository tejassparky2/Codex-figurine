"""paint + mesh as they sit INSIDE the print file -> npz, compared with the mesh we meant to send. readback.py FILE.3mf W.npz OUT.npz"""
import sys,re,zipfile,numpy as np
zi=zipfile.ZipFile(sys.argv[1]); nm=[n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]; b=zi.read(nm); b=b[:b.index(b"</object>")]   # first object = the figure, the rest are solid-infill boxes
V=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),float); T=re.findall(rb'<triangle ([^>]*)/>',b); F=np.empty((len(T),3),int); S=np.zeros(len(T),int); code={b"4":0,b"8":1,b"0C":2,b"1C":3}
for i,t in enumerate(T):
    a=dict(re.findall(rb'(\w+)="([^"]*)"',t)); F[i]=int(a[b"v1"]),int(a[b"v2"]),int(a[b"v3"]); S[i]=code[a[b"paint_color"]] if b"paint_color" in a else 0
w=np.load(sys.argv[2]); l=w["l"].astype(int); want=np.array([0,2,1,3,3])[l]; off=V[0]-w["v"][0]
print("same faces",len(F)==len(l) and (F==w["f"]).all(),"| corners off by max mm",np.abs(V-off-w["v"]).max().round(4),"| wrong paint faces",int((S!=want).sum()))
h=(w["v"][:,2]-w["v"][:,1])*2**-.5; h=h-h.min(); fh=h[w["f"]]; print("yellow ends",fh[l==4].max().round(2),"black starts",fh[l==3].min().round(2))
# head 4 before the pause prints yellow, after it black: colour as it will come out
P=83.23; out=S.copy(); out[S==3]=np.where(fh[S==3].mean(1)<P,4,3); out=np.array([0,2,1,3,4])[out]; print("faces that come out in the wrong colour",int((out!=l).sum())); np.savez(sys.argv[3],v=V-off,f=F.astype(np.int32),l=out)
