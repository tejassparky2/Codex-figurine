"""Preserve local sculpt coordinates when packaging with the legacy 6-digit writer."""
from pathlib import Path
import zipfile,re
def preserve_vertices(path,vertices):
    path=Path(path)
    with zipfile.ZipFile(path) as z:entries=[(n,z.read(n)) for n in z.namelist()]
    pattern=re.compile(rb'<vertex x="[^"]+" y="[^"]+" z="[^"]+"/>')
    matched=False
    for i,(name,data) in enumerate(entries):
        if not name.endswith('.model') or data.count(b'<vertex ')!=len(vertices):continue
        it=iter(vertices)
        def repl(_):
            x,y,z=next(it);return ('<vertex x="%.12g" y="%.12g" z="%.12g"/>'%(x,y,z)).encode()
        entries[i]=(name,pattern.sub(repl,data));matched=True
    if not matched:raise ValueError('Expected vertex block not found')
    tmp=path.with_name(path.stem+'.precision.tmp.3mf')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in entries:z.writestr(name,data)
    tmp.replace(path)
