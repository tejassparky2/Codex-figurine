import re,sys
from PIL import Image,ImageDraw
g=sys.argv[1]; Z=float(sys.argv[2]); z=0;x=y=0;k='';segs=[]
for L in open(g,errors='ignore'):
    if L.startswith('; Z_HEIGHT:'): z=float(L.split(':')[1])
    elif L.startswith('; FEATURE:'): k=L.split(':')[1].strip()
    elif L.startswith(('G1','G0')):
        d=dict(re.findall(r'([XYE])(-?[\d.]+)',L)); X=float(d.get('X',x)); Y=float(d.get('Y',y))
        if abs(z-Z)<.05 and float(d.get('E',0))>0: segs.append((x,y,X,Y,k))
        x,y=X,Y
xs=[s[0] for s in segs]+[s[2] for s in segs]; ys=[s[1] for s in segs]+[s[3] for s in segs]; x0,x1=min(xs)-1,min(xs)+48; y0=min(ys)-1; S=28
im=Image.new('RGB',(int((x1-x0)*S),int(26*S)),'white'); d=ImageDraw.Draw(im); C={'Brim':'#9cc3ff','Outer wall':'#e07010','Inner wall':'#f0b060'}
for a,b,c,e,k in segs: d.line([((a-x0)*S,im.height-(b-y0)*S),((c-x0)*S,im.height-(e-y0)*S)],fill=C.get(k,'#555555'),width=11)
im.save(sys.argv[3])
