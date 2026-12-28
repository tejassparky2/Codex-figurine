"""gcode_time.py plate_1.gcode : where the hours of a plate go: retractions per feature, hours per feature, travel, priming.  2026-12-29: tree supports made 137 000 of 152 000 retractions on a car half = 2-3 h."""
import re,sys,math,collections
t='';F=3000.;x=y=z=0.;N=collections.Counter();TT=collections.Counter();EX=collections.Counter();ET=collections.Counter();last='';pend=0;ds=[];d0=0
for l in open(sys.argv[1],errors='ignore'):
    if l.startswith((';TYPE:','; FEATURE:')): t=l.split(':',1)[1].strip(); continue
    if l[:3] not in('G0 ','G1 ','G2 ','G3 '): continue
    p=dict(re.findall(r'([XYZEFIJ])(-?[\d.]+)',l)); F=float(p.get('F',F)); nx,ny=float(p.get('X',x)),float(p.get('Y',y)); d=math.hypot(nx-x,ny-y); e=float(p.get('E',0))
    if l[1] in '23':
        cx,cy=x+float(p.get('I',0)),y+float(p.get('J',0)); r=math.hypot(x-cx,y-cy); a0,a1=math.atan2(y-cy,x-cx),math.atan2(ny-cy,nx-cx); a=(a1-a0)%(2*math.pi) if l[1]=='3' else (a0-a1)%(2*math.pi); d=r*(a or 2*math.pi)
    dt=d/F*60 if d else abs(e)/F*60
    if e<0: N[t]+=1; TT['retract s']+=dt
    elif e>0 and not d: ET['load/deretract s']+=dt; EX['mm e without move']+=e
    elif e>0: ET[t]+=dt; EX[t]+=e
    else: TT['travel s']+=dt; d0+=d
    x,y=nx,ny
print(sys.argv[1].split('/')[0],'retractions',sum(N.values()),N.most_common(9)); print('hours',{k:round(v/3600,2) for k,v in (TT+ET).most_common(18)},'travel m',round(d0/1000)); print('E without move, m',round(EX['mm e without move']/1000,1))
for k in ('reduce_infill_retraction','z_hop','z_hop_types','retraction_length','reduce_crossing_wall','infill_wall_overlap','wall_sequence','only_one_wall_top','resolution','sparse_infill_pattern','sparse_infill_density','filament_retraction_length','ensure_vertical_shell_thickness','skeleton_infill_density','top_shell_layers','bottom_shell_layers','top_shell_thickness'):
    pass
g=open(sys.argv[1],errors='ignore').read(); print({k:(re.search(r'^; '+k+r' = (.*)$',g,re.M) or [0,'-'])[1][:40] for k in ('reduce_infill_retraction','z_hop','z_hop_types','retraction_length','reduce_crossing_wall','sparse_infill_pattern','sparse_infill_density','ensure_vertical_shell_thickness','top_shell_layers','top_shell_thickness','bottom_shell_layers','minimum_sparse_infill_area','support_on_build_plate_only','support_type')})
