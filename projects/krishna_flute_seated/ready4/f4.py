import sys,json; sys.path.insert(0,'projects/krishna_flute_seated/ready4'); from fx import *
z=np.load(sys.argv[1]); b=RC.Crops(z['v'],z['f'],z['l'],HX,-1); R=json.load(open(W+'off.json')); ids=[int(x) for x in sys.argv[2].split(',')]; ims=[]
for i in ids:
    r=R[i-1]; at=np.array(r[3]); h=max(3.,min(6.,r[1]*.45+1.5)); y0,e0=r[4]
    y,e=max(((b.seen(at,y,e)*(1-.004*abs(e-20)),y,e) for y in range(-180,180,15) for e in (0,20,45)))[1:]
    ims.append((SF.ruler(SF.panel(b,at,h,y,e,HX)[0],f'{i} y{y} e{e}'),SF.ruler(SF.panel(b,at,h,y,e,HX,True)[0],f'{2*h:.0f} mm')))
s=360; c=Image.new('RGB',(6*s,-(-len(ims)//3)*s),'white')
for q,(o,k) in enumerate(ims): c.paste(o.resize((s,s)),(q%3*2*s,q//3*s)); c.paste(k.resize((s,s)),(q%3*2*s+s,q//3*s))
c.save(W+sys.argv[3],quality=92)
