"""v6 -> v7: only the height of the first stop moves (owner 2026-12-25 "Swap after 2 hours but am gonna sleep"): layer 97 -> 176, inside its window 15.11-28.69 mm
(white ends at layer 92, black starts at 181)."""
import sys,zipfile,re
src,dst,old,new=sys.argv[1:5]; zi=zipfile.ZipFile(src); n=0
with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as zo:
    for i in zi.infolist():
        b=zi.read(i.filename)
        if i.filename.endswith('custom_gcode_per_layer.xml'): t=b.decode(); n=t.count(f'top_z="{old}"'); b=t.replace(f'top_z="{old}"',f'top_z="{new}"').encode()
        zo.writestr(i,b)
print('stops moved',n)
