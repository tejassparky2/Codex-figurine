"""colours as printed (paint codes + pause at the tilted height) read out of READY-v3, against the mesh we meant to print"""
import re,zipfile,numpy as np,json,sys
R="C:/Users/tejas/Documents/figurines/projects/birthday_dad_three_men/"; N="skin black white grey brown".split(); I={n:i for i,n in enumerate(N)}
z0=json.load(open(R+"ready/parts/birthday_dad-threemen-U1.3mf.placement.json"))["pauses"]; print("pauses",z0); assert len(z0)==1 and z0[0][1]==2; z0[0][0]=26.5
h=[["black"],["brown",z0[0][0],"white"],["grey"],["skin"]]; code={b"":0,b"4":0,b"8":1,b"0C":2,b"1C":3}
z=zipfile.ZipFile(R+"models/print_ready/ThreeMen-150mm-U1-tilt45-READY-v3-earlypause.3mf"); print(re.findall(r'"filament_colour": \[[^\]]*\]',z.read("Metadata/project_settings.config").decode())[0].replace("\n",""))
m=[k for k in z.namelist() if k.endswith(".model") and "Objects" in k][0]; b=z.read(m); b=b[:b.index(b"</object>")]; T=re.findall(rb'<triangle ([^>]*)/>',b); F=np.empty((len(T),3),int); S=np.zeros(len(T),int)
for i,t in enumerate(T):
    a=dict(re.findall(rb'(\w+)="([^"]*)"',t)); F[i]=int(a[b"v1"]),int(a[b"v2"]),int(a[b"v3"]); S[i]=code.get(a.get(b"paint_color",b""),-1)
w=np.load(R+"ready/w6.npz"); W,G,l=w["v"].astype(float),w["f"],w["l"].astype(int); c=np.cos(np.pi/4); zz=-c*W[:,1]+c*W[:,2]; zz-=zz.min(); H=zz[G].mean(1)
same=len(F)==len(G) and bool((F==G).all()); ar=np.linalg.norm(np.cross(W[G[:,1]]-W[G[:,0]],W[G[:,2]]-W[G[:,0]]),axis=1)/2; o=np.full(len(S),-1)
for k,q in enumerate(h):
    s=S==k; o[s]=I[q[0]]
    if len(q)==3: o[s&(H>=q[1])]=I[q[2]]
bad=o!=l; print("faces",len(F),"same mesh",same,"unknown codes",(S<0).sum(),"top",zz.max().round(2),"wrong colour faces",bad.sum(),"mm2",ar[bad].sum().round(3),{(N[a],N[b]):int(((l==a)&(o==b)&bad).sum()) for a,b in set(zip(l[bad],o[bad]))})
