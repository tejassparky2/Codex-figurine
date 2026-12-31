"""u1_unload.py Black Silver ... [--go] : unload spools of the U1 over Wi-Fi with EXACTLY the commands its own touch screen sends (read from its gui.log, 30 Dec 10:20: two spools after a finished print).
ONLY when the owner asks for it in that message.  Without --go it only shows what it would do.  Refuses while a print runs or is paused, when the plate is not far down, or when a name fits no loaded spool or two of them.
Spools are named by colour (hex known from the screen), never by number, so the wrong one cannot be taken out."""
import os,sys,json,re,time,urllib.request as u,urllib.parse as up
E=dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.config/yours3d/printer.env')) if '=' in l and not l.startswith('#')); ip=E['U1_URL'].strip('"').replace('http://','').split(':')[0].strip('/')
g=lambda p,t=15: json.load(u.urlopen(f'http://{ip}:7125{p}',timeout=t))['result']
def send(s,t=240): print(time.strftime('%T'),s,flush=True); r=u.Request(f'http://{ip}:7125/printer/gcode/script?script='+up.quote(s),method='POST'); return json.load(u.urlopen(r,timeout=t))
NAME={'black':(8,10,13),'silver':(140,144,153),'white':(255,255,255),'orange':(230,81,0),'red':(200,25,20),'blue':(0,70,170),'apricot':(230,186,168),'yellow':(245,200,0)}
def state(): return g('/printer/objects/query?print_stats&toolhead&print_task_config&filament_feed%20left&filament_feed%20right')['status']
def ch(q): return {int(k[-1]) if k[-1].isdigit() else 0:v for s in('left','right') for k,v in q['filament_feed '+s].items()}
q=state(); col=[tuple(int(c[i:i+2],16) for i in(0,2,4)) for c in q['print_task_config']['filament_color_rgba']]; near=[min(NAME,key=lambda n:sum((a-b)**2 for a,b in zip(NAME[n],c))) for c in col]; print('loaded:',near,'| print',q['print_stats']['state'],'| plate Z',round(q['toolhead']['position'][2]))
want=[a.lower() for a in sys.argv[1:] if not a.startswith('--')]; sl=[]
for w in want:
    m=[i for i,n in enumerate(near) if n==w and ch(q)[i]['filament_detected']]
    if len(m)!=1: sys.exit(f'{w}: {len(m)} loaded spools fit, nothing done')
    sl+=m
if q['print_stats']['state'] in('printing','paused'): sys.exit('a print is running or paused: nothing done')
if q['toolhead']['position'][2]<120: sys.exit('plate is not far down: nothing done')
print('take out:',[near[i] for i in sl],'| stays:',[n for i,n in enumerate(near) if i not in sl])
if '--go' not in sys.argv: sys.exit(0)
send('AUTO_FEEDING_BATCH ACTION=START')
try:
    for n,i in enumerate(sl):
        nx=f' NEXT_EXTRUDER={sl[n+1]}' if n+1<len(sl) else ''; send(f'AUTO_FEEDING_BATCH ACTION=DOING STAGE=prepare EXTRUDER={i}{nx} UNLOAD=1'); time.sleep(2); c=ch(state())[i]        # the screen itself sends "doing" for the last spool: a second one ends in error 0002-0525-0003-0070 "state mismatch" although the spool is out (31 Dec 2026)
        if c['channel_state']=='unload_heat_finish': send(f'AUTO_FEEDING_BATCH ACTION=DOING STAGE=doing EXTRUDER={i} UNLOAD=1')
        for _ in range(60):
            c=ch(state())[i]
            if c['channel_state'] in('unload_finish','unload_fail'): break
            time.sleep(2)
        print('  ',near[i],c['channel_state'],c['channel_error'],'filament seen' if c['filament_detected'] else 'empty',flush=True)
        if c['channel_error']!='ok' or 'fail' in c['channel_state']: print('STOPPED: this one did not come out'); break
finally: send('AUTO_FEEDING_BATCH ACTION=STOP')
q=state(); print('end',{near[i]:(v['channel_state'],v['filament_detected']) for i,v in sorted(ch(q).items())})
