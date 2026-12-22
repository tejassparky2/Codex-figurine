import sys; sys.path.insert(0,'.')
import numpy as np, job
from skimage.color import rgb2lab
z=job.load('base.npz'); rgb=z['rgb'].astype(float)/255
lab=rgb2lab(rgb[None])[0].astype(np.float32); np.save(job.W/'face_lab.npy',lab)
V=z['v'];F=z['f'];c=V[F].mean(1)
from scipy.cluster.vq import kmeans2
idx=np.random.default_rng(0).choice(len(lab),200000,replace=False)
cen,_=kmeans2(lab[idx].astype(float),14,seed=0,minit="++")
lb=np.argmin(((lab[:,None,:]-cen[None].astype(np.float32))**2).sum(2),1)
for k in np.argsort(cen[:,0]):
    s=lb==k; print(k, np.round(cen[k],1), int(s.sum()), 'z %.0f..%.0f med %.0f'%(np.percentile(c[s,2],2),np.percentile(c[s,2],98),np.median(c[s,2])))
