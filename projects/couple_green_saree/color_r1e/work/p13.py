import sys, numpy as np
sys.path.insert(0,'color_r1e'); import r1e, rv
z=r1e.load(sys.argv[1],'groom'); lk=rv.Look(z['V'],z['f'],z['l'])
p=tuple(float(x) for x in sys.argv[3].split(',')); half=float(sys.argv[4])
t=[]
for v in sys.argv[5:]:
    y,e=(int(x) for x in v.split(','))
    t+=[rv.label(lk.shot(p,half,y,e,600,mode='grey')[0],f'grey y{y} e{e}'),rv.label(lk.shot(p,half,y,e,600)[0],f'y{y} e{e}')]
rv.grid(t,4).save(sys.argv[2])
