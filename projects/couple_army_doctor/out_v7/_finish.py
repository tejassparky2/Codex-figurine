
from _audit_tools import job, out, raster, img, panels
import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

data = out/'_paint_v7.npz'
with np.load(data) as z:
    v,f,l = z['v'],z['f'],z['l']
mesh=trimesh.Trimesh(v,f,process=False)
a,b=mesh.face_adjacency.T
name,yaw,box,elev,ppm=panels[2]
ids,_=raster(v,f,yaw,box,elev,ppm=68)
xx=box[0]+(np.arange(ids.shape[1])[None,:]+.5)/68
zz=box[3]-(np.arange(ids.shape[0])[:,None]+.5)/68
for old,new,region in [
    (2,3,(xx>3.25)&(xx<4.6)&(zz>101.3)&(zz<103.4)),
    (4,2,(xx>11.55)&(xx<13.1)&(zz>98.7)&(zz<103.65)),
]:
    seen=np.unique(ids[region&(ids>=0)])
    seed=seen[l[seen]==old]
    idx=np.flatnonzero(l==old)
    joined=(l[a]==old)&(l[b]==old)
    edges=np.searchsorted(idx,np.column_stack((a[joined],b[joined])))
    n,comp=connected_components(coo_matrix((np.ones(len(edges)),edges.T),shape=(len(idx),len(idx))),directed=False)
    area=np.bincount(comp,weights=mesh.area_faces[idx],minlength=n)
    ids_of=np.unique(comp[np.searchsorted(idx,seed)])
    small=ids_of[area[ids_of]<.45]
    repainted=idx[np.isin(comp,small)]
    print('stethoscope area',old,'to',new,len(repainted),'faces',area[small], flush=True)
    l[repainted]=new

out_mesh=out/'_paint_v7_export.npz'
np.savez(out_mesh,v=v,f=f,l=l)

def detail_sheet():
    tiles=[]
    for title, box in [('Officer',(-14,132,-1,140)),('Doctor',(-1.35,120.4,7.4,125.8))]:
        ids,_=raster(v,f,0,box,ppm=65)
        tiles.append((title,img(ids,l)))
    sheet=Image.new('RGB',(sum(im.width for _,im in tiles)+48,max(im.height for _,im in tiles)+56),'white')
    draw=ImageDraw.Draw(sheet)
    x=16
    for title,im in tiles:
        draw.text((x,12),title,fill='#202024')
        sheet.paste(im,(x,40))
        x+=im.width+16
    sheet.save(out/'Couple-army-doctor-v7-face-detail.png')
detail_sheet()


