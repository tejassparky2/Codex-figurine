"""Watch the U1 (reading only) and END as soon as the owner must know something.   python scripts/watch_u1.py [--swaps 299 550]
Ends at: an error; the printer not reached for 5 min (power cut, Wi-Fi); a stop that lasts (12 min; a filament runout 5 min, the printer feeds
those again itself in ~95 s); the end of the print; and - new, 2026-12-25 - a planned swap stop that ran on WITHOUT a spool change.
Why the last one: hugging couple, 25 Dec: the power went off during the swap stop; back on, "continue" took 12 s, no spool was changed, and the
skin would have printed white.  The printer's log shows every unload ("UNLOAD=1"); none between "Pausing..." and "Resuming..." = not changed."""
import sys,time,json,argparse,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import printer_status as S

def changed(store):
    """True / False = a spool was / was not unloaded in the last stop of this log; None = the log holds no stop."""
    i=max((k for k,e in enumerate(store) if e['message'].strip().endswith('Pausing...')),default=None)
    if i is None: return None
    return any('UNLOAD=1' in e['message'] or 'AUTO_UNLOADING' in e['message'] for e in store[i:])

def store(): return json.load(urllib.request.urlopen(S.url()+'/server/gcode_store?count=1000',timeout=10))['result']['gcode_store']

def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--swaps',type=int,nargs='*',default=[]); a.add_argument('--stop-min',type=float,default=12,help='minutes a planned stop may last; longer when the owner was already told'); a=a.parse_args()
    last=None; bad=0; since=time.time(); stop=0; ran_out=False; told=lambda *x: print(time.strftime('%H:%M:%S'),*x,flush=True)
    while True:
        try: p=S.status()['print_stats']; bad=0
        except Exception as e:
            bad+=1
            if bad==15: return told('STOPPED: printer not reached for 5 min (power cut or Wi-Fi?)',type(e).__name__)
            time.sleep(20); continue
        s=p['state']; L=(p.get('info') or {}).get('current_layer'); m=(p.get('exception') or {}).get('message','')
        if s!=last:
            told(s,'layer',L,m); since=time.time()
            if s=='paused': stop=L; ran_out='runout' in m      # a runout stop near a swap is not the swap (25 Dec, layer 307: a false warning)
            if s=='printing' and last=='paused' and not ran_out and any(abs(stop-w)<=1 for w in a.swaps):
                c=changed(store()); told('spool changed in this stop:',c)
                if c is False: return told('STOPPED: RAN ON WITHOUT A SPOOL CHANGE at layer',stop)
        last=s
        if s!='printing' and not (s=='paused' and time.time()-since<(300 if 'runout' in m else 0 if m else a.stop_min*60)): return told('STOPPED:',s,'at layer',L,m or 'no error message')
        time.sleep(20)
if __name__=='__main__': main()
