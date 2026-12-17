"""colours as printed (paint codes + pauses at the tilted height) read out of each READY-v2 file, against the mesh we meant to print"""
import re,zipfile,numpy as np,json
R="C:/Users/tejas/Documents/figurines/projects/family_four_heart/"; N="skin black white brown orange red blue beige denim grey pink".split(); I={n:i for i,n in enumerate(N)}
P={"boy":[["white"],["grey",35.04,"black"],["skin"],["orange",73.0,"blue"]],"dad":[["white"],["grey",48.74,"black"],["skin"],["brown"]],
   "mom":[["white",35.44,"beige"],["skin"],["red",71.96,"white"],["black"]],"girl":[["pink",26.02,"black"],["skin"],["denim"],["white"]]}
code={b"":0,b"4":0,b"8":1,b"0C":2,b"1C":3}
for n,h in P.items():
    z=zipfile.ZipFile(R+f"models/print_ready/Family4-{n.title()}-150mm-U1-tilt45-READY-v2.3mf"); m=[k for k in z.namelist() if k.endswith(".model") and "Objects" in k][0]; b=z.read(m); b=b[:b.index(b"</object>")]
    V=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b),float); T=re.findall(rb'<triangle ([^>]*)/>',b); F=np.empty((len(T),3),int); S=np.zeros(len(T),int)
    for i,t in enumerate(T):
        a=dict(re.findall(rb'(\w+)="([^"]*)"',t)); F[i]=int(a[b"v1"]),int(a[b"v2"]),int(a[b"v3"]); S[i]=code.get(a.get(b"paint_color",b""),-1)
    w=np.load(R+f"ready/w2_{n}/{n}.npz"); W,G,l=w["v"].astype(float),w["f"],w["l"].astype(int); c=np.cos(np.pi/4); zz=-c*W[:,1]+c*W[:,2]; zz-=zz.min(); H=zz[G].mean(1)      # tilt -45 about X
    same=len(F)==len(G) and bool((F==G).all()); ar=np.linalg.norm(np.cross(W[G[:,1]]-W[G[:,0]],W[G[:,2]]-W[G[:,0]]),axis=1)/2
    o=np.full(len(S),-1)
    for k,q in enumerate(h): s=S==k; o[s]=I[q[0]]; 
    for k,q in enumerate(h):
        if len(q)==3: o[(S==k)&(H>=q[1])]=I[q[2]]
    bad=o!=l; print(n,"faces",len(F),"same mesh",same,"unknown codes",(S<0).sum(),"top",zz.max().round(2),"wrong colour faces",bad.sum(),"mm2",ar[bad].sum().round(3),{(N[a],N[b]):int(((l==a)&(o==b)&bad).sum()) for a,b in set(zip(l[bad],o[bad]))})
