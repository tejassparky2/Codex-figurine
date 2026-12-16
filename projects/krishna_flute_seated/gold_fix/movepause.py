import sys,re,zipfile
a,b,old,new=sys.argv[1:5]; z=zipfile.ZipFile(a); n=0
with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as w:
    for i in z.infolist():
        x=z.read(i.filename)
        if i.filename.endswith("custom_gcode_per_layer.xml"):
            s=x.decode(); s,n=re.subn(r'top_z="%s\d*"'%re.escape(old),'top_z="%s"'%new,s); x=s.encode()
        w.writestr(i.filename,x)
print("moved",n); assert n==1
