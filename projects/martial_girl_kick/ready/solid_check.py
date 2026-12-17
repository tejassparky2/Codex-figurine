"""is each limb really solid in the G-code? printed plastic volume in a small ball-cylinder at the limb against the full volume there. solid_check.py GCODE NPZ FILE.3mf"""
import sys,re,zipfile,numpy as np
g,npz,f=sys.argv[1:4]; w=np.load(npz); zi=zipfile.ZipFile(f); nm=[n for n in zi.namelist() if n.startswith("3D/Objects/")][0]
v0=np.array([float(x) for x in re.search(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',zi.read(nm)).groups()]); off=v0-w["v"][0]
T=np.array([float(x) for x in re.search(rb'<item [^>]*transform="([^"]+)"',zi.read("3D/3dmodel.model")).group(1).split()]).reshape(4,3); to=lambda p:(np.asarray(p,float)+off)@T[:3]+T[3]
S={"neck":(-12.9,4.7,90.8),"floor wrist":(-35.5,.8,21.5),"standing ankle":(64.5,22.3,12.5),"raised wrist":(5.9,9.3,125.9),"raised ankle":(73.2,14.9,130.3),"(thigh, not boxed)":(38,8,52)}
P=[];x=y=z=0;typ=""
for L in open(g,errors="ignore"):
    if L.startswith(";Z:"): z=float(L[3:])
    elif L.startswith(";TYPE:"): typ=L[6:].strip()
    elif L[:3] in("G1 ","G2 ","G3 "):
        d={q[0]:q[1:] for q in L.split(";")[0].split()[1:]}
        try: nx,ny,e=float(d.get("X",x)),float(d.get("Y",y)),float(d.get("E",0))
        except ValueError: continue
        l=((nx-x)**2+(ny-y)**2)**.5
        if e>0 and l>0 and not typ.startswith(("Support","Prime")):
            n=max(1,int(l/.5)); t=(np.arange(n)+.5)/n
            P.append(np.c_[x+(nx-x)*t,y+(ny-y)*t,np.full(n,z),np.full(n,e*2.405/n)])
        x,y=nx,ny
P=np.vstack(P); print("plate xy of the model",P[:,:2].min(0).round(),P[:,:2].max(0).round())
for n,c in S.items():
    p=to(c); d=np.linalg.norm(P[:,:3]-p-[0,0,.08],axis=1); r=5.; print(n,"plate",p.round(1),"filled",round(100*P[d<r,3].sum()/(4/3*np.pi*r**3)),"% in a 10 mm ball")
