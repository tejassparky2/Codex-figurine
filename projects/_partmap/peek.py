import numpy as np, sys, time
R="C:/Users/tejas/Documents/figurines"
sys.path[:0]=[R+"/scripts"]
for w in ("groom","bride"):
    z=np.load(R+f"/projects/couple_bust_glasses_saree/color_r3p/parts/{w}.npz")
    print(w,{k:(z[k].shape,str(z[k].dtype)) for k in z.files})
    l=z["l"].astype(int); print("  labels",np.bincount(l),"gold",int(z["brush_gold"].sum()),"cap",int(z["cap"].sum()))
z=np.load(R+"/projects/couple_bust_glasses_saree/color_tseg/work/colour.npz")
print({k:(z[k].shape,str(z[k].dtype)) for k in z.files})
t=time.time()
from glbread import load_parts
import glbread
print([n for n in dir(glbread) if not n.startswith("_")])
P=load_parts(R+"/projects/couple_bust_glasses_saree/models/couple_bust_textured.glb")
print(len(P),time.time()-t)
for q in P: print(type(q), len(q), [ (type(x), getattr(x,'shape',None)) for x in q])
