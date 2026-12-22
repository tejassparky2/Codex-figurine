"""r5_unprot_mouth.py IN OUT : free the teeth (protect off in the mouth box) so one bare_edge pass can put the teeth edge on the clay fold; r5_protect restores it after."""
from c5 import *
D=load(sys.argv[1]); Q=hf(D); mo=(np.abs(Q[:,0]-5.2)<6.2)&(np.abs(Q[:,2]+6.4)<2.4)&(Q[:,1]<9); print("unprotected in the mouth box",(D["protect"]&mo).sum()); D["protect"]=D["protect"]&~mo; save(sys.argv[2],D)
