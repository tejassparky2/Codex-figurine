"""The sign on the CREAM wall with three kinds of letters: all gold | gold with a thin black edge | on a black plate."""
import json,os,numpy as np,trimesh,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
D='projects/studio_wall/w/s/'; OLD=sys.argv[1]+'/sign_before/'; J=json.load(open(D+'sign.json')); I=J['pieces']; IO=json.load(open(OLD+'sign.json'))['pieces']; out=[]
for name in ('gold','edge','plate'):
    V=[];F=[];L=[];n=0
    def put(v,f,k):
        global n; V.append(np.c_[v[:,0],-v[:,2],v[:,1]]); F.append(f+n); L.append(np.full(len(f),k)); n+=len(v)
    for p in list(I)+(['word1','word2','word3'] if name=='plate' else []):
        w=p.startswith('letter') or p.startswith('word')
        if p.startswith('letter') and name=='plate': continue
        for k,c in enumerate(('black','brown','gold','light')):
            f=(OLD if p.startswith('word') else D)+f'{p}_{c}.npz'
            if not os.path.exists(f) or (name=='gold' and p.startswith('letter') and c=='black'): continue
            z=np.load(f); v=z['v'].copy(); 
            if name=='gold' and p.startswith('letter'): v[:,2]=np.where(v[:,2]<7,0,v[:,2])
            put(v+np.r_[(IO if p.startswith('word') else I)[p]['centre'],0]+[0,-244 if w else 0,0 if w else 20],z['f'],k)
    b=trimesh.creation.box((760,640,4)); put(b.vertices+[0,-65,-2],b.faces,4); np.savez(D+f'ch_{name}.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(L))
    subprocess.run([sys.executable,'scripts/quick_render.py',D+f'ch_{name}',D+f'ch_{name}.npz','--pal','#17171A,#4C2C21,#D9A62E,#F6F6F4,#D9D8CE','--shot','front:0','--size','1200x1040'],check=True,capture_output=True)
    out.append(Image.open(D+f'ch_{name}_front.png').convert('RGB'))
f=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',46); s=Image.new('RGB',(3000,960),'white')
for i,(t,im) in enumerate(zip(('1  All gold','2  Gold with a thin black edge','3  Black plate behind'),out)): c=im.crop((110,150,1090,960)); s.paste(c.resize((980,810)),(i*1005,110)); ImageDraw.Draw(s).text((i*1005+490,55),t,fill='black',font=f,anchor='mm')
s.save('projects/studio_wall/Y3D-Sign-cream-wall-3-choices.jpg',quality=90)
