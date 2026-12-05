"""fill the r7 circle stubs (kind todo) with the designed fixtures of work/circles_r7_cand.json (fxdesign.py);
the stub of each owner circle keeps its id and source, extra fixtures of the same circle get suffixes b, c.
writes ../circles_r7/circles_r7_parts.json, circles_r7.json and circles_all.json (43 r6 + r7).
usage: fill_r7.py   (run from color_r7)"""
import json, copy
stub = json.load(open('work/circles_r7_parts.stub.json'))
cand = {f['id']: f for f in json.load(open('work/circles_r7_cand.json'))['fixtures']}
old = json.load(open('../circles.json'))
MAP = [('r7-r7bride-1', 'r7.B1 bride L temple hairline'),
       ('r7-r7bride-2', 'r7.B2 bride R lash inner end'), ('r7-r7bride-2b', 'r7.B2 bride R eye inner corner dots'),
       ('r7-r7bride-3', 'r7.B3 bride R ear lock'), ('r7-r7bride-3b', 'r7.B3 bride R ear lock tip'),
       ('r7-r7bride-3c', 'r7.B3 bride R earring wing'),
       ('r7-r7bride-4', 'r7.B4 bride L armhole seam'),
       ('r7-r7bride-5', 'r7.B5 bride R gown flank'),
       ('r7-r7groom-1', 'r7.G1 groom forehead hairline'),
       ('r7-r7groom-2', 'r7.G2 groom L cheek beard edge'), ('r7-r7groom-2b', 'r7.G2 groom L ear blot'),
       ('r7-r7groom-3', 'r7.G3 groom R cheek beard edge')]
S = {f['id']: f for f in stub['fixtures']}
out = []
for sid, cid in MAP:
    base = S[sid.rstrip('bc') if sid[-1] in 'bc' else sid]
    c = cand[cid]
    f = dict(id=f"{sid} {cid.split(' ', 1)[1]}", round=7, part=c['part'], note=c['note'] + base['note'],
             at=c['at'], radius=c['radius'], view_dir=c['view_dir'], expect=c['expect'])
    if 'more_at' in c:
        f['more_at'] = c['more_at']
    f['source'] = dict(base['source'], stub_at=base['at'], stub_radius=base['radius'])
    out.append(f)
r7 = dict(job=old['job'], palette=old['palette'], fixtures=out)
json.dump(r7, open('../circles_r7/circles_r7_parts.json', 'w'), indent=1)
json.dump(r7, open('circles_r7.json', 'w'), indent=1)
allc = copy.deepcopy(old); allc['fixtures'] = old['fixtures'] + out
json.dump(allc, open('circles_all.json', 'w'), indent=1)
print(len(out), 'r7 fixtures;', len(allc['fixtures']), 'in circles_all.json')
