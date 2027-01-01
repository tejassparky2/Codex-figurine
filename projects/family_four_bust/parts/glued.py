import sys,numpy as np
V,F,L,c=[],[],[],0
for k in ('father','mother','small'): z=np.load(f'{sys.argv[1]}/{k}.npz'); V.append(z['v']); F.append(z['f']+c); L.append(z['l']); c+=len(z['v'])
np.savez(sys.argv[2],v=np.concatenate(V),f=np.concatenate(F),l=np.concatenate(L))
