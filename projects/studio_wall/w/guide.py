"""Paper guide 1:1, two A4 lying: Yours3D and the tagline in their places (tape it on the wall, lay the letters on it).  Replaces the guide of show2.py."""
import json,sys,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.backends.backend_pdf import PdfPages
J=json.load(open('projects/studio_wall/w/s/sign.json')); base=J['pieces']['letter0']['bounds'][1]; T=J['tagline']; DY=50; C='#1f4e79'; out='projects/studio_wall/Yours3D-and-tagline-paper-guide-A4.pdf'
with PdfPages(out) as pdf:
    for k,xs in enumerate((-265,-5)):
        f=plt.figure(figsize=(297/25.4,210/25.4)); a=f.add_axes([0,0,1,1]); a.set_xlim(xs-3,xs+294); a.set_ylim(-105,105); a.axis('off')
        for g in J['letters']+[q for w in T['words'] for q in w['outline']]:
            for h in g: h=np.array(h+[h[0]]); a.plot(h[:,0],h[:,1]+DY,'k',lw=.8)
        for y in (base,T['base']): a.plot([-262,xs+284],[y+DY]*2,'--',color=C,lw=.7)
        for y in (-25,-84): a.plot([1,11],[y,y],'r',lw=.6); a.plot([6,6],[y-5,y+5],'r',lw=.6)
        a.plot([xs+20,xs+120],[-97,-97],'k',lw=1); a.text(xs+70,-95.5,'this line must measure 100 mm (print at 100 %, "actual size")',ha='center',fontsize=8); a.text(xs+150,-97,f'page {k+1} of 2 - put the red crosses on each other',fontsize=9); pdf.savefig(f); f.savefig(f'projects/studio_wall/w/s/guide{k+1}.png',dpi=60); plt.close(f)
