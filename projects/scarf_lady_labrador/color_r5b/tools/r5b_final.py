"""r5b_final.py IN OUT : keys and dtypes exactly as color_r5/work/final_r5.npz; prints open / non-manifold edges."""
import sys, numpy as np; sys.path.insert(0,"C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r5/tools")
from c5 import edges
K=np.load("C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r5/work/final_r5.npz"); z=np.load(sys.argv[1])
out={k:z[k].astype(K[k].dtype) for k in K.files}; np.savez(sys.argv[2],**out)
print({k:(v.shape,str(v.dtype)) for k,v in out.items()}); print("open/nonmanifold",edges(out["f"].astype(np.int64)))
