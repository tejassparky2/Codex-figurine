"""What the U1 camera check for spaghetti ("detected noodle", code 0532) saw, from the printer own logs (reading only): python scripts/qa/u1_spaghetti.py
Lists the boxes in the picture (same place every time = something that stays there) and how often older logs saw anything. The pictures themselves cannot be read."""
import sys,json,urllib.request,urllib.parse,re
from concurrent.futures import ThreadPoolExecutor as T
sys.path.insert(0,'scripts')
import printer_status as PS
u=PS.url()
def get(n): 
    try: return n,urllib.request.urlopen(u+'/server/files/logs/'+urllib.parse.quote(n),timeout=45).read().decode('utf8','replace')
    except Exception as e: return n,''
names=['unisrv.log','klippylogs/klippy.log','klippylogs/klippy.log.1','klippylogs/klippy.log.2','klippylogs/klippy.log.4','klippylogs/klippy.log.5','klippylogs/klippy.log.6','klippylogs/klippy.log.7']
for n,t in T(4).map(get,names):
    L=t.splitlines()
    if n=='unisrv.log':
        h=[l[1:20]+' '+l.split(']',4)[-1] for l in L if 'noodle @' in l]; print('##',n,L[0][:24] if L else '',len(h)); print('\n'.join(h[-25:]))
    else:
        c=[l[:15] for l in L if 'response info' in l and 'noodle' in l]; d=[l[:15] for l in L if 'detected noodle, times' in l]; r=[l[:15] for l in L if '] noodle detected' in l]
        print('##',n,'pictures',len(c),c[:1],c[-1:],'seen',len(d),d[:3],d[-3:],'stops',r)
