import numpy as np, manifold3d as M
from fontTools.ttLib import TTFont; from fontTools.pens.recordingPen import DecomposingRecordingPen
def text(s,font,cap,track=0.,narrow=1.):
    """a word as a flat cross section, letters `cap` mm high, origin = left end on the base line"""
    f=TTFont('C:/Windows/Fonts/'+font); g=f.getGlyphSet(); cm=f.getBestCmap(); H=getattr(f['OS/2'],'sCapHeight',0) or 1400; k=cap/H; x=0; P=[]
    for ch in s:
        n=cm[ord(ch)]; pen=DecomposingRecordingPen(g); g[n].draw(pen); c=[]
        for op,a in pen.value:
            if op=='moveTo': c=[a[0]]
            elif op=='lineTo': c.append(a[0])
            elif op=='qCurveTo':
                pts=[c[-1]]+list(a); q=pts[0]; off=pts[1:-1]
                for i,o in enumerate(off): e=pts[-1] if i==len(off)-1 else ((o[0]+off[i+1][0])/2,(o[1]+off[i+1][1])/2); c+= [((1-t)**2*q[0]+2*t*(1-t)*o[0]+t*t*e[0],(1-t)**2*q[1]+2*t*(1-t)*o[1]+t*t*e[1]) for t in np.linspace(0,1,9)[1:]]; q=e
            elif op=='curveTo':
                q=c[-1]; c+=[tuple((1-t)**3*q[i]+3*t*(1-t)**2*a[0][i]+3*t*t*(1-t)*a[1][i]+t**3*a[2][i] for i in(0,1)) for t in np.linspace(0,1,9)[1:]]
            elif op in('closePath','endPath'):
                if len(c)>2: P.append((np.array(c,float)*[k*narrow,k]+[x,0])[::1])
                c=[]
        x+=g[n].width*k*narrow+track
    return M.CrossSection(P,M.FillRule.NonZero),x-track
