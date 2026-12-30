"""lines_fit.py : the main joint read back from the two print files' own lines (A1 back half, U1 front half): how wide is the slot, how wide the tongue, really?"""
import re,glob,numpy as np; J='projects/man_on_white_suv/'; W=J+'car/w/'; TRIM=dict(rear=1.25,front=.42); D={}
for k,g,c,dx,dy in (('rear',J+'ready/car/s_rear/re/plate_1.gcode',128,0,15),('front',J+'ready/car/s_f3/plate_1.gcode',135,5,30)):
    V=[np.load(f)['v'] for f in glob.glob(W+f'h_{k}_*.npz')]; lo=np.min([v.min(0) for v in V],0); hi=np.max([v.max(0) for v in V],0); off=np.array([(lo[0]+hi[0])/2+dx-c,(lo[1]+hi[1])/2+dy-c,lo[2]+TRIM[k]]); ft='';z=x=y=0.;w=.42;Q=[]
    for l in open(g,errors='ignore'):
        if l[:1]==';':
            if l.startswith((';TYPE:','; FEATURE:')): ft=l.split(':',1)[1].strip().lower()
            elif l.startswith((';Z:','; Z_HEIGHT:')): z=float(l.split(':')[1])
            elif l.startswith((';WIDTH:','; LINE_WIDTH:')): w=float(l.split(':')[1])
        elif l[:3] in('G0 ','G1 '):
            p=dict(re.findall(r'([XYE])(-?[\d.]+)',l)); nx,ny=float(p.get('X',x)),float(p.get('Y',y))
            if ft=='outer wall' and float(p.get('E',0))>0: Q.append((x+off[0],y+off[1],nx+off[0],ny+off[1],z+off[2],w))
            x,y=nx,ny
    D[k]=np.array(Q)
cut=np.load(W+'h_rear_0.npz')['v'][:,1].min(); R,F=D['rear'],D['front']; print('cut at y %.2f'%cut)
for zc in (56,60,64,68,72):
    a=R[(abs(R[:,4]-zc)<.09)&(np.minimum(R[:,1],R[:,3])>cut+1)&(np.maximum(R[:,1],R[:,3])<cut+9)&(abs(R[:,0])<30)&(abs(R[:,0]-R[:,2])<.05)]; b=F[(abs(F[:,4]-zc)<.09)&(np.maximum(F[:,1],F[:,3])>cut+1)&(abs(F[:,0])<30)&(abs(F[:,0]-F[:,2])<.05)]
    if len(a) and len(b):
        s=lambda q,sg,o:np.median(q[np.sign(q[:,0])==sg][:,0])+o*sg*np.median(q[:,5])/2; print('height %d: slot (A1) %.2f mm, tongue (U1) %.2f mm, room %.2f mm a side'%(zc,s(a,1,-1)-s(a,-1,-1),s(b,1,1)-s(b,-1,1),(s(a,1,-1)-s(a,-1,-1)-s(b,1,1)+s(b,-1,1))/2))
