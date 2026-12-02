from pathlib import Path
import trimesh,numpy as np,json
root=Path(__file__).resolve().parent
for who in ['bride','groom']:
    m=trimesh.load(root/'models'/f'{who}_textured.glb',process=False).to_geometry()
    v=m.vertices[:,[0,2,1]].copy();v[:,1]*=-1;v*=150/v[:,2].max()
    c=m.visual.material.to_color(m.visual.uv)[:,:3].astype(float)
    dark=(c.max(1)<105)&(v[:,1]<-2)&(abs(v[:,0])<9)&(v[:,2]>115)&(v[:,2]<143)
    print(who,'dark frontal bins (z,count,xrange,y-median):')
    for z in np.arange(115,143,.5):
        mask=dark&(v[:,2]>=z)&(v[:,2]<z+.5)
        if mask.sum()>30:
            a=v[mask];print(round(z,1),len(a),np.percentile(a[:,0],[5,95]).round(2),np.median(a[:,1]).round(2))
    red=(c[:,0]>1.4*c[:,1])&(c[:,0]>1.15*c[:,2])&(v[:,1]<-3)&(abs(v[:,0])<6)&(v[:,2]>110)&(v[:,2]<137)
    print('red face bounds',np.percentile(v[red],[5,50,95],axis=0).round(3))
    print('sagittal front at z:')
    for z in np.arange(116,145,1):
        a=v[(abs(v[:,0])<.7)&(abs(v[:,2]-z)<.3)]
        if len(a): print(z,round(np.min(a[:,1]),3))
