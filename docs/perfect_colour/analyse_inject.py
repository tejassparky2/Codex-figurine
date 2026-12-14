import json, os, sys, statistics as st
from collections import Counter
W = sys.argv[1]; names = sys.argv[2:]
SIZE = {'leak': 'across_mm', 'halo': 'width_mm', 'jitter': 'amp_mm', 'strand': 'length_mm', 'deleted': 'area_mm2'}
out = []
def p(s=''): out.append(s)
def stats(v):
    return '-' if not v else f'{st.median(v):.2f} / {min(v):.2f} / {max(v):.2f} (n={len(v)})'
tot = {}; miss = {}; caught = {}
for n in names:
    d = f'{W}/inj/{n}'
    if not os.path.exists(f'{d}/score.json'):
        p(f'## {n}: NO score.json'); continue
    s = json.load(open(f'{d}/score.json')); t = json.load(open(f'{d}/truth.json'))
    p(f'## {n}'); p('| class | faults | caught | recall | findings | false alarms new | false alarms already in GOOD |'); p('|---|---|---|---|---|---|---|')
    for c, v in s['classes'].items():
        p(f"| {c} | {v['faults']} | {v['caught']} | {v['recall']:.2f} | {v['findings']} | {v['false_alarms_new']} | {v['false_alarms_in_good']} |")
        a = tot.setdefault(c, [0, 0]); a[0] += v['faults']; a[1] += v['caught']
        fl = t['classes'][c]['faults']; m = set(v.get('missed', []))
        for i, f in enumerate(fl):
            rec = (f['area_mm2'], f['size'].get(SIZE[c]))
            (miss if i in m else caught).setdefault(c, []).append(rec)
    if os.path.exists(f'{d}/good.json'):
        g = json.load(open(f'{d}/good.json'))
        pr = [x for x in g['findings'] if x.get('printable')]
        p(f"GOOD baseline: {len(pr)} printable findings (of {len(g['findings'])}); by type: {dict(Counter(x['type'] for x in pr))}")
    p()
p('## Combined'); p('| class | total faults | total caught | recall |'); p('|---|---|---|---|')
F = C = 0
for c, (f, k) in tot.items():
    p(f'| {c} | {f} | {k} | {k/f:.2f} |'); F += f; C += k
p(f'| ALL | {F} | {C} | {C/F:.2f} |'); p()
p('## Missed vs caught sizes (median / min / max)')
p('| class | missed area_mm2 | caught area_mm2 | size field | missed size | caught size |'); p('|---|---|---|---|---|---|')
for c in tot:
    mi = miss.get(c, []); ca = caught.get(c, [])
    p(f'| {c} | {stats([a for a,_ in mi])} | {stats([a for a,_ in ca])} | {SIZE[c]} | {stats([b for _,b in mi if b is not None])} | {stats([b for _,b in ca if b is not None])} |')
print('\n'.join(out))
