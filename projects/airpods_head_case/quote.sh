cd /c/Users/tejas/Documents/figurines/projects/airpods_head_case; mkdir -p q; cp ../pet_kylo_poodle/base/A1/{machine,filament}.json q/
C:/Users/tejas/.venvs/e3d/Scripts/python.exe - <<'P'
import json; p=json.load(open("../pet_kylo_poodle/base/A1/process.json")); p.update(layer_height="0.16",wall_loops="3",sparse_infill_density="10%",sparse_infill_pattern="gyroid",enable_support="1",support_type="tree(auto)"); json.dump(p,open("q/process.json","w"),indent=1)
P
cd q; for n in Body Face; do mkdir -p $n; "/c/Program Files/Bambu Studio/bambu-studio.exe" --slice 0 --outputdir $n --load-settings "machine.json;process.json" --load-filaments filament.json ../input/Drake-Pro2-Lightning-$n.stl > $n.log 2>&1; echo $n $?; C:/Users/tejas/.venvs/e3d/Scripts/python.exe -c "
import json;r=json.load(open('$n/result.json'));p=(r.get('sliced_plates') or [{}])[0];print(r['error_string'],round(p.get('total_predication',0)/3600,2),'h',[(round(f['total_used_g'],1)) for f in p.get('filaments',[])],p.get('warning_message'))"; done
