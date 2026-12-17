import numpy as np, manifold3d as m3, sys
R="projects/couple_green_saree/color_v8/ready/"; Z=[np.load(R+p) for p in ("glasses/g_D.npz","final/bride_face3e.npz")]
mk=lambda z:m3.Manifold(m3.Mesh(vert_properties=np.ascontiguousarray(z["v"].astype("f4")),tri_verts=np.ascontiguousarray(z["f"].astype("u4"))))
G,B=map(mk,Z)
for el,az in ((-15,135),(-15,150),(0,120),(-30,150)):
    e,a=np.radians([el,az]); d=np.array([np.cos(e)*np.sin(a),np.cos(e)*np.cos(a),np.sin(e)])
    for s in (1,2,4):
        X=(G^B.translate((d*s).tolist())); c=sorted(X.decompose(),key=lambda m:-m.volume())[:5]; print(el,az,d.round(2),s,"mm:",round(X.volume(),1),[(round(m.volume(),1),np.round(m.bounding_box(),1).tolist()) for m in c if m.volume()>.5],flush=True)
