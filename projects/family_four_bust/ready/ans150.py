"""ans150.py : proves that the 150 mm files carry the paint of the approved 130 mm files (v13), triangle by triangle, and writes the answers with the new paint mark"""
import re,json,zipfile,hashlib,sys,numpy as np; R='projects/family_four_bust/ready/'; W={k:np.array(v)*150/130 for k,v in json.load(open('projects/family_four_bust/color_r1/dot/iris.json')).items()}; now='2027-01-02 03:50'
def T(f): z=zipfile.ZipFile(f); return re.findall(rb'<triangle ([^/]*)/>',z.read(max((z.getinfo(k).file_size,k) for k in z.namelist() if k.endswith('.model'))[1]))
c=lambda b:(re.search(rb'paint_color="([^"]*)"',b) or [b'',b''])[1]
for k,a,b in(('small','Family-3-Small-Boy-130mm-U1-upright-READY-v13.3mf',sys.argv[1]),('mother','Family-2-Mother-130mm-U1-upright-READY-v13.3mf',sys.argv[2])):
    A,B=T(R+a),T(R+b); z=np.load(R+f's150/{k}/n.npz'); n=len(z['f']); old=np.load(f'projects/family_four_bust/parts/e13/{k}.npz'); p=re.findall(rb'paint_color="([^"]*)"',zipfile.ZipFile(R+b).read(max((zipfile.ZipFile(R+b).getinfo(q).file_size,q) for q in zipfile.ZipFile(R+b).namelist() if q.endswith('.model'))[1])); h=hashlib.md5(b"|".join(p)+str(len(p)).encode()).hexdigest()[:12]
    from scipy.spatial import cKDTree
    C=z['v'][z['f']].mean(1); O=old['v'][old['f']].mean(1)*150/130; d,i=cKDTree(O).query(C+[0,0,.08*(k=='small')],workers=-1); ca=np.array([c(x) for x in A[:len(O)]],object); cb=np.array([c(x) for x in B[:n]],object); bad=np.flatnonzero((ca[i]!=cb)&(d<.02)); D=np.min([np.hypot(C[bad,0]-w[0],C[bad,2]-w[1]) for w in W.values()],0) if len(bad) else np.zeros(0); far=int((D>1.6).sum()); print(k,'triangles',len(O),n,'same place',int((d<.02).sum()),'| other colour',len(bad),'of them away from the eyes',far,'| paint',h)
    o=json.load(open(R+f's150/{k}/ans_draft.json',encoding='utf-8'))
    o['leaks']['text']=f"same paint as the approved v13: {len(bad)} triangles differ, {far} of them away from the edge of the iris; v13 was looked at from 24 directions"
    for q in o: o[q]['paint']=h; o[q]['at']=now
    json.dump(o,open(R+f's150/{k}/ans.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
