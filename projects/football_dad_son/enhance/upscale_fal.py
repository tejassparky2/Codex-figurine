"""Faithful upscale of the approved art on fal.ai (no re-drawing): ESRGAN x4 and AuraSR x4.
usage: python upscale_fal.py in.jpg outdir"""
import os, sys, pathlib, urllib.request
for ln in pathlib.Path(__file__).resolve().parents[3].joinpath('.env').read_text().splitlines():
    if '=' in ln and not ln.startswith('#'):
        k, v = ln.split('=', 1); os.environ.setdefault(k.strip(), v.strip().strip('"'))
import fal_client
src, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
url = fal_client.upload_file(src)
jobs = {'esrgan': ('fal-ai/esrgan', {'image_url': url, 'scale': 4, 'model': 'RealESRGAN_x4plus', 'face': False}),
        'aurasr': ('fal-ai/aura-sr', {'image_url': url, 'upscaling_factor': 4})}
for name, (ep, args) in jobs.items():
    try:
        r = fal_client.subscribe(ep, arguments=args)
        img = r.get('image') or (r.get('images') or [None])[0]
        p = out / f'football_{name}.png'
        urllib.request.urlretrieve(img['url'], p); print(name, 'OK', p)
    except Exception as e:
        print(name, 'FAIL', repr(e)[:300])
