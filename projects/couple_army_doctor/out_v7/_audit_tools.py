
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

job = Path.cwd() / 'projects/couple_army_doctor'
out = job / 'out_v7'
source = job / 'fix_neon'
def load(name):
    with np.load(source / name) as z:
        return z['v'], z['f'], z['l']
v, f, old = load('fixed.npz')
u, g, original = load('neon_in.npz')
tri = v[f]
c = tri.mean(1)
pal = np.array([[230,186,168],[14,14,16],[241,236,225],[46,74,44],[255,204,51]], dtype=np.uint8)
original[original > 4] = 2

def raster(v, f, theta, box, elev=0, ppm=32):
    s, t = np.deg2rad([theta, elev])
    right = np.array([np.cos(s), -np.sin(s), 0.])
    forward = np.array([np.sin(s)*np.cos(t), np.cos(s)*np.cos(t), -np.sin(t)])
    up = np.cross(right, forward)
    minx, minz, maxx, maxz = box
    w,h = round((maxx-minx)*ppm),round((maxz-minz)*ppm)
    screen = np.column_stack(((v@right-minx)*ppm,(maxz-v@up)*ppm,v@forward))
    t3 = screen[f]
    l = np.floor(t3[:,:,:2].min(1)).astype(int)
    r = np.ceil(t3[:,:,:2].max(1)).astype(int)
    use = np.flatnonzero((l[:,0]<w)&(l[:,1]<h)&(r[:,0]>=0)&(r[:,1]>=0))
    zbuf = np.full((h,w), np.inf)
    ids = np.full((h,w), -1, dtype=np.int32)
    for i in use:
        x0,y0=np.maximum(l[i],0)
        x1,y1=np.minimum(r[i]+1,[w,h])
        a,b,d=t3[i]
        ab,ad=b-a,d-a
        det=ab[0]*ad[1]-ab[1]*ad[0]
        if abs(det)<1e-10: continue
        x=np.arange(x0,x1)[None,:]+.5-a[0]
        y=np.arange(y0,y1)[:,None]+.5-a[1]
        p=(ad[1]*x-ad[0]*y)/det
        q=(ab[0]*y-ab[1]*x)/det
        dep=a[2]+p*ab[2]+q*ad[2]
        zb=zbuf[y0:y1,x0:x1]
        take=(p>=-1e-9)&(q>=-1e-9)&(p+q<=1+1e-9)&(dep<zb)
        zb[take]=dep[take]
        ids[y0:y1,x0:x1][take]=i
    return ids, zbuf

def img(ids, labels, box=None, ppm=32, v=v, f=f):
    rgb=np.full((*ids.shape,3),255,dtype=np.uint8)
    hits=ids>=0
    rgb[hits]=pal[labels[ids[hits]]]
    im=Image.fromarray(rgb)
    if box:
        draw=ImageDraw.Draw(im)
        a,b,d,e=box
        for x in range(int(a)+1,int(d)):
            if x%2==0: draw.text(((x-a)*ppm,2),str(x),fill='#bf3070')
        for z in range(int(b)+1,int(e)):
            if z%2==0: draw.text((2,(e-z)*ppm),str(z),fill='#bf3070')
    return im

panels = [
    ('eye',0,(-3,118,8,126),0,62),
    ('collar',0,(-16,112,1,129),0,42),
    ('scope',0,(-1,87,19,107),0,36),
    ('bracelet',0,(16,72,26,82),0,57),
]
if __name__ == '__main__':
    for name, yaw, box, elev, ppm in panels:
        before,_=raster(u,g,yaw,box,elev,ppm)
        after,_=raster(v,f,yaw,box,elev,ppm)
        a=img(before,original,box,ppm)
        b=img(after,old,box,ppm)
        both=Image.new('RGB',(a.width*2,a.height),'white')
        both.paste(a,(0,0))
        both.paste(b,(a.width,0))
        both.save(out/f'_inspect_{name}.png')
        np.save(out/f'_map_{name}.npy',after)

