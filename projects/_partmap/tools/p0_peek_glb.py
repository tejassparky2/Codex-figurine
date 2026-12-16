import numpy as np, sys, time
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/scripts"]
from glbread import GLB
g=GLB(R+"/projects/couple_bust_glasses_saree/models/couple_bust_textured.glb")
for mi,world,name in g._walk():
    mesh=g.gltf["meshes"][mi]
    for prim in mesh["primitives"]:
        at=prim["attributes"]; print(name, at.keys(), "mode",prim.get("mode",4)); print(world.round(4))
        pos=np.asarray(g.accessor(at["POSITION"]),np.float64); print("pos",pos.min(0),pos.max(0))
        tex,fac=g._material_color(prim.get("material")); print("tex",None if tex is None else tex.shape,fac)
        uv=np.asarray(g.accessor(at["TEXCOORD_0"])); print("uv",uv.min(0),uv.max(0),uv.dtype)
print(g.gltf.get("materials"))
print([ (i.get("mimeType"),) for i in g.gltf.get("images",[])])
z=np.load(R+"/projects/couple_bust_glasses_saree/intake/mesh.npz"); print({k:(z[k].shape,str(z[k].dtype)) for k in z.files}); print(z["v"].min(0),z["v"].max(0))
z=np.load(R+"/projects/couple_bust_glasses_saree/color_tseg/work/colour.npz"); print(z["v"].min(0),z["v"].max(0))
