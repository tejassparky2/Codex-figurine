"""lines8.py : kit v8 as the A1 will really lay it down (every plastic line of the G-code, 0.05 mm grid): do two rings of the spring go in under the lip, does the lip hold them, is the pocket for the old wire open, does the foot go in the neck / head, how much of the foot is flat on the old plate, which edges are printed over nothing"""
import sys,json,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import numpy as np
src=open('projects/couple_remote_bag/twist/fit_lines.py',encoding='utf-8').read().replace('w/s5/','w/s8/').replace('n=280','n=340'); exec(src[:src.index('def at(')]); import pins8 as p8
J=json.load(open('projects/couple_remote_bag/twist/w/plate8_map.json')); yy,xx=(np.mgrid[0:n,0:n]-(n-1)/2)/R; WR=[]
for nm,px,py in J[:8]:
    k='w' if nm.startswith('HER') else 'm'; nk=nm.endswith('neck'); g=grid(px,py); o=np.array(p8.OFF[k])+p8.SH[k] if nk else np.array(p8.OFF[k])*[1,-1]; z0=p8.HN[k] if nk else p8.BHK[k]; r=np.hypot(xx-o[0],yy-o[1]); a=(np.degrees(np.arctan2(yy-o[1],xx-o[0]))-90)%360; r0=np.hypot(xx,yy); solid=~((a<70+6)|(a>290-6))
    wid=[]
    for za,zb,m in g:
        if zb>z0+.05: s=(r<4.6)&solid&(m>0); wid.append((round(zb-z0,2),round(2*np.percentile(r[s],99.5),2) if s.any() else 0))
    # two rings: wire 0.46 / 0.48, inside 6.3 / 6.6 / 6.9, lying on the foot; volume of plastic in their way and how much room is over them
    res=[]
    for ID,d in((6.3,.48),(6.6,.46),(6.9,.46)):
        ov=0; rc=ID/2+d/2
        for za,zb,m in g:
            for zc in(.23,.69):
                h=abs((za+zb)/2-(z0+zc))
                if h<d/2: q=math.sqrt(d*d/4-h*h); ov+=((abs(r-rc)<q)&(m>0)&(za>z0-.01)).sum()/R/R*(zb-za)
        catch=next((round(zb-z0,2) for za,zb,m in g if za>z0+.5 and ((abs(r-rc)<.12)&solid&(m>0)).sum()>.5*((abs(r-rc)<.12)&solid).sum()),None); lip=max(((r>ID/2+.05)&(r<ID/2+d)&solid&(m>0)).sum()/R/R for za,zb,m in g if za>z0+.7); res.append((ID,'in the way %.2f mm3'%ov,'lip closes over the wire from %s mm'%catch,'lip on the wire %.1f mm2'%lip))
    gap=max(((r>3.3)&(r<3.7)&((a<50)|(a>310))&(m>0)).sum()/R/R for za,zb,m in g if za>z0+.02 and zb<z0+1.8)
    st=min(next((za for za,zb,m in g if ((np.hypot(xx-4.42*math.cos(q),yy-4.42*math.sin(q))<.35)&(m>0)).sum()>40),9) for q in np.arange(0,6.28,.2)); f=[m for za,zb,m in g if zb<1.]; foot=max(2*np.percentile(r0[m>0],99.9) for m in f); disc=(r0<5.6)&~((r0>3.7)&(abs(np.degrees(np.arctan2(yy,xx)))<60)); flat=((g[0][2]>0)&disc).sum()/R/R
    print(nm,'| foot %.2f mm wide, flat on the old plate %.0f mm2, pocket open to %.2f mm | gap in the lip: %.2f mm2 of plastic in it'%(foot,flat,st,gap)); print('    post height -> width',wid[:12]); [print('    ring',*q) for q in res]
