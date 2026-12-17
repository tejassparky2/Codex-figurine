"""move the one pause of a READY file to another height: move_pause.py IN.3mf OUT.3mf Z (nothing else changes)"""
import sys,re,zipfile
zi=zipfile.ZipFile(sys.argv[1]); n="Metadata/custom_gcode_per_layer.xml"
with zipfile.ZipFile(sys.argv[2],"w",zipfile.ZIP_DEFLATED) as zo:
    for i in zi.infolist():
        b=zi.read(i.filename)
        if i.filename==n: b,k=re.subn(rb'top_z="[\d.]+"',b'top_z="%.6f"'%float(sys.argv[3]),b); assert k==1
        zo.writestr(i,b)
