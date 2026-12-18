"""gcode_time.py plate_1.gcode : where a print's time goes, per feature (moves only, no acceleration, so under the slicer total) + tool-change count.
Boy 2026-12-18 (slicer 7 h 15): prime tower 104 min of 252 move-min, 873 tool changes x 5 s = 73 min."""
import sys, re, math, collections
f=sys.argv[1]; x=y=z=0.0; F=3000.0; feat='start'; T=collections.Counter(); D=collections.Counter(); dwell=0; tc=0; layers_tc=collections.Counter(); L=0
rel=False
rx=re.compile(r'([XYZEF])(-?[\d.]+)')
for ln in open(f,encoding='utf8',errors='ignore'):
    if ln.startswith(';'):
        if ln.startswith(';TYPE:'): feat=ln[6:].strip()
        elif ln.startswith('; CP TOOLCHANGE START'): feat='TOOLCHANGE'
        elif ln.startswith('; CP TOOLCHANGE END'): feat='Prime tower'
        elif ln.startswith(';LAYER_CHANGE'): L+=1
        continue
    c=ln.split(';')[0].strip()
    if not c: continue
    w=c.split()[0]
    if w=='G91': rel=True; continue
    if w=='G90': rel=False; continue
    if w in('G0','G1','G2','G3'):
        d=dict((k,float(v)) for k,v in rx.findall(c))
        if 'F' in d: F=d['F']
        nx,ny,nz=((x+d.get('X',0),y+d.get('Y',0),z+d.get('Z',0)) if rel else (d.get('X',x),d.get('Y',y),d.get('Z',z)))
        dist=math.dist((x,y,z),(nx,ny,nz))
        if dist==0 and 'E' in d: dist=abs(d['E'])
        key=feat if 'E' in d and d.get('E',0)>0 else ('travel' if feat!='TOOLCHANGE' else 'TOOLCHANGE')
        if F>0: T[key]+=dist/F*60
        x,y,z=nx,ny,nz
    elif w=='G4':
        m=re.search(r'[PS]([\d.]+)',c)
        if m: s=float(m.group(1)); s=s/1000 if 'P' in c else s; T['dwell']+=s
    elif re.fullmatch(r'T\d',w): tc+=1
tot=sum(T.values())
print('tool changes (T commands):',tc,' layers:',L)
for k,v in T.most_common(): print(f'{k:28s} {v/60:7.1f} min  {100*v/tot:5.1f}%')
print('sum (no accel, so under the slicer)',round(tot/60),'min')
