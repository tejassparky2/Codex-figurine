# face blocker as v4, then the prime tower wall by one spool
import subprocess, sys, json, zipfile
sys.path.insert(0,'scripts'); import fastzip; fastzip.install()
a,b=sys.argv[1:3]; t=b+'.tmp.3mf'
subprocess.run([sys.executable,'scripts/face_block.py',a,'projects/saint_naga_order52/ready/v3/w/n.npz',t,'--box=-9.5,9.5,-20,-1,82.5,106'],check=True)
SET={'wipe_tower_filament':'1'}   # the tower's thin outside wall printed by the skin spool on every layer it can, not by Dark Brown (v4: brown printed it from layer 239, wall came loose ~334-356)
zi=zipfile.ZipFile(t)
with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        d=zi.read(it.filename)
        if it.filename=='Metadata/project_settings.config':
            c=json.loads(d); c.update(SET); k=c['different_settings_to_system']; k[0]=';'.join(sorted(set(filter(None,k[0].split(';')))|set(SET))); d=json.dumps(c,indent=4).encode()
        zo.writestr(it,d)
zi.close(); import os; os.remove(t); print('tower',SET)
