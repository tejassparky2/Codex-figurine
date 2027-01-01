"""send_u1.py LOCAL.gcode NAME.gcode : copy a G-code to the U1 (print=false) and check name, size, time, stops there"""
import sys,json,uuid,re,http.client,urllib.request,urllib.parse; from pathlib import Path
sys.path[:0]=['scripts']; import printer_status as s
f=Path(sys.argv[1]); n=sys.argv[2]; d=f.read_bytes(); u=urllib.parse.urlparse(s.url()); b=uuid.uuid4().hex; body=b''.join([('--%s\r\nContent-Disposition: form-data; name="root"\r\n\r\ngcodes\r\n--%s\r\nContent-Disposition: form-data; name="print"\r\n\r\nfalse\r\n--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\nContent-Type: application/octet-stream\r\n\r\n'%(b,b,b,n)).encode(),d,('\r\n--%s--\r\n'%b).encode()])
c=http.client.HTTPConnection(u.hostname,u.port or 80,timeout=100); c.request('POST','/server/files/upload',body,{'Content-Type':'multipart/form-data; boundary='+b}); r=c.getresponse(); r.read()
m=json.load(urllib.request.urlopen(s.url()+'/server/files/metadata?filename='+urllib.parse.quote(n),timeout=20))['result']; print(n,r.status,'size ok' if m['size']==len(d) else 'SIZE WRONG',m['size'],'h %.2f'%(m.get('estimated_time',0)/3600),'stops',len(re.findall(rb'^M600',d,re.M)))
