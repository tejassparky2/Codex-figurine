import numpy as np, common as C, sys, os
from PIL import Image
tiles=[]
specs=[s.split(':') for s in sys.argv[1:]] or [('base','groom'),('base','bride')]
for f,who in specs:
    p = C.X/(f.replace('WHO', who) if 'WHO' in f else f'{f}/{who}.npz')
    d=C.load(p); C.fixed_mask(d,who); lk=C.look(d)
    o,r,u,n=C.frame(who); h=C.HEADS[who]
    for nm in ('eye_l','eye_r'):
        e=h[nm]; c=(np.array(e['inner'])+np.array(e['outer']))/2
        lab,ids,cam=C.label_image(lk,d,who,yaw=C.head_yaw(who)+float(os.environ.get('DBG_YAW','0')),elev=-h['pitch_deg'],ppm=80,half=float(os.environ.get('DBG_HALF','3.2')),p=c+u*float(os.environ.get('DBG_UP','0.4')))
        lab=np.where((ids>=0)&d['glasses'][np.maximum(ids,0)],8,lab)
        im=C.cls_to_rgb(lab)
        pi=cam.project(np.array([e['inner'],e['outer'],e['iris']]))[:,:2]
        for q in pi:
            x,y=int(q[0]),int(q[1]); im[max(y-3,0):y+4,max(x-3,0):x+4]=(255,0,255)
        tiles.append(C.tag(Image.fromarray(im).resize((480,480)),f'{f} {who} {nm}'))
n=len(tiles); W=Image.new('RGB',(480*4,480*((n+3)//4)),'white')
for i,t in enumerate(tiles): W.paste(t,((i%4)*480,(i//4)*480))
import os; W.save(C.X/os.environ.get('DBG_OUT','scores/lash_debug.png')); print('saved')
