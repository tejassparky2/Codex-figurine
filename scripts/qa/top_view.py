"""top_view.py plate_1.gcode OUT.png [px per mm=12] : a flat plate as it will look printed, drawn from the A1 / U1 G-code itself (every extrusion in its filament colour, prime tower left out) -> for letters, numbers, name plates."""
import sys,re,cv2,numpy as np
S=int(sys.argv[3]) if len(sys.argv)>3 else 12; x=y=0.; t=0; z=0.; ft=''; segs=[]; H=[]
for l in open(sys.argv[1],encoding='utf8',errors='replace'):
    if l.startswith('; filament_colour ='): H=[h.strip().strip('"') for h in l.split('=')[1].split(';')]
    if l.startswith(('; FEATURE:',';TYPE:')): ft=l.split(':')[1].strip()
    m=re.match(r'^T(\d)\b',l)
    if m and int(m[1])<8: t=int(m[1])
    if l.startswith('; Z_HEIGHT:') or l.startswith(';Z:'): z=float(l.split(':')[1])
    m=re.match(r'^G([0123]) ',l)
    if not m: continue
    d={k:float(v) for k,v in re.findall(r'([XYEIJ])(-?[\d.]+)',l)}; nx,ny=d.get('X',x),d.get('Y',y)
    if d.get('E',0)>0 and ('X' in d or 'Y' in d) and 'rime' not in ft and ft!='Custom':
        if m[1] in '01': segs.append((z,t,x,y,nx,ny))
        else:
            cx,cy=x+d.get('I',0),y+d.get('J',0); a0,a1=np.arctan2(y-cy,x-cx),np.arctan2(ny-cy,nx-cx); r=np.hypot(x-cx,y-cy); a1+=2*np.pi*((m[1]=='3' and a1<=a0)-(m[1]=='2' and a1>=a0)); A=np.linspace(a0,a1,24); q=np.c_[cx+r*np.cos(A),cy+r*np.sin(A)]; segs+=[(z,t,*q[i],*q[i+1]) for i in range(23)]
    x,y=nx,ny
s=np.array(segs); x0,x1,y0,y1=s[:,[2,4]].min()-6,s[:,[2,4]].max()+6,s[:,[3,5]].min()-6,s[:,[3,5]].max()+6; im=np.full((int((y1-y0)*S),int((x1-x0)*S),3),236,np.uint8)
bgr=lambda h:tuple(int(h.lstrip('#')[i:i+2],16) for i in (4,2,0)); C=[bgr(h) for h in H] or [(30,30,30)]*8
for z_,t_,a,b,c,d in s: cv2.line(im,(int((a-x0)*S),int((y1-b)*S)),(int((c-x0)*S),int((y1-d)*S)),C[int(t_)],int(.42*S)+1,cv2.LINE_AA)
cv2.imwrite(sys.argv[2],im); print('layers',len(np.unique(s[:,0])),'colours',[H[int(k)] for k in np.unique(s[:,1])],'size %.1f x %.1f mm'%(x1-x0-12,y1-y0-12),im.shape)
