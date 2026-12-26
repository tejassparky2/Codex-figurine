"""Which spool prints the thin OUTSIDE WALL of the prime tower at each height:  python scripts/qa/tower_wall.py plate_1.gcode [X Y]   (tower place, default x 119 y 188; 30 wide; the old left place: 15 150)
Saint v4, 26 Dec 2026: Dark Brown printed the whole wall from layer 239 on, the wall came loose (camera saw it from layer ~334), print lost at 356.  wipe_tower_filament N = one spool prints it all."""
import re,sys,math
pat=re.compile(r'([XYEF])(-?\d*\.?\d+)');typ='';x=y=0.;tool='?';L=0;len_={};R=[];x0=[9e9,-9e9]
def flush():
    if L and len_: t=max(len_,key=len_.get); R.append((L,t,round(len_[t]),''.join(sorted(tools))))
tools=set(); TX,TY=(float(sys.argv[2]),float(sys.argv[3])) if len(sys.argv)>3 else (119.,188.)
for ln in open(sys.argv[1],encoding='utf8',errors='replace'):
    if ln[0]==';':
        if ln.startswith(';LAYER_CHANGE'): flush(); L+=1; len_={}; tools={tool}
        elif ln.startswith(';TYPE:'): typ=ln[6:].strip(); 
        elif 'TOOLCHANGE START' in ln: tc=True
        elif 'TOOLCHANGE END' in ln: tc=False
    elif ln[0]=='T' and ln[1:2].isdigit(): tool=ln[1]; tools.add(tool)
    elif typ=='Prime tower' and ln.startswith('G1 '):
        d=dict(pat.findall(ln.split(';')[0])); nx,ny=float(d.get('X',x)),float(d.get('Y',y)); l=math.hypot(nx-x,ny-y)
        if float(d.get('E',0))>0 and 0<l<7 and (nx<TX+5 or nx>TX+30.6 or ny<TY+4 or ny>TY+30): len_[tool]=len_.get(tool,0)+l     # the thin outside wall only
        x,y=nx,ny
    elif ln.startswith('G1 '):
        d=dict(pat.findall(ln.split(';')[0])); x,y=float(d.get('X',x)),float(d.get('Y',y))
flush()
g=[]
for r in R:
    if g and g[-1][2]==r[1]: g[-1][1]=r[0]
    else: g.append([r[0],r[0],r[1],r[2]])
print(len(R),'layers with a wall;  from-to tool wall-mm'); 
import collections; print(collections.Counter(r[1] for r in R)); print([tuple(i) for i in g if i[1]-i[0]>=8 or len(g)<40][:60]); print('330-356:',''.join(r[1] for r in R if 330<=r[0]<=356),' 280-329:',''.join(r[1] for r in R if 280<=r[0]<330))
