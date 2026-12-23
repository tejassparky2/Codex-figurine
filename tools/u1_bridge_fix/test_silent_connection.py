import importlib.util as I, socket, threading, time, sys
sp=I.spec_from_file_location('n',sys.argv[1]); m=I.module_from_spec(sp); sp.loader.exec_module(m); m.QUIET=3
srv=socket.socket(); srv.bind(('127.0.0.1',0)); srv.listen()
def s():
    c,_=srv.accept(); c.recv(4096); c.sendall(b"HTTP/1.1 101 Switching\r\n\r\n"); time.sleep(20)
threading.Thread(target=s,daemon=True).start()
e=m.Listen('http://127.0.0.1:%d'%srv.getsockname()[1]); t=time.time()
try: r=e.wait(10,False); print('SILENT CONNECTION NOT NOTICED: returned',r,'after',round(time.time()-t,1))
except OSError as x: print('silent connection noticed after',round(time.time()-t,1),'s:',x)
