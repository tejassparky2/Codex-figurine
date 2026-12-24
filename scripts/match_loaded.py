"""match_loaded.py READY.3mf OUT.3mf 2,1,0,3 : put the file's colours in the order of the spools that are loaded, so a G-code copied straight to the printer (no Orca colour matching) prints right.
The list says for each colour of the file (in file order) which place it takes (0-based).  Changes: paint codes, filament_* lists, the pauses' own colour place.  (2026-12-22, U1 cloud download stuck, sent over Wi-Fi)"""
import sys,re,json,zipfile
src,dst,o=sys.argv[1:4]; o=[int(x) for x in o.split(',')]; n=len(o); C=[b'4',b'8',b'0C',b'1C']; zi=zipfile.ZipFile(src); cnt={}
mp={C[i]:C[o[i]] for i in range(n)}
def tri(m):
    t=m.group(0); q=re.search(rb'paint_color="([^"]*)"',t); c=q[1] if q else b'4'
    assert c in mp,('paint code',c); new=mp[c]; cnt[(c,new)]=cnt.get((c,new),0)+1
    return t[:q.start(1)]+new+t[q.end(1):] if q else t.replace(b'/>',b' paint_color="'+new+b'"/>')
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename.startswith('3D/Objects/') and it.filename.endswith('.model'):
            e=d.index(b'</object>'); d=re.sub(rb'<triangle [^>]*/>',tri,d[:e])+d[e:]          # first object = the figure; boxes after it carry no paint
        elif it.filename=='Metadata/project_settings.config':
            j=json.loads(d); ch=[]
            for k,v in j.items():
                if isinstance(v,list) and len(v)==n and (k.startswith('filament_') or k.startswith('nozzle_temperature')) and len(set(map(str,v)))>1:
                    w=list(v); [w.__setitem__(o[i],v[i]) for i in range(n)]; j[k]=w; ch.append((k,v,w))
            if 'filament_multi_colors' in j: j['filament_multi_colors']=list(j['filament_colour'])          # the U1 screen draws THIS list beside the grams: the template's old colours showed light blue / white / black / peach (owner's photo 2026-12-24)
            stay=[k for k,v in j.items() if isinstance(v,list) and len(v)==n and len(set(map(str,v)))>1 and k not in [c[0] for c in ch] and not k.startswith(('machine_','printer_','extruder_','nozzle_','retract','wipe','z_hop','max_','min_'))]
            if stay: print('LOOK: these differ per colour and were NOT moved:',{k:j[k] for k in stay})
            print('settings moved:',ch); d=json.dumps(j,indent=4,ensure_ascii=False).encode()
        elif it.filename.endswith('custom_gcode_per_layer.xml'):
            d=re.sub(rb'extruder="(\d+)"',lambda m:b'extruder="%d"'%(o[int(m[1])-1]+1 if 1<=int(m[1])<=n else int(m[1])),d); print(d.decode()[:900])
        elif it.filename.endswith('model_settings.config'): d=re.sub(rb'(key="extruder" value=")(\d+)"',lambda m:m[1]+b'%d"'%(o[int(m[2])-1]+1 if 1<=int(m[2])<=n else int(m[2])),d); print('extruder keys',re.findall(rb'key="extruder" value="(\d+)"',d))
        zo.writestr(it,d)
print('triangles',{(a.decode(),b.decode()):c for (a,b),c in cnt.items()})
