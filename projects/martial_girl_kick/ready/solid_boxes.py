"""LOCAL solid spots: one modifier box per limb (100 % infill, 6 walls), instead of a height band that also fills the whole head solid (137 g, hours).
solid_boxes.py IN.3mf OUT.3mf NPZ 'name=x,y,z/ax,ay,az/halfwide,halfdeep,halflong' ...   coordinates = the npz (model mm, upright)"""
import sys,re,zipfile,numpy as np
DENS=next((q[10:] for q in sys.argv if q.startswith('--density=')),'100%'); sys.argv=[q for q in sys.argv if not q.startswith('--density=')]      # --density=50% : a heavier part, not a solid one
IO='--infill-only' in sys.argv; sys.argv=[q for q in sys.argv if q!='--infill-only']      # no wall change = no line on the skin (owner 2026-12-20)
src,dst,npz=sys.argv[1:4]; zi=zipfile.ZipFile(src); nm=[n for n in zi.namelist() if n.startswith("3D/Objects/") and n.endswith(".model")][0]; b=zi.read(nm)
v0=np.array([float(x) for x in re.search(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b).groups()]); off=v0-np.load(npz)["v"][0]
Q=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]; obj=b"";comp="";part=""
for i,a in enumerate(sys.argv[4:]):
    n,s=a.split("="); c,ax,h=[np.array(t.split(","),float) for t in s.split("/")]; ax/=np.linalg.norm(ax); u=np.cross(ax,[0,0,1] if abs(ax[2])<.9 else [0,1,0]); u/=np.linalg.norm(u); w=np.cross(ax,u); k=3+i
    P=[c+off+u*h[0]*x+w*h[1]*y+ax*h[2]*z for z in(-1,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]; P=np.array(P); t=np.array(Q)
    if np.einsum("i,i",np.cross(P[t[0,1]]-P[t[0,0]],P[t[0,2]]-P[t[0,0]]),P[t[0]].mean(0)-P.mean(0))<0: t=t[:,::-1]
    vol=sum(np.dot(P[x],np.cross(P[y],P[z])) for x,y,z in t-0)/6; assert abs(vol-8*h.prod())<1e-2*vol,(n,vol,8*h.prod())
    obj+=(f'  <object id="{k}" p:UUID="0001000{k}-b206-40ff-9872-83e8017abed1" type="model">\n   <mesh>\n    <vertices>\n'+"".join(f'     <vertex x="{p[0]:.5f}" y="{p[1]:.5f}" z="{p[2]:.5f}"/>\n' for p in P)+"    </vertices>\n    <triangles>\n"+"".join(f'     <triangle v1="{x}" v2="{y}" v3="{z}"/>\n' for x,y,z in t)+"    </triangles>\n   </mesh>\n  </object>\n").encode()
    comp+=f'    <component p:path="/{nm}" objectid="{k}" p:UUID="0001000{k}-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
    part+=f'    <part id="{k}" subtype="modifier_part">\n      <metadata key="name" value="solid {n}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="0"/>\n      <metadata key="sparse_infill_density" value="'+DENS+'"/>\n'+('' if IO else '      <metadata key="wall_loops" value="6"/>\n')+'      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n'
    print(n,"centre",c,"half",h)
def one(t,a,bb): assert t.count(a)==1,(a,t.count(a)); return t.replace(a,bb)
with zipfile.ZipFile(dst,"w",zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename==nm: d=one(d,b"</resources>",obj+b" </resources>")
        elif it.filename=="3D/3dmodel.model": d=one(d.decode(),"   </components>",comp+"   </components>").encode()
        elif it.filename=="Metadata/model_settings.config": t=d.decode(); j=t.index("</object>"); j=t.rindex("</part>",0,j)+8; d=(t[:j].rstrip("\n")+"\n"+part+t[j:]).encode()
        zo.writestr(it,d)
print("wrote",dst)
