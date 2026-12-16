import sys,json; sys.path[:0]=["../../scripts"]; import numpy as np, eye_opening as EO
fr=json.load(open("color_r1/work/frames.json"))
for n,p in (("groom","color_r3m/parts/groom.npz"),("bride","color_r3k/parts/bride.npz")):
    V,F,L,z=EO.load_mesh(p); t=EO.trace_person(V,F,fr[n]); D=EO.iris_discs(t["l"],t["r"])
    for k,d in zip("lr",D):
        q=t[k]; pi=EO.painted_iris(q,L); ol=q["outline_mm"]; print(n,k,"W %.2f H %.2f sure %s sup %.2f"%(q["W"],q["H"],q["sure"],q["support"]),"x",ol[:,0].min().round(2),ol[:,0].max().round(2),"y",ol[:,1].min().round(2),ol[:,1].max().round(2),"disc",{a:(round(float(b),2) if isinstance(b,(int,float,np.floating)) else b) for a,b in d.items() if a in("found","cx","cy","r","support","polarity")},"painted",{a:(round(float(b),2) if isinstance(b,(int,float,np.floating)) else '..') for a,b in (pi or {}).items()})
        np.savez(f"color_r3n/work/tr_{n}_{k}.npz",outline=ol,faces=q["faces"],eye=q["frame"]["eye"],R=q["frame"]["right"],U=q["frame"]["up"],N=q["frame"]["normal"],disc=[d["cx"],d["cy"],d["r"]],top=q["top"],corners=[c["mm"] for c in q["corners"]])
