"""Pictures of the part-map differences: truth colours, wrong faces magenta. python render.py JOB  -> JOB/r_* (4 sides + one close-up per head)"""
import sys, json, subprocess
sys.path[:0] = ['scripts', 'scripts/auto', '.']
import auto_colour as AC
job = sys.argv[1]; D = f'projects/_partmap/semireal/{job}'
names, hexes = AC.job_palette(f'projects/{job}/JOB.yaml')[:2]
pal = ','.join(list(hexes) + ['#FF00FF'])
shots = []
for h in json.load(open(f'{D}/heads.json')):
    o, s = h['origin'], h['iod']; nm = h['name'].split()[0]
    shots += ['--shot', f'face_{nm}:0:{o[0]-2.2*s:.1f},{o[0]+2.2*s:.1f},{o[1]-4*s:.1f},{o[1]+3*s:.1f},{o[2]-3.0*s:.1f},{o[2]+2.6*s:.1f}']
PY = sys.executable
print(pal)
subprocess.run([PY, 'scripts/quick_render.py', f'{D}/r', f'{D}/show.npz', '--pal', pal, '--fast'], check=True)
subprocess.run([PY, 'scripts/quick_render.py', f'{D}/r', f'{D}/show.npz', '--pal', pal, '--fast', '--size', '1000x1000'] + shots, check=True)
