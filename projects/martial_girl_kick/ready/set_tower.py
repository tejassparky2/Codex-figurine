"""move the wipe tower on the bed (a 190 mm figure's tree supports grew into the template's spot: Orca "gcode path conflicts ... WipeTower").
set_tower.py IN.3mf OUT.3mf X Y  (lower-left corner, mm)"""
import sys,re,zipfile
zi=zipfile.ZipFile(sys.argv[1]); X,Y=sys.argv[3:5]
with zipfile.ZipFile(sys.argv[2],"w",zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        b=zi.read(it.filename)
        if it.filename=="Metadata/project_settings.config":
            t=b.decode("utf-8")
            for k,v in (("x",X),("y",Y)): t,n=re.subn(r'("wipe_tower_%s":\s*\[\s*")[^"]*(")'%k,r'\g<1>%s\g<2>'%v,t); assert n==1,k
            b=t.encode("utf-8")
        zo.writestr(it,b)
print("wipe tower at",X,Y)
