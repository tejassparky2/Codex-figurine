cd $1; C:/Users/tejas/.venvs/e3d/Scripts/python.exe C:/Users/tejas/Documents/figurines/scripts/qa/glue_fit.py boy.npz dad.npz mom.npz girl.npz --slide --clearance ${3:-0.3} --json $2 >/dev/null
C:/Users/tejas/.venvs/e3d/Scripts/python.exe -c "
import json,sys; d=json.load(open('$2'))
for k,v in d.items():
    if '|' in k and 'joint' not in v: print(k,'overlap',v['overlap_mm3'],'slide',v.get('slide_overlap_mm3_at_2mm'),v.get('slide_best_dir'),{a[:12]:(b['p5'],b['median'],b['p95'],b['max']) for a,b in v.items() if isinstance(b,dict)})
print(d['fails'],d['result'])"
