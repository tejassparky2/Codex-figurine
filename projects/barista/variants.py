"""Build all four delivery files from the one set of labels.

Everything downstream of the graph cut is a relabelling, so it lives here
rather than in four scripts that could drift apart.

Base slots from color.py: 0 white, 1 dark brown, 2 tan, 3 black, 4 skin,
5 silver.

Client decisions applied here:
  * jeans black (already in the palette)
  * apron straps, belt, rivets and pocket trim black -- the whole tan slot
    except a thin ring on the cup.

The latte itself is NOT in the tan slot and never was: the foam measures warm
and light (L~70 a~7 b~42) and the graph cut put it on Apricot Skin, which is
what a milky latte looks like, with the rosetta in white on top. Only a 438-
face ring between the foam and the rim sat in tan, and it goes to the foam so
the surface is one colour rather than a skin disc with a brown edge. So no
toolhead is spent on the coffee at all.
  * two hair colours, silver and black, for the customer to choose from.

Silver does two unrelated jobs that separate cleanly by height -- hair, brows
and moustache above z 117 and the steel jug at z 66-90 -- so each variant can
treat them separately.
"""
from pathlib import Path
import sys, json
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import mesh3mf, meshutil

Z_HAIR = 117.0
WHITE, DARK, TAN, BLACK, SKIN, SILVER = range(6)
HEX = {'white':'#F4F2ED','dark brown':'#3B281D','black':'#1C1C1C',
       'apricot skin':'#E8A87C','silver':'#A5AAAE'}

d = np.load(JOB/'mesh_tripo_fixed.npz'); v, f = d['v'], d['f']
area = meshutil.face_areas(v, f); cen = v[f].mean(1); tot = area.sum()
base = np.load(JOB/'labels.npy')

crema = (base == TAN) & (cen[:,0] < -14) & (cen[:,2] > 94) & (cen[:,2] < 112)
hair  = (base == SILVER) & (cen[:,2] > Z_HAIR)
jug   = (base == SILVER) & (cen[:,2] <= Z_HAIR) & (cen[:,2] > 60)
stray = (base == SILVER) & (cen[:,2] <= 60)
print('crema %.2f%%  hair %.2f%%  jug %.2f%%  stray %.2f%%'
      % tuple(100*area[m].sum()/tot for m in (crema, hair, jug, stray)), flush=True)

def build(name, mapping, title):
    """mapping: base slot (or a named mask) -> output filament name."""
    names = []
    out = np.full(len(f), -1, np.int32)
    for key, fil in mapping:
        m = key if isinstance(key, np.ndarray) else (base == key)
        if fil not in names: names.append(fil)
        out[m] = names.index(fil)
    assert (out >= 0).all(), 'unassigned faces'
    pal = [HEX[n] for n in names]
    mesh3mf.write_colorgroup_3mf(JOB/(name+'.3mf'), v, f, out, pal, name=title)
    mesh3mf.write_obj_mtl(JOB/(name+'.obj'), v, f, out, pal)
    np.save(JOB/('labels_%s.npy' % name.replace('barista_150mm','x').strip('_')), out)
    pct = {}
    print('\n%s  (%d filaments)' % (name, len(names)), flush=True)
    for i, n in enumerate(names):
        p = 100*area[out == i].sum()/tot; pct[pal[i]] = round(p, 2)
        z = v[f[out == i]][:,:,2]
        print('   %-13s %-8s %5.2f%%  z %6.1f..%-6.1f' % (n, pal[i], p, z.min(), z.max()), flush=True)
    json.dump({'palette': pal, 'names': names, 'area_percent': pct},
              open(JOB/(name+'.json'), 'w'), indent=2)
    return out, names, pal

# ---- silver hair -------------------------------------------------------
leather = (base == TAN) & ~crema
build('barista_150mm',
      [(WHITE,'white'), (DARK,'dark brown'), (crema,'apricot skin'),
       (leather,'black'), (BLACK,'black'), (SKIN,'apricot skin'),
       (hair,'silver'), (jug,'silver'), (stray,'white')],
      'Barista, silver hair, 150mm')
build('barista_150mm_u1',
      [(WHITE,'white'), (jug,'white'), (stray,'white'),
       (DARK,'dark brown'), (crema,'apricot skin'),
       (leather,'black'), (BLACK,'black'), (SKIN,'apricot skin'), (hair,'silver')],
      'Barista, silver hair, 4 toolheads + one M600, 150mm')

# ---- black hair --------------------------------------------------------
build('barista_150mm_black',
      [(WHITE,'white'), (stray,'white'), (DARK,'dark brown'), (crema,'apricot skin'),
       (leather,'black'), (BLACK,'black'), (hair,'black'),
       (SKIN,'apricot skin'), (jug,'silver')],
      'Barista, black hair, 150mm')
build('barista_150mm_black_u1',
      [(WHITE,'white'), (jug,'white'), (stray,'white'),
       (DARK,'dark brown'), (crema,'apricot skin'),
       (leather,'black'), (BLACK,'black'), (hair,'black'), (SKIN,'apricot skin')],
      'Barista, black hair, 4 toolheads, no filament change, 150mm')
