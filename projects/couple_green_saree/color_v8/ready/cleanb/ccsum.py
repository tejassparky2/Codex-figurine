import json, sys
d = json.load(open(sys.argv[1]))
print(d['status'], 'totals', d['totals'], 'counts', d['counts'])
c = d['circles']
fl = [x for x in c if (x['flag_mm2'] or 0) > 0 or (x.get('offcrease_mm') or 0) > 0]
print('circles flagged %d of %d (seen %d)' % (len(fl), len(c), sum(1 for x in c if x['seen'])))
if len(sys.argv) > 2:
    for x in c: print('  %-26s flag %.3f mm2 offcrease %.2f mm seen %s' % (x['name'], x['flag_mm2'], x.get('offcrease_mm') or 0, x['seen']))
