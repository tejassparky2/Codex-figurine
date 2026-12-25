"""The tagline read back from its print file, under the letters, on the dark wall: straight, from the side, and the back of one word."""
import json,sys,numpy as np,trimesh,subprocess
from PIL import Image,ImageDraw,ImageFont
D='projects/studio_wall/w/s/'; J=json.load(open(D+'sign.json')); I=J['pieces']; UP=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]]; W=J['tagline']['words']
sc=trimesh.load('projects/studio_wall/Y3D-Sign-5-tagline-A1.3mf'); ms=list(sc.dump()); print(len(ms),'solids in the file'); left=[]
for g in ms: print(g.extents.round(1),g.is_watertight,end=' | ')
bl=[g for g in ms if g.bounds[0][2]<.5+min(m.bounds[0][2] for m in ms)]; z0=min(m.bounds[0][2] for m in ms); parts=[]; used=set()
for g in bl:
    size=lambda i:abs(g.extents[0]-(W[i]['bounds'][2]-W[i]['bounds'][0]))+abs(g.extents[1]-(W[i]['bounds'][3]-W[i]['bounds'][1]))
    i=min((i for i in range(4) if i not in used),key=size); used.add(i); assert size(i)<.2; q=(g.bounds[0]+g.bounds[1])/2; q[2]=z0; t=np.r_[W[i]['centre'],0]-q; parts.append((UP(g.vertices+t),g.faces,0))
    for h in ms:
        if h is not g and h.bounds[0][2]>z0+.5 and h.bounds[0][0]>g.bounds[0][0]-.5 and h.bounds[1][0]<g.bounds[1][0]+.5 and h.bounds[0][1]>g.bounds[0][1]-.5 and h.bounds[1][1]<g.bounds[1][1]+.5: parts.append((UP(h.vertices+t),h.faces,1))
for p in range(7): z=np.load(f'{D}letter{p}_gold.npz'); parts.append((UP(z['v']+np.r_[I[f'letter{p}']['centre'],0]),z['f'],1))
def save(n,ps): V=np.vstack([v[t].reshape(-1,3) for v,t,l in ps]); np.savez(D+n+'.npz',v=V,f=np.arange(len(V)).reshape(-1,3),l=np.concatenate([np.full(len(t),l) for v,t,l in ps]))
b=trimesh.creation.box((600,250,4)); save('g_wall',parts+[(UP(b.vertices+[0,-38,-2.1]),b.faces,2)]); w0=[p for p in parts if p[0][:,0].max()<-70 and p[0][:,2].max()<-46]; save('g_back',w0)
def shot(n,s,sz): subprocess.run([sys.executable,'scripts/quick_render.py',D+n,D+n+'.npz','--pal','#17171A,#D9A62E,#232326','--shot',s,'--size',sz],check=True,capture_output=True); return Image.open(f"{D}{n}_{s.split(':')[0]}.png").convert('RGB')
A,B,C=shot('g_wall','a:0','2000x900'),shot('g_wall','b:30','2000x900'),shot('g_back','c:180','1600x600'); A.save(D+'g_a.png'); B.save(D+'g_b.png'); C.save(D+'g_c.png')
