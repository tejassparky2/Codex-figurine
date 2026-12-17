# cap faces -> label 11 (green) ; python capv.py in out
import sys,numpy as np
z=dict(np.load(sys.argv[1])); z["l"]=np.where(z["cap"]>0,11,z["l"]).astype(z["l"].dtype); np.savez(sys.argv[2],**z)
