"""a1_arm.py IN-U1.3mf OUT.3mf : one-colour part of a U1 project -> one filament (paint_color off, extruder 1, support paint kept) as input for scripts/a1_base_project.py"""
import sys,re,zipfile,json
zi=zipfile.ZipFile(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename); n=it.filename
        if n.startswith('3D/Objects/'):
            codes=set(re.findall(rb'paint_color="([^"]*)"',d)); assert len(codes)<=1,('more than one colour',codes); d=re.sub(rb' ?paint_color="[^"]*"',b'',d)
        if n=='Metadata/model_settings.config': d=re.sub(rb'(key="extruder" value=")\d+"',rb'\g<1>1"',d).replace(b'value="1 1 1 1"',b'value="1"')
        if n in('Metadata/project_settings.config','Metadata/custom_gcode_per_layer.xml') or re.match(r'Metadata/(process|filament|machine)_settings_',n): continue
        zo.writestr(it,d)
