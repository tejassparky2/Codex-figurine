"""a10_white_shoes.py : v6 -> v7, her shoes Pure White instead of Light Beige (owner 2026-12-24 "Use white for shoe").
The shoes are the only thing the first spool of head 1 prints below layer 177, so the paint and the stops stay exactly as they are: only the colour of filament 1 changes.
Writes the 3mf and the labelled mesh (cream 6 -> white 2) for pictures and the read-back."""
import sys, zipfile, json, numpy as np; sys.path[:0] = ['.', 'scripts']; import npz_store
J = 'projects/scarf_lady_labrador/'; W = J + 'split8/v24/w/v7/'; a = J + 'models/print_ready/ScarfLady-Lady-150mm-U1-upright-READY-v6.3mf'; o = W + 'ScarfLady-Lady-150mm-U1-upright-READY-v7.3mf'
zi = zipfile.ZipFile(a); zo = zipfile.ZipFile(o, 'w', zipfile.ZIP_DEFLATED, compresslevel=6)
for i in zi.infolist():
    b = zi.read(i)
    if i.filename == 'Metadata/project_settings.config':
        assert b.count(b'#D7CAAB') == 1; b = b.replace(b'#D7CAAB', b'#FFFFFF'); print(json.loads(b)['filament_colour'])
    zo.writestr(i.filename, b)
zo.close()
z = np.load(J + 'split8/v24/w/v6/lady.npz'); l = z['l'].copy(); k = l == 6; print('faces cream -> white', k.sum(), 'top of the shoes', z['v'][z['f'][k]][:, :, 2].max().round(2), 'mm'); l[k] = 2; np.savez(W + 'lady.npz', v=z['v'], f=z['f'], l=l)
