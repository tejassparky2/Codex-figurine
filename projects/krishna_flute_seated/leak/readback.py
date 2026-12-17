"""paint as it comes out of the print file, pauses included -> npz, compared with the mesh we meant to send.  readback.py FILE.3mf MESH.npz OUT.npz z1 z2 z3"""
import sys,re,zipfile,numpy as np
zi=zipfile.ZipFile(sys.argv[1]); nm=[n for n in zi.namelist() if n.endswith(".model") and "Objects" in n][0]; b=zi.read(nm); b=b[:b.index(b"</object>")]
V=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),float); T=re.findall(rb'<triangle ([^>]*)/>',b); F=np.empty((len(T),3),int); S=np.zeros(len(T),int); from collections import Counter; codes=Counter()
code={b"4":0,b"8":1,b"0C":2,b"1C":3}
for i,t in enumerate(T):
    a=dict(re.findall(rb'(\w+)="([^"]*)"',t)); F[i]=int(a[b"v1"]),int(a[b"v2"]),int(a[b"v3"]); p=a.get(b"paint_color",b"4"); codes[p]+=1; S[i]=code.get(p,-1)
print("codes",codes.most_common(8)); w=np.load(sys.argv[2]); l=w["l"].astype(int); off=V.min(0)-w["v"].min(0); print("keys",w.files,"faces",len(F),len(l),"same",len(F)==len(l) and bool((F==w["f"]).all()))
h=V[F][:,:,2].mean(1)-V[:,2].min(); z1,z2,z3=map(float,sys.argv[4:7])
# 0 gold 1 skin 2 yellow 3 black 4 green 5 white  = what each head prints at that height
o=S.copy(); o[S==2]=np.where(h[S==2]<z1,2,3); k=S==3; o[k]=np.where((h[k]>z2)&(h[k]<z3),5,4)
if len(F)==len(l):
    print("their label x ours"); M=np.zeros((l.max()+1,6),int); np.add.at(M,(l,o),1); print(M)
np.savez(sys.argv[3],v=V-off,f=F.astype(np.int32),l=o); print("bbox",w["v"].min(0).round(2),w["v"].max(0).round(2))
