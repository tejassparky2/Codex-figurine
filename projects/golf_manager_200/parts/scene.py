"""scene.py : everything of order 62 that exists, on the base, in spool colours (pictures) -> parts/a/scene.npz + renders/Golf-scene.jpg"""
import sys,json; sys.path[:0]=['scripts']; import numpy as np,quick_render as Q; from PIL import Image,ImageDraw,ImageFont; J='projects/golf_manager_200/'; A=J+'parts/a/'; pl=json.load(open(A+'place.json')); T=pl['top']-pl['deep']
C=['#E6BAA8','#17171A','#F4F4F2','#01387B','#D7CAAB','#E8B923','#4C2C21','#A9B1B5','#8D4931','#19A83A','#C8102E']; P=[]
def add(f,off=(0,0,0),map=None,rot=None):
    z=np.load(J+'parts/'+f+'.npz'); v=z['v'].astype(float); v=v if rot is None else v@np.array(rot,float).T; l=z['l'].astype(int); P.append((v+np.array(off,float),z['f'].astype(int),l if map is None else np.array(map)[l]))
m=(*pl['man'],T); b=(*pl['bag'],T); add('w/man',m); add('w/on_man',m); add('b/bag',(b[0],b[1],T+4.35),[3,8,7,5]); add('b/foot',b,[1]); add('a/flags_3d',b,[5,6]); add('a/brace_up',b,[5]); add('a/base_brown',map=[8]); add('a/base_green',map=[9]); add('a/base_sand',map=[4]); add('a/trophy_foot',(*pl['trophy'],T),[8]); add('a/gold_line',(0,0,pl['h1']),[5])
R=[[1,0,0],[0,0,-1],[0,1,0]]; add('a/pr_all'); add('a/plate_gold',(0,pl['plate_y'],pl['plate_z']+12),[5],R); add('a/plate_text',(0,pl['plate_y'],pl['plate_z']+12),[6],R)
n=np.cumsum([0]+[len(p[0]) for p in P]); v=np.vstack([p[0] for p in P]); f=np.vstack([p[1]+n[i] for i,p in enumerate(P)]); l=np.concatenate([p[2] for p in P]); np.savez(A+'scene.npz',v=v,f=f,l=l); Q.shine(.25); S=Q.Studio(v.astype('f4'),f,l,C,5); w=sys.argv[1:] or ['front']; bx=[-120,145,-50,50,0,228]
if 'front' in w: S.shot(0,bx,2200,1950,elev=6,margin=.02).save(J+'renders/Golf-scene.jpg',quality=92)
if 'all' in w:
    I=Image.new('RGB',(2600,2000),'white')
    for i,(y,e) in enumerate(((0,8),(40,12),(180,8),(0,60))): I.paste(S.shot(y,bx,1290,990,elev=e,margin=.02),(i%2*1300+5,i//2*1000+5))
    I.save(J+'renders/Golf-scene-sides.jpg',quality=90)
