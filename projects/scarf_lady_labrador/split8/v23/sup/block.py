"""block.py IN.3mf MODEL.npz OUT.3mf [first_layer] : no support may touch the dog's face: support BLOCKER on mouth, lips, tongue, teeth, nose, eyes and cheeks; the chin and the ears keep theirs.
(owner 2026-12-23, screenshot of his own slice: two branches in the mouth; my command-line slice had none, because it used a first layer of 0.16 and his Orca uses 0.20.)"""
import sys, zipfile, json, numpy as np; sys.path[:0]=['scripts']; import fast3mf
src,mod,out=sys.argv[1:4]; z=np.load(mod); V,F,L=z['v'].astype(float),z['f'],z['l']; C=V[F].mean(1); face=(C[:,0]>25)&(C[:,0]<57)&(C[:,1]<-28)&(C[:,2]<102); mouth=face&np.isin(L,(1,7))&(C[:,2]>73); sel=mouth|(face&(C[:,2]>76.0)); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; print('blocked mm2',A[sel].sum().round(1),'faces',sel.sum())
a=zipfile.ZipFile(src); w=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6)
for i in a.infolist():
    x=a.read(i.filename)
    if 'Objects/' in i.filename and i.filename.endswith('.model'): x=fast3mf.set_support_paint(x,sel if '--none' not in sys.argv else np.zeros(len(sel),bool),'8')
    if i.filename.endswith('project_settings.config'):
        c=json.loads(x); print('first layer in the file',c.get('initial_layer_print_height'),'differs list',[q for q in str(c.get('different_settings_to_system')).split(';') if 'layer' in q or 'support' in q][:20])
        if len(sys.argv)>4 and sys.argv[4][0].isdigit(): c['initial_layer_print_height']=sys.argv[4]; x=json.dumps(c,indent=4).encode()
    w.writestr(i.filename,x)
w.close()
