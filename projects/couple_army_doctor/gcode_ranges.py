"""Per-tool Z ranges of MODEL extrusion (no support / tower / skirt) in an Orca G-code; also pauses found."""
import sys, re, collections
fn = sys.argv[1]; z = 0.0; tool = None; typ = ''; rng = collections.defaultdict(lambda: [1e9, -1e9]); types = collections.Counter()
skip = ('support', 'prime tower', 'wipe tower', 'skirt', 'brim', 'custom')
layer = 0; pauses = []; lay_z = {}
with open(fn, 'r', errors='ignore') as fp:
    for line in fp:
        if line.startswith(';Z:'): z = float(line[3:]); lay_z[layer] = z
        elif line.startswith(';LAYER_CHANGE'): layer += 1
        elif line.startswith(';TYPE:'): typ = line[6:].strip().lower(); types[typ] += 1
        elif re.match(r'^T\d+\s*$', line): tool = int(line[1:])
        elif line.startswith('M600') or 'PAUSE' in line[:8]: pauses.append((layer, z, line.strip()))
        elif line.startswith('G1') and ' E' in line and tool is not None and not any(s in typ for s in skip):
            m = re.search(r' E([-\d.]+)', line)
            if m and float(m.group(1)) > 0:
                r = rng[tool]; r[0] = min(r[0], z); r[1] = max(r[1], z)
print('layers', layer, 'types', dict(types.most_common(12)))
for t in sorted(rng): print('T%d model Z %.2f .. %.2f' % (t, *rng[t]))
print('pauses', pauses[:10])
