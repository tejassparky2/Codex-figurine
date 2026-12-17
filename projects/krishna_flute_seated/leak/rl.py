import sys,numpy as np; z=np.load(sys.argv[1]); np.savez(sys.argv[2],v=z["v"],f=z["f"],l=np.array([1,3,5,0,2,4])[z["l"].astype(int)])
